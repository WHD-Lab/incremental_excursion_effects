"""Deterministic Monte Carlo summaries; importing or reporting draws no samples.

Intervals describe Monte Carlo uncertainty across independent paired replicates,
not uncertainty about whether the chosen mechanism represents a clinical trial.
The ratio intervals are pointwise first-order log-delta intervals, not bootstrap
intervals. An incomplete cell is flagged and has no performance summary: failed
replicates are never silently dropped to obtain a successful comparison.
"""
from __future__ import annotations

from collections import defaultdict
from math import sqrt

import numpy as np

from incremental_effects.inference import NORMAL_975, interval_covers, standard_error


METHODS = ("direct", "value_baseline", "tail", "prefix", "full",
           "full_post", "full_restricted_f", "prefix_calibrated")
PAIRS = (("prefix", "tail"), ("full", "prefix"), ("full", "tail"),
         ("full", "prefix_calibrated"),
         ("full_post", "prefix"), ("full", "full_post"),
         ("full_restricted_f", "full"), ("prefix_calibrated", "prefix"),
         ("prefix_calibrated", "tail"), ("tail", "direct"),
         ("tail", "value_baseline"))


def contribution_diagnostics(values):
    """Participant-score tail diagnostics, descriptive despite cross-fit dependence."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or len(values) < 2 or not np.all(np.isfinite(values)):
        raise ValueError("contributions must be a finite vector of length >=2")
    centered = values - values.mean()
    square = centered ** 2
    m2 = float(square.mean())
    top_count = max(1, int(np.ceil(.01 * len(values))))
    return {
        "contribution_sd": float(values.std(ddof=1)),
        "contribution_abs_max": float(np.max(np.abs(values))),
        "contribution_centered_abs_p99": float(np.quantile(np.abs(centered), .99)),
        "contribution_standardized_abs_max": float(np.max(np.abs(centered)) / sqrt(m2)) if m2 else 0.,
        "contribution_excess_kurtosis": float(np.mean(square ** 2) / m2 ** 2 - 3) if m2 else 0.,
        "contribution_top_one_percent_variance_share": float(np.sort(square)[-top_count:].sum() / square.sum()) if m2 else 0.,
    }


def _mcse(values):
    return standard_error(values)


def _paired_measure(numerator, denominator):
    """Means of paired nonnegative observations and their first-order ratio CI."""
    x, y = np.asarray(numerator, dtype=float), np.asarray(denominator, dtype=float)
    mx, my = float(x.mean()), float(y.mean())
    difference = x - y
    result = {"difference": float(difference.mean()),
              "difference_mcse": _mcse(difference),
              "ratio": None, "ratio_ci_lower": None, "ratio_ci_upper": None,
              "log_ratio_mcse": None, "ratio_interval_status": "undefined_zero_moment"}
    if mx > 0 and my > 0:
        log_se = _mcse(x / mx - y / my)
        ratio = mx / my
        # Ratios may span many orders of magnitude in unstable fitted-score cells.
        low = float(np.exp(np.log(ratio) - NORMAL_975 * log_se))
        high = float(np.exp(np.log(ratio) + NORMAL_975 * log_se))
        result.update(ratio=ratio, ratio_ci_lower=low if np.isfinite(low) else None,
                      ratio_ci_upper=high if np.isfinite(high) else None,
                      log_ratio_mcse=log_se,
                      ratio_interval_status="ok" if np.isfinite(high) and low > 0 else "numerical_overflow_or_underflow")
    return result


def summarize_records(records, *, expected_replicates, methods=METHODS, pairs=PAIRS,
                      oracle_design=None):
    """Return method summaries and paired comparisons without discarding failures.

    Every scheduled replicate must have one row per method, including an error
    row after a failed fit. Missing, duplicated or failed rows invalidate that
    cell's comparison. No claim is based on complete-case replicate selection.
    """
    if expected_replicates < 2:
        raise ValueError("at least two planned replicates are required")
    cells = defaultdict(list)
    for row in records:
        cells[(row["scenario"], int(row["n"]))].append(row)
    summaries, comparisons = [], []
    for (scenario, n), rows in sorted(cells.items()):
        by_method = {method: {} for method in methods}
        for row in rows:
            method, replicate = row["estimator"], int(row["replicate"])
            if method not in by_method or not 0 <= replicate < expected_replicates:
                raise ValueError("unexpected method or replicate identifier")
            if replicate in by_method[method]:
                raise ValueError("duplicate method/replicate row would break pairing")
            by_method[method][replicate] = row
        valid_ids = {}
        for method, values in by_method.items():
            valid_ids[method] = {rid for rid, row in values.items()
                                 if row["status"] == "ok" and all(
                                     np.isfinite(row.get(key, np.nan))
                                     for key in ("estimate", "se", "truth"))}
        cell_complete = all(len(ids) == expected_replicates for ids in valid_ids.values())
        for method, values in by_method.items():
            result = {"scenario": scenario, "n": n, "estimator": method,
                      "status": "complete" if cell_complete else "incomplete_no_performance_summary",
                      "planned_replicates": expected_replicates,
                      "successful_replicates": len(valid_ids[method]),
                      "failed_or_invalid_replicates": len(values) - len(valid_ids[method]),
                      "missing_replicates": expected_replicates - len(values)}
            if cell_complete:
                ordered = [values[r] for r in range(expected_replicates)]
                theta = np.array([row["truth"] for row in ordered])
                if not np.all(theta == theta[0]):
                    raise ValueError("a cell must have a common fixed target")
                estimates = np.array([row["estimate"] for row in ordered])
                ses = np.array([row["se"] for row in ordered])
                if np.any(ses < 0):
                    raise ValueError("standard errors must be nonnegative")
                error, sd = estimates - theta, float(estimates.std(ddof=1))
                covered = interval_covers(estimates, ses, theta, critical_value=NORMAL_975)
                coverage = float(covered.mean())
                result.update(truth=float(theta[0]), mean_estimate=float(estimates.mean()),
                              bias=float(error.mean()), bias_mcse=_mcse(estimates),
                              empirical_sd=sd, mean_se=float(ses.mean()),
                              mean_se_mcse=_mcse(ses), mean_se_over_sd=float(ses.mean() / sd) if sd else None,
                              rmse=float(np.sqrt(np.mean(error ** 2))),
                              mse=float(np.mean(error ** 2)), mse_mcse=_mcse(error ** 2),
                              coverage=coverage, coverage_mcse=sqrt(coverage * (1 - coverage) / len(error)))
                if oracle_design is not None:
                    exact = oracle_design[scenario]
                    if not np.isclose(theta[0], exact["theta"], rtol=1e-12, atol=1e-14):
                        raise ValueError("recorded target differs from saved oracle design")
                    bound = exact["efficient_variance"]
                    result.update(oracle_efficient_variance=bound,
                                  empirical_variance_times_n=n * sd ** 2,
                                  empirical_variance_ratio_to_bound=n * sd ** 2 / bound if bound > 0 else None,
                                  mse_times_n=n * float(np.mean(error ** 2)),
                                  mse_ratio_to_bound=n * float(np.mean(error ** 2)) / bound if bound > 0 else None)
                for field in ("contribution_standardized_abs_max", "contribution_excess_kurtosis",
                              "contribution_top_one_percent_variance_share"):
                    if all(field in row for row in ordered):
                        result["mean_" + field] = float(np.mean([row[field] for row in ordered]))
                        result["max_" + field] = float(np.max([row[field] for row in ordered]))
            summaries.append(result)
        for method, reference in pairs:
            if method not in by_method or reference not in by_method:
                continue
            result = {"scenario": scenario, "n": n, "estimator": method, "reference": reference,
                      "status": "complete" if cell_complete else "incomplete_no_comparison",
                      "planned_replicates": expected_replicates,
                      "paired_successful_replicates": len(valid_ids[method] & valid_ids[reference]),
                      "interval_method": "paired first-order log-delta, pointwise 95%"}
            if cell_complete:
                xrows, yrows = by_method[method], by_method[reference]
                if any(xrows[r]["truth"] != yrows[r]["truth"] for r in range(expected_replicates)):
                    raise ValueError("paired methods must share the same target")
                x = np.array([xrows[r]["estimate"] for r in range(expected_replicates)])
                y = np.array([yrows[r]["estimate"] for r in range(expected_replicates)])
                theta = np.array([xrows[r]["truth"] for r in range(expected_replicates)])
                # n/(n-1) yields sample-variance differences; ratio cancels it.
                correction = len(x) / (len(x) - 1)
                variance = _paired_measure((x - x.mean()) ** 2 * correction,
                                           (y - y.mean()) ** 2 * correction)
                mse = _paired_measure((x - theta) ** 2, (y - theta) ** 2)
                result.update({"variance_" + key: value for key, value in variance.items()})
                result.update({"mse_" + key: value for key, value in mse.items()})
                result.update(paired_estimate_difference=float(np.mean(x - y)),
                              paired_estimate_difference_mcse=_mcse(x - y))
            comparisons.append(result)
    return summaries, comparisons


def summarize_computation(records):
    """Keep computation/failure totals separate from method performance."""
    cells = defaultdict(list)
    for row in records:
        cells[(row["scenario"], int(row["n"]))].append(row)
    output = []
    for (scenario, n), rows in sorted(cells.items()):
        complete = [row for row in rows if row["status"] == "ok"]
        result = {"scenario": scenario, "n": n, "attempted_replicates": len(rows),
                  "successful_replicates": len(complete), "failed_replicates": len(rows) - len(complete),
                  "timing_scope": "successful jobs only; failures counted separately, no performance selection"}
        fields = sorted({key for row in complete for key in row
                         if key.endswith("_seconds") or key.endswith("_rank_deficient_times")})
        for field in fields:
            values = [row[field] for row in complete if field in row]
            result["mean_" + field] = float(np.mean(values))
            result["max_" + field] = float(np.max(values))
        output.append(result)
    return output
