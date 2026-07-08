from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

if __package__:
    from .section72_73_common import write_csv, write_run_manifest
else:
    from section72_73_common import write_csv, write_run_manifest


@dataclass(frozen=True)
class AppendixConfig:
    b0: float = 0.30
    b1: float = 0.50
    delta0: float = 0.05
    delta1: float = 0.18
    transition_intercept: float = -1.20
    transition_state: float = 1.60
    transition_action: float = 0.55
    transition_action_type: float = 0.20
    policy0: float = 0.65
    policy1: float = 0.35
    discount_gamma: float = 0.97
    burden_penalty: float = 0.03
    distal_intercept: float = -0.50
    distal_type: float = 0.20
    distal_state: float = 1.30
    distal_type_state: float = 0.15
    distal_burden_penalty: float = 0.10


DIRECTIONS = [
    "common_up",
    "common_down",
    "early_window",
    "delayed",
    "time_decay",
    "type_personalized",
    "state_aware",
    "burden_aware",
    "deployable",
    "oracle",
]

DIRECTION_LABELS = {
    "common_up": "Common upward",
    "common_down": "Common downward",
    "early_window": "Early window",
    "delayed": "Delayed",
    "time_decay": "Time-decaying",
    "type_personalized": "Type-personalized",
    "state_aware": "State-aware",
    "burden_aware": "Burden-aware",
    "deployable": "Deployable rule",
    "oracle": "Oracle sign",
}

DIRECTION_CLASSES = {
    "common_up": "nonnegative",
    "common_down": "downward",
    "early_window": "time-varying",
    "delayed": "time-varying",
    "time_decay": "time-varying",
    "type_personalized": "signed",
    "state_aware": "history-dependent",
    "burden_aware": "history-dependent",
    "deployable": "history-dependent",
    "oracle": "oracle benchmark",
}

UTILITY_LABELS = {
    "full_average": "Full-horizon average",
    "discounted": "Discounted average",
    "terminal": "Final proximal outcome",
    "burden_penalized": "Burden-penalized average",
    "distal_endpoint": "Distal terminal endpoint",
    "distal_burden_adjusted": "Burden-adjusted distal endpoint",
}

DISTAL_UTILITIES = {"distal_endpoint", "distal_burden_adjusted"}


def expit(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def logit(p: float) -> float:
    return math.log(p / (1.0 - p))


def policy_prob(z: int, cfg: AppendixConfig) -> float:
    return cfg.policy0 if z == 0 else cfg.policy1


def reward_prob(x: int, z: int, action: int, cfg: AppendixConfig) -> float:
    base = cfg.b0 if z == 0 else cfg.b1
    effect = cfg.delta0 if z == 0 else cfg.delta1 * x
    return min(max(base + action * effect, 1e-8), 1 - 1e-8)


def next_state_prob(x: int, z: int, action: int, cfg: AppendixConfig) -> float:
    return expit(
        cfg.transition_intercept
        + cfg.transition_state * z
        + cfg.transition_action * action
        + cfg.transition_action_type * action * x
    )


def distal_endpoint_mean(x: int, z: int, burden: int, length: int, cfg: AppendixConfig) -> float:
    del burden, length
    return expit(
        cfg.distal_intercept
        + cfg.distal_type * x
        + cfg.distal_state * z
        + cfg.distal_type_state * x * z
    )


def utility_components(
    horizon: int,
    start: int,
    utility: str,
    cfg: AppendixConfig,
) -> tuple[np.ndarray, np.ndarray]:
    length = horizon - start + 1
    if utility == "full_average":
        outcome_weights = np.full(length, 1.0 / length, dtype=float)
        action_penalty = np.zeros(length, dtype=float)
    elif utility == "discounted":
        raw = cfg.discount_gamma ** np.arange(length, dtype=float)
        outcome_weights = raw / raw.sum()
        action_penalty = np.zeros(length, dtype=float)
    elif utility == "terminal":
        outcome_weights = np.zeros(length, dtype=float)
        outcome_weights[-1] = 1.0
        action_penalty = np.zeros(length, dtype=float)
    elif utility == "burden_penalized":
        outcome_weights = np.full(length, 1.0 / length, dtype=float)
        action_penalty = np.full(length, cfg.burden_penalty / length, dtype=float)
    elif utility in DISTAL_UTILITIES:
        outcome_weights = np.zeros(length, dtype=float)
        action_penalty = np.zeros(length, dtype=float)
    else:
        raise ValueError(f"unknown utility: {utility}")
    return outcome_weights, action_penalty


def xz_distribution_at_start(start: int, cfg: AppendixConfig) -> dict[tuple[int, int], float]:
    dist = {(x, z): 0.25 for x in (-1, 1) for z in (0, 1)}
    for _time_idx in range(1, start):
        next_dist = {(x, z): 0.0 for x in (-1, 1) for z in (0, 1)}
        for (x, z), mass in dist.items():
            p = policy_prob(z, cfg)
            for action, p_action in ((0, 1 - p), (1, p)):
                p_next = next_state_prob(x, z, action, cfg)
                next_dist[(x, 0)] += mass * p_action * (1 - p_next)
                next_dist[(x, 1)] += mass * p_action * p_next
        dist = next_dist
    return dist


def state_space(horizon: int, start: int) -> tuple[list[tuple[int, int, int]], dict[tuple[int, int, int], int]]:
    length = horizon - start + 1
    states = [(x, z, b) for x in (-1, 1) for z in (0, 1) for b in range(length + 1)]
    return states, {state: idx for idx, state in enumerate(states)}


def immediate_utility(
    time_idx: int,
    start: int,
    x: int,
    z: int,
    action: int,
    utility: str,
    cfg: AppendixConfig,
    outcome_weights: np.ndarray,
    action_penalty: np.ndarray,
) -> float:
    offset = time_idx - start
    return (
        outcome_weights[offset] * reward_prob(x, z, action, cfg)
        - action_penalty[offset] * action
    )


def terminal_utility(
    horizon: int,
    start: int,
    x: int,
    z: int,
    burden: int,
    utility: str,
    cfg: AppendixConfig,
) -> float:
    length = horizon - start + 1
    if utility == "distal_endpoint":
        return distal_endpoint_mean(x, z, burden, length, cfg)
    if utility == "distal_burden_adjusted":
        return distal_endpoint_mean(x, z, burden, length, cfg) - cfg.distal_burden_penalty * (
            burden / length
        )
    return 0.0


def q_tables(
    horizon: int,
    start: int,
    utility: str,
    cfg: AppendixConfig,
) -> dict[tuple[int, tuple[int, int, int]], float]:
    states, mapping = state_space(horizon, start)
    outcome_weights, action_penalty = utility_components(horizon, start, utility, cfg)
    value_next = np.array(
        [
            terminal_utility(horizon, start, x, z, burden, utility, cfg)
            for x, z, burden in states
        ],
        dtype=float,
    )
    contrasts: dict[tuple[int, tuple[int, int, int]], float] = {}
    for time_idx in range(horizon, start - 1, -1):
        value_now = np.zeros(len(states), dtype=float)
        for state in states:
            x, z, burden = state
            q_values = np.zeros(2, dtype=float)
            for action in (0, 1):
                q_val = immediate_utility(
                    time_idx,
                    start,
                    x,
                    z,
                    action,
                    utility,
                    cfg,
                    outcome_weights,
                    action_penalty,
                )
                next_burden = min(horizon - start + 1, burden + action)
                p_next = next_state_prob(x, z, action, cfg)
                q_val += (1 - p_next) * value_next[mapping[(x, 0, next_burden)]]
                q_val += p_next * value_next[mapping[(x, 1, next_burden)]]
                q_values[action] = q_val
            p = policy_prob(z, cfg)
            value_now[mapping[state]] = (1 - p) * q_values[0] + p * q_values[1]
            contrasts[(time_idx, state)] = float(q_values[1] - q_values[0])
        value_next = value_now
    return contrasts


def direction_value(
    name: str,
    *,
    time_idx: int,
    start: int,
    horizon: int,
    x: int,
    z: int,
    burden: int,
    oracle_contrasts: dict[tuple[int, tuple[int, int, int]], float],
    cfg: AppendixConfig,
) -> float:
    length = horizon - start + 1
    elapsed = time_idx - start
    if name == "common_up":
        value = 1.0
    elif name == "common_down":
        value = -1.0
    elif name == "early_window":
        value = 1.0 if elapsed < max(1, math.ceil(length / 3)) else 0.0
    elif name == "delayed":
        value = 1.0 if elapsed >= math.floor(length / 2) else 0.0
    elif name == "time_decay":
        value = cfg.discount_gamma ** elapsed
    elif name == "type_personalized":
        value = float(x)
    elif name == "state_aware":
        value = 1.0 if z == 0 else -1.0
    elif name == "burden_aware":
        value = 1.0 if burden <= max(0, elapsed // 2) else -1.0
    elif name == "deployable":
        immediate_contrast = reward_prob(x, z, 1, cfg) - reward_prob(x, z, 0, cfg)
        value = 1.0 if immediate_contrast >= 0 else -1.0
    elif name == "oracle":
        contrast = oracle_contrasts[(time_idx, (x, z, burden))]
        value = 0.0 if abs(contrast) < 1e-14 else math.copysign(1.0, contrast)
    else:
        raise ValueError(f"unknown direction: {name}")
    if abs(value) > 1.0 + 1e-12:
        raise AssertionError(f"direction {name} is not max-normalized")
    return float(value)


def value_and_derivative(
    horizon: int,
    start: int,
    utility: str,
    direction: str,
    epsilon: float,
    cfg: AppendixConfig,
    *,
    derivative: bool = False,
) -> tuple[float, float | None]:
    states, mapping = state_space(horizon, start)
    outcome_weights, action_penalty = utility_components(horizon, start, utility, cfg)
    oracle_contrasts = q_tables(horizon, start, utility, cfg)
    dist = np.zeros(len(states), dtype=float)
    deriv_dist = np.zeros(len(states), dtype=float)
    for (x, z), mass in xz_distribution_at_start(start, cfg).items():
        dist[mapping[(x, z, 0)]] = mass
    value = 0.0
    theta = 0.0
    length = horizon - start + 1
    for time_idx in range(start, horizon + 1):
        next_dist = np.zeros_like(dist)
        next_deriv = np.zeros_like(dist)
        for state in states:
            idx = mapping[state]
            mass = dist[idx]
            deriv_mass = deriv_dist[idx]
            if mass == 0.0 and deriv_mass == 0.0:
                continue
            x, z, burden = state
            p = policy_prob(z, cfg)
            g_val = direction_value(
                direction,
                time_idx=time_idx,
                start=start,
                horizon=horizon,
                x=x,
                z=z,
                burden=burden,
                oracle_contrasts=oracle_contrasts,
                cfg=cfg,
            )
            q = expit(logit(p) + epsilon * g_val)
            dq0 = p * (1 - p) * g_val if derivative else 0.0
            for action, p_action, d_action in ((0, 1 - q, -dq0), (1, q, dq0)):
                immediate = immediate_utility(
                    time_idx,
                    start,
                    x,
                    z,
                    action,
                    utility,
                    cfg,
                    outcome_weights,
                    action_penalty,
                )
                value += mass * p_action * immediate
                theta += (deriv_mass * p_action + mass * d_action) * immediate
                next_burden = min(length, burden + action)
                p_next = next_state_prob(x, z, action, cfg)
                for next_z, p_z in ((0, 1 - p_next), (1, p_next)):
                    next_idx = mapping[(x, next_z, next_burden)]
                    flow = mass * p_action * p_z
                    d_flow = (deriv_mass * p_action + mass * d_action) * p_z
                    next_dist[next_idx] += flow
                    next_deriv[next_idx] += d_flow
        dist = next_dist
        deriv_dist = next_deriv
    for state in states:
        idx = mapping[state]
        mass = dist[idx]
        deriv_mass = deriv_dist[idx]
        if mass == 0.0 and deriv_mass == 0.0:
            continue
        x, z, burden = state
        terminal = terminal_utility(horizon, start, x, z, burden, utility, cfg)
        value += mass * terminal
        theta += deriv_mass * terminal
    return float(value), float(theta) if derivative else None


def direction_standardization(
    horizon: int,
    start: int,
    utility: str,
    direction: str,
    cfg: AppendixConfig,
) -> dict[str, float]:
    states, mapping = state_space(horizon, start)
    oracle_contrasts = q_tables(horizon, start, utility, cfg)
    dist = np.zeros(len(states), dtype=float)
    for (x, z), mass in xz_distribution_at_start(start, cfg).items():
        dist[mapping[(x, z, 0)]] = mass

    length = horizon - start + 1
    d_net = 0.0
    d_pos = 0.0
    d_neg = 0.0
    kl_sq = 0.0
    for time_idx in range(start, horizon + 1):
        next_dist = np.zeros_like(dist)
        for state in states:
            idx = mapping[state]
            mass = dist[idx]
            if mass == 0.0:
                continue
            x, z, burden = state
            p = policy_prob(z, cfg)
            g_val = direction_value(
                direction,
                time_idx=time_idx,
                start=start,
                horizon=horizon,
                x=x,
                z=z,
                burden=burden,
                oracle_contrasts=oracle_contrasts,
                cfg=cfg,
            )
            weight = p * (1 - p)
            d_net += mass * weight * g_val
            d_pos += mass * weight * max(g_val, 0.0)
            d_neg += mass * weight * max(-g_val, 0.0)
            kl_sq += mass * weight * g_val**2

            for action, p_action in ((0, 1 - p), (1, p)):
                next_burden = min(length, burden + action)
                p_next = next_state_prob(x, z, action, cfg)
                next_dist[mapping[(x, 0, next_burden)]] += mass * p_action * (1 - p_next)
                next_dist[mapping[(x, 1, next_burden)]] += mass * p_action * p_next
        dist = next_dist

    d_move = d_pos + d_neg
    kl_norm = math.sqrt(kl_sq)
    return {
        "d_net": float(d_net),
        "d_pos": float(d_pos),
        "d_neg": float(d_neg),
        "d_move": float(d_move),
        "kl_norm": float(kl_norm),
    }


def evaluate_row(
    horizon: int,
    start: int,
    utility: str,
    direction: str,
    cfg: AppendixConfig,
    fd_epsilon: float,
    value_epsilon: float,
) -> dict[str, object]:
    base, theta = value_and_derivative(
        horizon,
        start,
        utility,
        direction,
        0.0,
        cfg,
        derivative=True,
    )
    plus_fd, _ = value_and_derivative(
        horizon,
        start,
        utility,
        direction,
        fd_epsilon,
        cfg,
    )
    minus_fd, _ = value_and_derivative(
        horizon,
        start,
        utility,
        direction,
        -fd_epsilon,
        cfg,
    )
    finite_difference = (plus_fd - minus_fd) / (2 * fd_epsilon)
    minus_value, _ = value_and_derivative(
        horizon,
        start,
        utility,
        direction,
        -value_epsilon,
        cfg,
    )
    plus_value, _ = value_and_derivative(
        horizon,
        start,
        utility,
        direction,
        value_epsilon,
        cfg,
    )
    standardization = direction_standardization(horizon, start, utility, direction, cfg)
    d_net = standardization["d_net"]
    d_move = standardization["d_move"]
    kl_norm = standardization["kl_norm"]
    return {
        "horizon": horizon,
        "start": start,
        "utility": utility,
        "direction": direction,
        "value_minus": minus_value,
        "value_zero": base,
        "value_plus": plus_value,
        "derivative": theta,
        "finite_difference": finite_difference,
        "abs_fd_error": abs(float(theta) - finite_difference),
        **standardization,
        "theta_per_net": float(theta / d_net) if abs(d_net) > 1e-12 else float("nan"),
        "theta_per_move": float(theta / d_move) if d_move > 0 else float("nan"),
        "theta_per_kl": float(theta / kl_norm) if kl_norm > 0 else float("nan"),
    }


def fmt(value: object, digits: int = 4) -> str:
    number = float(value)
    if abs(number) < 0.5 * 10 ** (-digits):
        number = 0.0
    return f"{number:.{digits}f}"


def fmt_sci(value: object, digits: int = 1) -> str:
    return f"{float(value):.{digits}e}"


def write_utility_table(path: Path, rows: list[dict[str, object]], value_epsilon: float) -> None:
    lines = [
        r"\begin{tabular}{lrrrrr}",
        r"\hline",
        rf"Utility & $V(-{value_epsilon:.2f})$ & $V(0)$ & $V({value_epsilon:.2f})$ & Deriv. & FD check \\",
        r"\hline",
    ]
    for row in rows:
        lines.append(
            f"{UTILITY_LABELS[str(row['utility'])]} & "
            f"{fmt(row['value_minus'])} & {fmt(row['value_zero'])} & "
            f"{fmt(row['value_plus'])} & {fmt(row['derivative'])} & "
            f"{fmt(row['finite_difference'])} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_direction_table(path: Path, rows: list[dict[str, object]], value_epsilon: float) -> None:
    lines = [
        r"\begin{tabular}{llrrrrr}",
        r"\hline",
        rf"Direction & Class & Deriv. & $D_{{\mathrm{{net}}}}$ & $D_{{\mathrm{{move}}}}$ & $\|g\|_M$ & $V({value_epsilon:.2f})-V(0)$ \\",
        r"\hline",
    ]
    for row in rows:
        gain = float(row["value_plus"]) - float(row["value_zero"])
        lines.append(
            f"{DIRECTION_LABELS[str(row['direction'])]} & "
            f"{DIRECTION_CLASSES[str(row['direction'])]} & "
            f"{fmt(row['derivative'])} & {fmt(row['d_net'])} & "
            f"{fmt(row['d_move'])} & {fmt(row['kl_norm'])} & "
            f"{fmt(gain)} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_horizon_table(path: Path, rows: list[dict[str, object]]) -> None:
    lines = [
        r"\begin{tabular}{rrrrrr}",
        r"\hline",
        r"$T$ & $t$ & Common deriv. & Common FD error & Type deriv. & Type FD error \\",
        r"\hline",
    ]
    for row in rows:
        lines.append(
            f"{int(row['horizon'])} & {int(row['start'])} & "
            f"{fmt(row['common_derivative'])} & {fmt_sci(row['common_abs_fd_error'])} & "
            f"{fmt(row['type_derivative'])} & {fmt_sci(row['type_abs_fd_error'])} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate appendix utility and tilt tables for the manuscript."
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("simulation_study") / "output" / "appendix_tilts",
    )
    parser.add_argument("--fd-epsilon", type=float, default=1e-5)
    parser.add_argument("--value-epsilon", type=float, default=0.25)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = AppendixConfig()
    args.out.mkdir(parents=True, exist_ok=True)

    utility_rows = [
        evaluate_row(100, 1, utility, "common_up", cfg, args.fd_epsilon, args.value_epsilon)
        for utility in UTILITY_LABELS
    ]
    direction_rows = [
        evaluate_row(100, 1, "full_average", direction, cfg, args.fd_epsilon, args.value_epsilon)
        for direction in DIRECTIONS
    ]
    horizon_rows = []
    for horizon, start in ((30, 1), (30, 15), (60, 1), (60, 30), (100, 1), (100, 50)):
        common = evaluate_row(
            horizon,
            start,
            "full_average",
            "common_up",
            cfg,
            args.fd_epsilon,
            args.value_epsilon,
        )
        personalized = evaluate_row(
            horizon,
            start,
            "full_average",
            "type_personalized",
            cfg,
            args.fd_epsilon,
            args.value_epsilon,
        )
        horizon_rows.append(
            {
                "horizon": horizon,
                "start": start,
                "common_derivative": common["derivative"],
                "common_abs_fd_error": common["abs_fd_error"],
                "type_derivative": personalized["derivative"],
                "type_abs_fd_error": personalized["abs_fd_error"],
            }
        )

    curve_rows = []
    epsilon_grid = [-0.50, -0.25, 0.0, 0.25, 0.50]
    curve_specs = [
        ("full_average", "common_up"),
        ("full_average", "type_personalized"),
        ("discounted", "common_up"),
        ("terminal", "oracle"),
        ("burden_penalized", "burden_aware"),
        ("distal_endpoint", "common_up"),
        ("distal_burden_adjusted", "common_up"),
    ]
    for utility, direction in curve_specs:
        for epsilon in epsilon_grid:
            value, _ = value_and_derivative(
                100,
                1,
                utility,
                direction,
                epsilon,
                cfg,
            )
            curve_rows.append(
                {
                    "horizon": 100,
                    "start": 1,
                    "utility": utility,
                    "direction": direction,
                    "epsilon": epsilon,
                    "value": value,
                }
            )

    max_error = max(
        float(row["abs_fd_error"])
        for group in (utility_rows, direction_rows)
        for row in group
    )
    max_error = max(
        max_error,
        max(float(row["common_abs_fd_error"]) for row in horizon_rows),
        max(float(row["type_abs_fd_error"]) for row in horizon_rows),
    )
    if max_error > 5e-8:
        raise RuntimeError(f"finite-difference check failed: max error {max_error}")

    utility_csv = args.out / "appendix_utility_summary.csv"
    direction_csv = args.out / "appendix_direction_summary.csv"
    horizon_csv = args.out / "appendix_horizon_start_summary.csv"
    curves_csv = args.out / "appendix_value_curves.csv"
    utility_tex = args.out / "appendix_utility_summary.tex"
    direction_tex = args.out / "appendix_direction_summary.tex"
    horizon_tex = args.out / "appendix_horizon_start_summary.tex"

    write_csv(utility_csv, utility_rows)
    write_csv(direction_csv, direction_rows)
    write_csv(horizon_csv, horizon_rows)
    write_csv(curves_csv, curve_rows)
    write_utility_table(utility_tex, utility_rows, args.value_epsilon)
    write_direction_table(direction_tex, direction_rows, args.value_epsilon)
    write_horizon_table(horizon_tex, horizon_rows)

    command = (
        "uv run python simulation_study/simulate_appendix_utilities_tilts.py "
        f"--fd-epsilon {args.fd_epsilon} --value-epsilon {args.value_epsilon} "
        f"--out {args.out}"
    )
    write_run_manifest(
        args.out / "run_manifest.json",
        script_path=Path("simulation_study/simulate_appendix_utilities_tilts.py"),
        command=command,
        parameters={
            "fd_epsilon": args.fd_epsilon,
            "value_epsilon": args.value_epsilon,
            "horizons_and_starts": [
                [30, 1],
                [30, 15],
                [60, 1],
                [60, 30],
                [100, 1],
                [100, 50],
            ],
        },
        scientific_design={
            "normalization": "all listed directions satisfy sup |g_u(H_u)| <= 1",
            "utilities": UTILITY_LABELS,
            "directions": DIRECTION_LABELS,
            "distal_endpoint": {
                "mean_model": (
                    "expit(distal_intercept + distal_type * X + "
                    "distal_state * Z_{T+1} + distal_type_state * X * Z_{T+1})"
                ),
                "distal_intercept": cfg.distal_intercept,
                "distal_type": cfg.distal_type,
                "distal_state": cfg.distal_state,
                "distal_type_state": cfg.distal_type_state,
                "distal_burden_penalty": cfg.distal_burden_penalty,
            },
            "max_abs_derivative_finite_difference_error": max_error,
        },
        outputs=[
            utility_csv,
            direction_csv,
            horizon_csv,
            curves_csv,
            utility_tex,
            direction_tex,
            horizon_tex,
        ],
    )

    print(f"max finite-difference error: {max_error:.3e}")


if __name__ == "__main__":
    main()
