"""Matched Section 7.2 comparison with structured past/future-score controls.

The historical binary design, replicate seeds, folds, full-regression reference,
and actual backward tail regression are retained. One ordinary Q recursion per
outer training set supplies plain tail, tail-C, and tail-C-F. A separate backward
derivative recursion learns F from those same training Q contrasts. No generic
second-stage regression of the complete tail pseudo-outcome is used.

Run in a NEW directory, for example::

    OPENBLAS_NUM_THREADS=1 uv run python -m simulation_study.section72_structured_comparison \
        --r 1000 --n 300 --seed 20260511 --folds 5 --workers 4 \
        --out simulation_study/output/section72_structured_NEW

Importing this module neither generates data nor fits models.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter

import numpy as np

from . import section72_73_common as common
from .efficiency_ladder_reporting import summarize_records
from .prefix_control import prefix_control_contribution
from .section72_73_common import (
    SimConfig, _tail_predictions_for_split, feature_matrix, fit_ols, predict_ols,
)


METHODS = ("direct", "aug_full_crossfit", "aug_tail_crossfit",
           "tail_prefix_crossfit", "tail_prefix_f_crossfit", "aug_tail_oracle")
PAIRS = (("tail_prefix_crossfit", "aug_tail_crossfit"),
         ("tail_prefix_f_crossfit", "tail_prefix_crossfit"),
         ("tail_prefix_f_crossfit", "aug_tail_crossfit"),
         ("aug_full_crossfit", "aug_tail_crossfit"))
REQUIRED = ("states", "actions", "probs", "outcomes")


def _validated_dataset(dataset, cfg):
    if any(key not in dataset for key in REQUIRED):
        raise ValueError(f"dataset must contain {REQUIRED}")
    data = {key: np.asarray(dataset[key]) for key in REQUIRED}
    actions = data["actions"]
    if actions.ndim != 2 or actions.shape[0] < 1 or actions.shape[1] != cfg.horizon:
        raise ValueError("actions must have shape (n, cfg.horizon), n>=1")
    if (data["states"].shape != (*actions.shape, 3)
            or any(data[key].shape != actions.shape for key in ("probs", "outcomes"))):
        raise ValueError("states must have shape (n,T,3); probabilities/outcomes (n,T)")
    if not all(np.all(np.isfinite(value)) for value in data.values()):
        raise ValueError("dataset arrays must be finite")
    if not all(np.all(np.isin(data[key], (0, 1))) for key in ("actions", "outcomes")):
        raise ValueError("actions and outcomes must be binary")
    if np.any((data["probs"] <= 0) | (data["probs"] >= 1)):
        raise ValueError("known probabilities must lie strictly between zero and one")
    return data


def fit_derivative_continuation(train_data, train_predictions, cfg):
    """Fit E[D_{u+1}|H_u,A_u] backward, with terminal D_{T+1}=0.

    Its treatment contrast is F_u. After fitting at u, update
    D_u = p_u E[D_{u+1}|A=1] + (1-p_u) E[D_{u+1}|A=0]
          + p_u(1-p_u) (Q_u(1)-Q_u(0)).
    Only training participants and their shared ordinary Q predictions enter.
    The current local derivative enters D_u *after* F_u has been fitted.
    """
    data = _validated_dataset(train_data, cfg)
    n = len(data["actions"])
    if (len(train_predictions) != 3
            or any(np.asarray(value).shape != (n, cfg.horizon)
                   or not np.all(np.isfinite(value)) for value in train_predictions)):
        raise ValueError("training Q predictions must be three finite (n,T) arrays")
    delta = np.asarray(train_predictions[2]) - np.asarray(train_predictions[1])
    width = feature_matrix(data["states"][:, 0], data["actions"][:, 0], 1, cfg.horizon).shape[1]
    coefficients = np.zeros((cfg.horizon, width))
    next_derivative = np.zeros(n)
    ranks = [0] * cfg.horizon
    for u in range(cfg.horizon - 1, -1, -1):
        states = data["states"][:, u]
        features = feature_matrix(states, data["actions"][:, u], u + 1, cfg.horizon)
        ranks[u] = int(np.linalg.matrix_rank(features))
        coefficients[u] = fit_ols(features, next_derivative)
        d0 = predict_ols(states, np.zeros(n, dtype=int), u + 1, cfg.horizon, coefficients[u])
        d1 = predict_ols(states, np.ones(n, dtype=int), u + 1, cfg.horizon, coefficients[u])
        p = data["probs"][:, u]
        next_derivative = p * d1 + (1 - p) * d0 + p * (1 - p) * delta[:, u]
    if not np.all(np.isfinite(coefficients)):
        raise ArithmeticError("nonfinite derivative-continuation coefficients")
    return coefficients, {"design_ranks": ranks, "feature_count": width,
                          "rank_deficient_times": sum(rank < width for rank in ranks),
                          "terminal_f_exact_zero": bool(np.all(coefficients[-1] == 0))}


def evaluate_derivative_continuation(states, coefficients, cfg):
    """Evaluate F contrasts on held-out predecision states, without outcomes."""
    states, coefficients = np.asarray(states), np.asarray(coefficients)
    if (states.ndim != 3 or states.shape[1:] != (cfg.horizon, 3)
            or len(states) < 1 or coefficients.shape != (cfg.horizon, 9)
            or not np.all(np.isfinite(states)) or not np.all(np.isfinite(coefficients))):
        raise ValueError("finite states (n,T,3) and derivative coefficients (T,9) required")
    n = len(states)
    future = np.zeros((n, cfg.horizon))
    for u in range(cfg.horizon):
        future[:, u] = (
            predict_ols(states[:, u], np.ones(n, dtype=int), u + 1, cfg.horizon, coefficients[u])
            - predict_ols(states[:, u], np.zeros(n, dtype=int), u + 1, cfg.horizon, coefficients[u]))
    return future


def crossfit_structured_tail(dataset, weights, cfg, fold_ids):
    """Return three matched scores and their shared out-of-fold predictions."""
    data = _validated_dataset(dataset, cfg)
    n = len(data["actions"])
    weights, folds = np.asarray(weights), np.asarray(fold_ids)
    if weights.shape != (cfg.horizon,) or not np.all(np.isfinite(weights)):
        raise ValueError("weights must be a finite vector of length cfg.horizon")
    if (folds.shape != (n,) or not np.issubdtype(folds.dtype, np.integer)
            or len(np.unique(folds)) < 2):
        raise ValueError("fold_ids must be an integer vector with at least two nonempty folds")
    predictions = tuple(np.zeros((n, cfg.horizon)) for _ in range(3))
    future = np.zeros((n, cfg.horizon))
    contributions = {name: np.zeros(n) for name in METHODS[2:5]}
    diagnostics = []
    for fold in np.unique(folds):
        train, valid = folds != fold, folds == fold
        train_predictions, valid_predictions = _tail_predictions_for_split(data, weights, cfg, train, valid)
        train_data = {key: value[train] for key, value in data.items()}
        valid_data = {key: value[valid] for key, value in data.items()}
        derivative, diagnostic = fit_derivative_continuation(train_data, train_predictions, cfg)
        future[valid] = evaluate_derivative_continuation(valid_data["states"], derivative, cfg)
        for target, fitted in zip(predictions, valid_predictions):
            target[valid] = fitted
        plain = common.tail_pseudooutcome(valid_data, weights, valid_predictions)
        prefix = prefix_control_contribution(valid_data["actions"], valid_data["probs"],
                                             valid_predictions[1], valid_predictions[2])
        f_control = np.sum(future[valid] * (valid_data["actions"] - valid_data["probs"]), axis=1)
        contributions["aug_tail_crossfit"][valid] = plain
        contributions["tail_prefix_crossfit"][valid] = plain - prefix
        contributions["tail_prefix_f_crossfit"][valid] = plain - prefix - f_control
        diagnostics.append({"fold": int(fold), "n_train": int(train.sum()),
                            "n_valid": int(valid.sum()), "q_shared": True, **diagnostic})
    return {"contributions": contributions, "predictions": predictions,
            "future": future, "fold_diagnostics": diagnostics}


def run_replicate(*, replicate, replicate_seed, n, cfg, folds, exact):
    """Use exactly the historical data/fold RNG stream for this replicate."""
    started = perf_counter()
    rng = np.random.default_rng(replicate_seed)
    data = common.simulate_dataset(n, cfg, rng)
    fold_ids = common.make_fold_ids(n, folds, rng)
    weights = exact["weights"]
    structured = crossfit_structured_tail(data, weights, cfg, fold_ids)
    contributions = {"direct": common.estimator_direct(data, weights)[1],
                     "aug_full_crossfit": common.estimator_aug_full_crossfit(data, weights, cfg, fold_ids)[1],
                     **structured["contributions"],
                     "aug_tail_oracle": common.estimator_aug_tail_oracle(data, exact, weights, cfg)[1]}
    records = []
    for method in METHODS:
        values = contributions[method]
        estimate, se = float(np.mean(values)), common.se_from_contrib(values)
        if not np.isfinite(estimate) or not np.isfinite(se):
            raise ArithmeticError(f"nonfinite simulation result for {method}")
        records.append({"replicate": replicate, "estimator": method, "estimate": estimate,
                        "se": se, "covered": float(abs(estimate - exact["theta"]) <= 1.96 * se)})
    return {"records": records, "diagnostics": [
        {"replicate": replicate, **row} for row in structured["fold_diagnostics"]],
        "elapsed_seconds": perf_counter() - started}


def _run_payload(payload):
    return run_replicate(**payload)


def summarize_comparison(records, *, exact, n, replicates):
    """Keep complete matched replicates and report paired Monte Carlo error."""
    rows = [{**row, "replicate": int(row["replicate"]) - 1,
             "scenario": "section72_baseline", "n": n, "status": "ok",
             "truth": float(exact["theta"])} for row in records]
    summary, paired = summarize_records(rows, expected_replicates=replicates,
        methods=METHODS, pairs=PAIRS, oracle_design={"section72_baseline": {
            "theta": exact["theta"], "efficient_variance": exact["efficiency_variance"]}})
    if any(row["status"] != "complete" for row in summary):
        raise ValueError("incomplete matched simulation has no publishable summary")
    # The historical reporter divides by each empirical variance without a
    # zero-variance guard. Tiny diagnostic runs can legitimately be degenerate.
    nondegenerate = all(row["empirical_sd"] > 0 for row in summary)
    historical = {row["estimator"]: row for row in common.summarise_replicates(
        records, exact["theta"], efficiency_variance=exact["efficiency_variance"], n=n)} if nondegenerate else {}
    direct_variance = next(row["empirical_sd"] ** 2 for row in summary if row["estimator"] == "direct")
    for row in summary:
        row.update(mc_sd=row["empirical_sd"],
                   rel_eff_vs_direct=direct_variance / row["empirical_sd"] ** 2 if row["empirical_sd"] else None,
                   eff_bound_se=math.sqrt(exact["efficiency_variance"] / n),
                   var_ratio_vs_eff_bound=row["empirical_variance_ratio_to_bound"])
        if row["estimator"] in historical:
            # Retain even the historical order of floating-point operations
            # for all published columns of the four unchanged estimators.
            row.update(historical[row["estimator"]])
        # Historical table used 1.96, retained exactly for its four common rows.
        row["coverage"] = float(np.mean([record["covered"] for record in records
                                        if record["estimator"] == row["estimator"]]))
        row["coverage_mcse"] = math.sqrt(row["coverage"] * (1-row["coverage"]) / replicates)
    return summary, paired


def write_tex_table(path, rows, folds):
    labels = {"direct": "Direct score", "aug_full_crossfit": f"Full-regression augmentation ({folds}-fold)",
              "aug_tail_crossfit": f"Recursive tail ({folds}-fold)",
              "tail_prefix_crossfit": r"Recursive tail $+C$",
              "tail_prefix_f_crossfit": r"Recursive tail $+C+F$", "aug_tail_oracle": "Oracle tail regression"}
    lines = [r"\begin{tabular}{lccccccc}", r"\hline",
             r"Estimator & Bias & MC s.d. & RMSE & Mean s.e. & Coverage & Rel. eff. & Eff. ratio \\", r"\hline"]
    for row in rows:
        bias = float(row["bias"])
        bias_text = f"{bias:.4f}" if bias >= 0 else f"${bias:.4f}$"
        rel_eff = "--" if row["rel_eff_vs_direct"] is None else f"{row['rel_eff_vs_direct']:.2f}"
        lines.append(f"{labels[row['estimator']]} & {bias_text} & {row['mc_sd']:.4f} & "
                     f"{row['rmse']:.4f} & {row['mean_se']:.4f} & {row['coverage']:.3f} & "
                     f"{rel_eff} & {row['var_ratio_vs_eff_bound']:.2f} \\\\")
    path.write_text("\n".join([*lines, r"\hline", r"\end{tabular}"]) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--r", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20260511)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.r < 2 or args.n < 2 or not 2 <= args.folds <= args.n or args.seed < 0 or args.workers < 1:
        parser.error("require r,n>=2, 2<=folds<=n, seed>=0, workers>=1")
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("--out must be a new or empty directory; historical outputs cannot be overwritten")
    args.out.mkdir(parents=True, exist_ok=True)
    cfg = common.baseline_config()
    exact = common.exact_recursions(cfg)
    exact["efficiency_variance"] = common.efficient_influence_variance(exact, cfg)
    master = np.random.default_rng(args.seed)
    seeds = [int(master.integers(1, 2**31 - 1)) for _ in range(args.r)]
    payloads = [dict(replicate=i + 1, replicate_seed=seed, n=args.n, cfg=cfg,
                     folds=args.folds, exact=exact) for i, seed in enumerate(seeds)]
    records, diagnostics, timings = [], [], []
    replicate_path = args.out / "section72_replicates.csv"
    status_path = args.out / "run_status.json"
    started = perf_counter()
    def status(state):
        status_path.write_text(json.dumps({"status": state, "planned_replicates": args.r,
            "completed_replicates": len(timings), "elapsed_seconds": perf_counter() - started}, indent=2) + "\n")
    status("running")
    pool = ProcessPoolExecutor(max_workers=args.workers) if args.workers > 1 else None
    try:
        jobs = pool.map(_run_payload, payloads) if pool is not None else map(_run_payload, payloads)
        with replicate_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["replicate", "estimator", "estimate", "se", "covered"], lineterminator="\n")
            writer.writeheader()
            for job in jobs:
                writer.writerows(job["records"])
                handle.flush()
                records.extend(job["records"])
                diagnostics.extend(job["diagnostics"])
                timings.append({"replicate": len(timings) + 1, "elapsed_seconds": job["elapsed_seconds"]})
                if len(timings) == 1 or len(timings) % 10 == 0 or len(timings) == args.r:
                    status("running")
                    print(f"Completed {len(timings)}/{args.r} matched replicates ({perf_counter()-started:.1f}s elapsed)", flush=True)
    except BaseException:
        status("failed_no_performance_summary")
        raise
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)
    summary, paired = summarize_comparison(records, exact=exact, n=args.n, replicates=args.r)
    outputs = [replicate_path]
    for filename, values in (("section72_summary.csv", summary), ("section72_paired_comparisons.csv", paired),
                             ("section72_fold_diagnostics.csv", diagnostics), ("section72_timings.csv", timings),
                             ("section72_truth.csv", [{"config": cfg.name, "n": args.n, "r": args.r,
                                "seed": args.seed, "folds": args.folds, "theta_true": float(exact["theta"]),
                                "efficiency_variance": float(exact["efficiency_variance"]),
                                "efficiency_bound_se": math.sqrt(exact["efficiency_variance"] / args.n),
                                "horizon": cfg.horizon, "burden_max": cfg.burden_max,
                                "utility": cfg.utility, "utility_gamma": cfg.utility_gamma}])):
        path = args.out / filename
        common.write_csv(path, values)
        outputs.append(path)
    table_path, caption_path = args.out / "section72_summary.tex", args.out / "section72_caption.tex"
    write_tex_table(table_path, summary, args.folds)
    caption_path.write_text("\\newcommand{\\SectionTwoCaption}{Matched finite-sample performance in the baseline "
        f"micro-randomized trial: {args.r} Monte Carlo replicates, $n={args.n}$ and $T={cfg.horizon}$. "
        f"Feasible nuisance fits use {args.folds} participant folds. Recursive tail, tail $+C$, and tail $+C+F$ "
        "share exactly the same backward continuation fits; $C$ is unit past-score subtraction and $F$ is a "
        "separate backward derivative-continuation fit. Efficiency ratios divide Monte Carlo variance by the "
        "exact known-design bound.}\n", encoding="utf-8")
    status("complete")
    outputs.extend([table_path, caption_path, status_path])
    script = Path(__file__).resolve()
    sources = [script, Path(common.__file__), Path(__file__).with_name("prefix_control.py"),
               Path(__file__).with_name("efficiency_ladder_reporting.py")]
    scientific = {"design": asdict(cfg), "methods": list(METHODS), "primary_comparisons": list(PAIRS),
        "direction": "g_u=1 from the first decision; known p_u=0.5",
        "utility": f"uniform average of observed binary outcomes over T={cfg.horizon}",
        "ordinary_continuation": "Section4 complete backward OLS recursion, training participants only",
        "shared_q": "one final Q recursion per outer training split, reused unchanged for plain/C/C+F",
        "derivative_continuation": "D_(T+1)=0; regress next D on existing state/action features; F is its contrast; update D with p(1-p) times the shared Q contrast",
        "controls": "C and F evaluated raw on held-out participants, unit subtraction; no calibration or generic ridge CV",
        "working_features": "intercept, state, lagged outcome, burden, A, all three A interactions, within-stage redundant time",
        "historical_matching": "same master seed and per-replicate integers(1,2**31-1), then same dataset and folds RNG consumption; no old replicate rows imported",
        "intervals": "normal participant-score intervals with 1.96; paired pointwise log-delta Monte Carlo ratio intervals",
        "source_sha256": {str(path.relative_to(script.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
        "replicate_seeds": seeds}
    common.write_run_manifest(args.out / "run_manifest.json", script_path=script,
        command=f"uv run python -m simulation_study.section72_structured_comparison --r {args.r} --n {args.n} --seed {args.seed} --folds {args.folds} --workers {args.workers} --out {args.out}",
        parameters={"n": args.n, "replicates": args.r, "seed": args.seed, "folds": args.folds,
                    "workers": args.workers, "horizon": cfg.horizon}, scientific_design=scientific, outputs=outputs)


if __name__ == "__main__":
    main()
