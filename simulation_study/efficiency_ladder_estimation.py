"""Feasible two-pass score core for the prepared efficiency-ladder experiment.

Importing this module fits nothing, generates no data, and writes no files.
Each input row is one independent participant; columns are predecision times.
The caller supplies participant folds shared by every estimator. There is no
latent-state argument: a noisy analysis must pass only its observed proxies.

Scope is deliberately narrow: fixed T, known constant p, g=1 from a fixed
start onward, and one distal utility per participant. Consequently the full
utility and tail utility coincide. This is not the irregular-time application
runner and does not authorize treating a realized-count average as a tail.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from time import perf_counter

import numpy as np

from incremental_effects.continuation import fit_continuation, participant_splits, least_squares
from incremental_effects import scores as shared_scores
from incremental_effects.inference import standard_error


METHODS = ("direct", "value_baseline", "tail", "prefix", "full")


ESTIMATION_METHODS = (*METHODS[:-1], "full_post", METHODS[-1])


@dataclass(frozen=True)
class TwoPassFit:
    p: float
    start: int
    model: str
    q_coefficients: np.ndarray
    derivative_coefficients: np.ndarray
    design_ranks: tuple[int, ...]
    constant_q_responses: tuple[bool, ...]
    constant_derivative_responses: tuple[bool, ...]
    # Appended defaults preserve the original eight positional arguments.
    derivative_model: str | None = None
    derivative_design_ranks: tuple[int, ...] = ()
    q_fit_seconds: float = 0.0
    derivative_fit_seconds: float = 0.0

    @property
    def horizon(self) -> int:
        return self.q_coefficients.shape[0]


def _validate_states_actions(observed_states, actions):
    states, actions = (np.asarray(x, dtype=float) for x in (observed_states, actions))
    if (states.ndim != 2 or states.shape[0] < 1 or states.shape[1] < 1
            or actions.shape != states.shape):
        raise ValueError("states/actions must have matching shape (n,T)")
    if not all(np.all(np.isfinite(x)) for x in (states, actions)):
        raise ValueError("states and actions must be finite")
    if not np.all(np.isin(actions, (0, 1))):
        raise ValueError("actions must be binary")
    return states, actions


def _validate_arrays(observed_states, actions, utility):
    states, actions = _validate_states_actions(observed_states, actions)
    utility = np.asarray(utility, dtype=float)
    if utility.shape != (len(states),):
        raise ValueError("utility must have shape (n,)")
    if not np.all(np.isfinite(utility)):
        raise ValueError("utility must be finite")
    return states, actions, utility


def _validate_settings(p, start, horizon, model):
    if not np.isscalar(p) or not np.isfinite(p) or not 0 < p < 1:
        raise ValueError("p must be a known constant strictly between zero and one")
    if (not isinstance(start, (int, np.integer)) or isinstance(start, bool)
            or not 1 <= start <= horizon):
        raise ValueError("start must be an integer in [1,T]")
    if model not in ("full", "restricted"):
        raise ValueError("model must be 'full' or 'restricted'")


def working_features(state, action, model):
    """Full: (1, state, A, state*A); restricted omits state*A."""
    state, action = np.asarray(state, dtype=float), np.asarray(action, dtype=float)
    if state.ndim != 1 or action.shape != state.shape:
        raise ValueError("state and action must be matching vectors")
    if model not in ("full", "restricted"):
        raise ValueError("model must be 'full' or 'restricted'")
    columns = [np.ones(len(state)), state, action]
    if model == "full":
        columns.append(state * action)
    return np.column_stack(columns)


def _mean_and_contrast(state, coefficients, p):
    base = coefficients[0] + coefficients[1] * state
    contrast = np.full(len(state), coefficients[2])
    if len(coefficients) == 4:
        contrast += coefficients[3] * state
    return base + p * contrast, contrast, base


def _linear_fit(features, response):
    constant = bool(np.all(response == response[0]))
    coefficients = least_squares(features, response, preserve_constant=True)
    if not np.all(np.isfinite(coefficients)):
        raise ArithmeticError("nonfinite working-regression coefficients")
    return coefficients, constant


def fit_two_pass(observed_states, actions, utility, *, p, start, model="full",
                 derivative_model=None) -> TwoPassFit:
    """Fit continuation and derivative-continuation passes on training people.

    For k=T,...,1 first regress the next continuation on (state_k,A_k).
    The derivative pass regresses the next derivative continuation, then adds
    1(k>=start)*p*(1-p)*delta_k to its design average. It continues before the
    excursion start. derivative_model defaults to model; changing only that
    keyword preserves the Q fit and prefix. No validation people enter either
    pass. Stage times include feature construction and rank diagnostics, but
    exclude input validation and held-out evaluation.
    """
    states, actions, utility = _validate_arrays(observed_states, actions, utility)
    horizon = states.shape[1]
    _validate_settings(p, start, horizon, model)
    derivative_model = model if derivative_model is None else derivative_model
    _validate_settings(p, start, horizon, derivative_model)
    q_started = perf_counter()
    ordinary = fit_continuation(
        states, actions, p,
        lambda state, action, k: working_features(state, action, model),
        terminal=utility, fit_fn=lambda x, y: _linear_fit(x, y)[0],
        predict_fn=lambda state, action, k, coef: (
            _mean_and_contrast(state, coef, p)[2] + action * _mean_and_contrast(state, coef, p)[1]),
        design_mean_fn=lambda state, probability, k, coef: _mean_and_contrast(state, coef, p)[0],
        calculate_ranks=True,
    )
    q = np.stack(ordinary.coefficients)
    fitted = TwoPassFit(
        float(p), int(start), model, q, np.zeros_like(q), ordinary.design_ranks,
        ordinary.constant_responses, (), q_fit_seconds=perf_counter() - q_started,
    )
    return fit_derivative_pass(states, actions, fitted, derivative_model=derivative_model)


def fit_derivative_pass(observed_states, actions, fitted: TwoPassFit, *,
                        derivative_model=None) -> TwoPassFit:
    """Replace only the derivative pass, reusing an existing training Q fit.

    Supply the same training participants used for fitted's Q pass; this helper
    cannot verify their identity and must never receive held-out participants.
    There is no utility input and no Q refit. derivative_model=None inherits the
    Q model, matching fit_two_pass. The returned fit shares q_coefficients with
    fitted. Its derivative time covers only this replacement pass, including
    features, rank diagnostics, and evaluation of the fixed Q contrasts.
    """
    states, actions = _validate_states_actions(observed_states, actions)
    if states.shape[1] != fitted.horizon:
        raise ValueError("training horizon does not match the fitted horizon")
    derivative_model = fitted.model if derivative_model is None else derivative_model
    _validate_settings(fitted.p, fitted.start, fitted.horizon, fitted.model)
    _validate_settings(fitted.p, fitted.start, fitted.horizon, derivative_model)
    started = perf_counter()
    horizon, p, start = fitted.horizon, fitted.p, fitted.start
    local = np.zeros_like(states)
    for k in range(horizon):
        if k + 1 >= start:
            _, delta, _ = _mean_and_contrast(states[:, k], fitted.q_coefficients[k], p)
            local[:, k] = p * (1 - p) * delta
    derivative_fit = fit_continuation(
        states, actions, p,
        lambda state, action, k: working_features(state, action, derivative_model),
        post_fit_additions=local, fit_fn=lambda x, y: _linear_fit(x, y)[0],
        predict_fn=lambda state, action, k, coef: (
            _mean_and_contrast(state, coef, p)[2] + action * _mean_and_contrast(state, coef, p)[1]),
        design_mean_fn=lambda state, probability, k, coef: _mean_and_contrast(state, coef, p)[0],
        calculate_ranks=True,
    )
    derivative = np.stack(derivative_fit.coefficients)
    ranks = derivative_fit.design_ranks
    derivative_constant = derivative_fit.constant_responses
    return replace(
        fitted, derivative_coefficients=derivative,
        constant_derivative_responses=tuple(derivative_constant),
        derivative_model=derivative_model, derivative_design_ranks=ranks,
        derivative_fit_seconds=perf_counter() - started,
    )


def evaluate_two_pass(observed_states, actions, utility, fitted: TwoPassFit) -> dict:
    """Evaluate six scores with the same training-derived nuisance fits.

    Prefix excludes the current assignment. F is subtracted at every time,
    including before start for full; full_post omits only the pre-start F
    control. Controls are used raw, never centered by their
    validation mean. Imperfect predictable fits preserve the marginal target
    under independent training, but do not guarantee smaller variance.
    """
    states, actions, utility = _validate_arrays(observed_states, actions, utility)
    if states.shape[1] != fitted.horizon:
        raise ValueError("evaluation horizon does not match the fitted horizon")
    _validate_settings(fitted.p, fitted.start, fitted.horizon, fitted.model)
    _validate_settings(fitted.p, fitted.start, fitted.horizon,
                       fitted.model if fitted.derivative_model is None else fitted.derivative_model)
    shape = states.shape
    means, deltas, future, q0, q1 = (np.zeros(shape) for _ in range(5))
    q_started = perf_counter()
    for k in range(fitted.horizon):
        means[:, k], deltas[:, k], q0[:, k] = _mean_and_contrast(
            states[:, k], fitted.q_coefficients[k], fitted.p
        )
        q1[:, k] = q0[:, k] + deltas[:, k]
    q_prediction_seconds = perf_counter() - q_started
    e = actions - fitted.p
    active = np.arange(1, fitted.horizon + 1) >= fitted.start
    tilted_score = e * active
    prefix_started = perf_counter()
    prefix_score = np.zeros(shape)
    prefix_score[:, 1:] = np.cumsum(tilted_score[:, :-1], axis=1)
    prefix_control = shared_scores.past_score_control(
        actions, fitted.p, q0, q1, directions=active, contrasts=deltas)
    prefix_evaluation_seconds = perf_counter() - prefix_started
    derivative_started = perf_counter()
    for k in range(fitted.horizon):
        _, future[:, k], _ = _mean_and_contrast(
            states[:, k], fitted.derivative_coefficients[k], fitted.p
        )
    future_control = shared_scores.future_score_control(actions, fitted.p, future)
    pre_start_future = shared_scores.future_score_control(actions, fitted.p, (~active) * future)
    post_start_future = shared_scores.future_score_control(actions, fitted.p, active * future)
    derivative_evaluation_seconds = perf_counter() - derivative_started
    controls = {
        "value": np.sum(active * means * e, axis=1),
        "imbalance": np.sum(active * (1 - 2 * fitted.p) * deltas * e, axis=1),
        "prefix": prefix_control,
        "future": future_control,
        "pre_start_future": pre_start_future,
        "post_start_future": post_start_future,
    }
    contributions = {"direct": shared_scores.direct_contributions(actions, fitted.p, utility, active)}
    contributions["value_baseline"] = contributions["direct"] - controls["value"]
    contributions["tail"] = contributions["value_baseline"] - controls["imbalance"]
    contributions["prefix"] = contributions["tail"] - controls["prefix"]
    contributions["full_post"] = contributions["prefix"] - controls["post_start_future"]
    contributions["full"] = contributions["prefix"] - controls["future"]
    return {"contributions": contributions, "controls": controls,
            "predictions": {"q0": q0, "q1": q1, "delta": deltas,
                            "design_average": means, "future": future},
            "prefix_score": prefix_score,
            "timings": {"q_prediction_seconds": q_prediction_seconds,
                        "prefix_evaluation_seconds": prefix_evaluation_seconds,
                        "derivative_evaluation_seconds": derivative_evaluation_seconds}}


def crossfit_two_pass(observed_states, actions, utility, fold_ids, *, p, start,
                     model="full", derivative_model=None) -> dict:
    """One fit per outer training set, shared by every score in the ladder.

    Rows must already be independent participant trajectories. Supplied fold
    labels should be fixed independently of outcomes. This function neither
    constructs folds nor optimizes the feature set. Rank diagnostics accompany
    results so an eventual experiment driver can report weak fitting support.
    """
    states, actions, utility = _validate_arrays(observed_states, actions, utility)
    _validate_settings(p, start, states.shape[1], model)
    derivative_model = model if derivative_model is None else derivative_model
    _validate_settings(p, start, states.shape[1], derivative_model)
    folds = np.asarray(fold_ids)
    if folds.shape != (len(states),) or not np.issubdtype(folds.dtype, np.integer):
        raise ValueError("fold_ids must be an integer vector of length n")
    labels = np.unique(folds)
    if len(labels) < 2:
        raise ValueError("at least two nonempty participant folds are required")
    contributions = {name: np.zeros(len(states)) for name in ESTIMATION_METHODS}
    controls = {name: np.zeros(len(states))
                for name in ("value", "imbalance", "prefix", "future",
                             "pre_start_future", "post_start_future")}
    predictions = {name: np.zeros(states.shape)
                   for name in ("q0", "q1", "delta", "design_average", "future")}
    fits, diagnostics = {}, []
    for label, train, valid in participant_splits(folds, len(states)):
        fitted = fit_two_pass(states[train], actions[train], utility[train],
                              p=p, start=start, model=model, derivative_model=derivative_model)
        evaluated = evaluate_two_pass(states[valid], actions[valid], utility[valid], fitted)
        for group, output in (("contributions", contributions), ("controls", controls),
                              ("predictions", predictions)):
            for name in output:
                output[name][valid] = evaluated[group][name]
        fits[int(label)] = fitted
        diagnostics.append({
            "fold": int(label), "n_train": int(train.sum()), "n_valid": int(valid.sum()),
            "feature_count": fitted.q_coefficients.shape[1],
            "minimum_design_rank": min(fitted.design_ranks),
            "rank_deficient_times": sum(rank < fitted.q_coefficients.shape[1]
                                         for rank in fitted.design_ranks),
            "q_model": fitted.model, "derivative_model": fitted.derivative_model,
            "q_feature_count": fitted.q_coefficients.shape[1],
            "derivative_feature_count": fitted.derivative_coefficients.shape[1],
            "q_minimum_design_rank": min(fitted.design_ranks),
            "derivative_minimum_design_rank": min(fitted.derivative_design_ranks),
            "q_rank_deficient_times": sum(rank < fitted.q_coefficients.shape[1]
                                           for rank in fitted.design_ranks),
            "derivative_rank_deficient_times": sum(rank < fitted.derivative_coefficients.shape[1]
                                                    for rank in fitted.derivative_design_ranks),
            "continuation_fit_stages": fitted.horizon,
            "derivative_fit_stages": fitted.horizon,
            "nonconstant_derivative_responses": sum(not x for x in fitted.constant_derivative_responses),
            "q_fit_seconds": fitted.q_fit_seconds,
            "derivative_fit_seconds": fitted.derivative_fit_seconds,
            **evaluated["timings"],
        })
    return {
        "contributions": contributions, "controls": controls, "predictions": predictions,
        "estimates": {name: float(values.mean()) for name, values in contributions.items()},
        "standard_errors": {name: float(standard_error(values))
                            for name, values in contributions.items()},
        "fold_fits": fits, "fold_diagnostics": diagnostics,
        "timings": {name: sum(row[name] for row in diagnostics) for name in (
            "q_fit_seconds", "derivative_fit_seconds", "q_prediction_seconds",
            "prefix_evaluation_seconds", "derivative_evaluation_seconds")},
        "metadata": {"n_participants": len(states), "horizon": states.shape[1],
                     "p": float(p), "start": int(start), "model": model,
                     "q_model": model, "derivative_model": derivative_model,
                     "timing_scope": "Fit stages include features and rank diagnostics; evaluation stages exclude common score assembly. Timings are elapsed seconds, not regression counts.",
                     "scope": "Fixed-horizon distal utility, supplied observed states only; no inference guarantee from these diagnostics."},
    }
