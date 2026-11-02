"""Backward working regressions and participant cross-fitting.

Feature callbacks receive (predecision_states, actions, zero_based_time).
They may use arbitrary observed-history dimensions. No mechanism, truth or
generator is imported here. The caller is responsible for predictable features
and for participant folds chosen independently of outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .scores import assignment_arrays


@dataclass(frozen=True)
class ContinuationFit:
    """Training fit; prediction tuple order is observed action, action 0, action 1.

    Coefficients and diagnostics are ordered from time zero through T-1.
    Training predictions are in-sample and must never be reported as held-out
    predictions. Arrays are retained in memory; freezing prevents attribute
    replacement, not mutation of the contained arrays.
    """

    coefficients: tuple[np.ndarray, ...]
    training_predictions: tuple[np.ndarray, np.ndarray, np.ndarray]
    design_ranks: tuple[int, ...]
    constant_responses: tuple[bool, ...]


def _regression_arrays(features, response):
    features, response = np.asarray(features, dtype=float), np.asarray(response, dtype=float)
    if (features.ndim != 2 or min(features.shape) < 1
            or not np.all(np.isfinite(features))):
        raise ValueError("features must be a nonempty finite (n,p) matrix")
    if (response.ndim not in (1, 2) or response.shape[0] != len(features)
            or (response.ndim == 2 and response.shape[1] < 1)
            or not np.all(np.isfinite(response))):
        raise ValueError("response must be finite with shape (n,) or (n,d), d >= 1")
    return features, response


def least_squares(features, response, *, preserve_constant=False):
    """OLS, optionally preserving exact constant responses with an intercept.

    The optional branch requires the first feature to be identically one. It
    is useful for exactly zero derivative continuations, including singular
    designs; it does not change the least-squares objective. Inputs have shape
    (n,p) and (n,) or (n,d); returns (p,) or (p,d) coefficients. Singular designs
    use NumPy's minimum-norm least-squares solution unless the constant branch
    applies. No fitted values or covariance are inferred from training rows.
    """
    features, response = _regression_arrays(features, response)
    if preserve_constant and np.all(response == response[0]):
        if not np.all(features[:, 0] == 1):
            raise ValueError("constant preservation requires an intercept as the first feature")
        coefficients = np.zeros((features.shape[1], *response.shape[1:]))
        coefficients[0] = response[0]
        return coefficients
    return np.linalg.lstsq(features, response, rcond=None)[0]


def ridge_from_moments(gram, rhs, penalty, *, unpenalized_intercept=True,
                       singular_fallback="lstsq"):
    """Fit ridge from supplied X.T@X and X.T@y without rebuilding row data.

    This is the shared solver for participant-cached application fits and dense
    trajectory fits. ``gram`` has shape (p,p); ``rhs`` has shape (p,) or (p,d).
    The caller must form both from the same training rows, and ensure the first
    column of X is an intercept when leaving it unpenalized. Moment arrays alone
    cannot verify either condition. Cached moments may be summed in a caller's
    original order to preserve the recorded numerical protocol.

    Singular systems use least squares on the penalized normal equations by
    default. ``singular_fallback="pinv"`` retains the product-weight diagnostic's
    pseudoinverse convention; None propagates LinAlgError, retaining the
    historical dense continuation solver's failure behavior.
    """
    gram, rhs = np.asarray(gram, dtype=float), np.asarray(rhs, dtype=float)
    if (gram.ndim != 2 or gram.shape[0] < 1 or gram.shape[0] != gram.shape[1]
            or not np.all(np.isfinite(gram))):
        raise ValueError("gram must be a nonempty finite square matrix")
    if (rhs.ndim not in (1, 2) or rhs.shape[0] != gram.shape[0]
            or (rhs.ndim == 2 and rhs.shape[1] < 1)
            or not np.all(np.isfinite(rhs))):
        raise ValueError("rhs must be finite with shape (p,) or (p,d), d >= 1")
    penalty = np.asarray(penalty, dtype=float)
    if penalty.ndim != 0 or not np.isfinite(penalty) or penalty < 0:
        raise ValueError("ridge penalty must be finite and nonnegative")
    if singular_fallback not in (None, "lstsq", "pinv"):
        raise ValueError("singular_fallback must be None, 'lstsq', or 'pinv'")
    ridge = penalty * np.eye(gram.shape[0], dtype=float)
    if unpenalized_intercept:
        ridge[0, 0] = 0.
    system = gram + ridge
    try:
        return np.linalg.solve(system, rhs)
    except np.linalg.LinAlgError:
        if singular_fallback is None:
            raise
        if singular_fallback == "pinv":
            return np.linalg.pinv(system) @ rhs
        return np.linalg.lstsq(system, rhs, rcond=None)[0]


def ridge_regression(features, response, penalty, *, unpenalized_intercept=True,
                     singular_fallback=None):
    """Dense ridge fit using the same solver as cached application moments.

    The optional unpenalized first column must be an intercept. Shape contracts
    match ``least_squares``. Singular systems raise by default to preserve the
    historical simulation behavior; explicitly opt into the normal-equation
    least-squares fallback with ``singular_fallback="lstsq"`` or the documented
    pseudoinverse convention with ``singular_fallback="pinv"``.
    """
    features, response = _regression_arrays(features, response)
    if unpenalized_intercept and not np.all(features[:, 0] == 1):
        raise ValueError("unpenalized first column must be an intercept")
    return ridge_from_moments(
        features.T @ features, features.T @ response, penalty,
        unpenalized_intercept=unpenalized_intercept, singular_fallback=singular_fallback,
    )


def _observed(states, actions, probabilities):
    actions, probabilities = assignment_arrays(actions, probabilities)
    states = np.asarray(states)
    if states.ndim < 2 or states.shape[:2] != actions.shape or not np.all(np.isfinite(states)):
        raise ValueError("states must be finite and begin with dimensions (n,T)")
    return states, actions, probabilities


def _predict(states, action, time, coefficient, feature_fn, predict_fn):
    if predict_fn is None:
        value = feature_fn(states, action, time) @ coefficient
    else:
        value = predict_fn(states, action, time, coefficient)
    value = np.asarray(value, dtype=float)
    if value.shape != (len(states), *coefficient.shape[1:]) or not np.all(np.isfinite(value)):
        raise ValueError("prediction callback must return finite participant responses")
    return value


def _response_arrays(actions, rewards, terminal, post_fit_additions):
    n, horizon = actions.shape
    supplied = [np.asarray(x, dtype=float) for x in (rewards, post_fit_additions) if x is not None]
    if terminal is not None:
        terminal = np.asarray(terminal, dtype=float)
        if terminal.ndim not in (1, 2) or terminal.shape[0] != n:
            raise ValueError("terminal must have shape (n,) or (n,d)")
        trailing = terminal.shape[1:]
    else:
        trailing = supplied[0].shape[2:] if supplied else ()
        terminal = np.zeros((n, *trailing))
    shape = (n, horizon, *trailing)
    rewards = np.zeros(shape) if rewards is None else np.asarray(rewards, dtype=float)
    additions = np.zeros(shape) if post_fit_additions is None else np.asarray(post_fit_additions, dtype=float)
    if (rewards.shape != shape or additions.shape != shape or len(trailing) > 1
            or (trailing and trailing[0] < 1)):
        raise ValueError("rewards/additions must have matching shape (n,T) or (n,T,d)")
    if not all(np.all(np.isfinite(x)) for x in (terminal, rewards, additions)):
        raise ValueError("regression responses must be finite")
    return rewards, terminal, additions


def fit_continuation(states, actions, probabilities, feature_fn, *, rewards=None,
                     terminal=None, post_fit_additions=None, fit_fn=None,
                     predict_fn=None, recursive=True, calculate_ranks=False,
                     design_mean_fn=None):
    """Fit backward Q or derivative continuations on training participants only.

    Regress rewards[:,k] + next_value, average fitted action predictions under
    the supplied known p, then add post_fit_additions[:,k]. A derivative pass
    uses zero rewards/terminal and g*p*(1-p)*Delta_Q as post-fit additions.
    Setting recursive=False fits separate complete-utility means: provide U
    repeated over times as rewards. fit_fn returns coefficients. Optional
    design_mean_fn(states,p,time,coefficient) preserves specialized evaluators.
    """
    states, actions, probabilities = _observed(states, actions, probabilities)
    rewards, terminal, additions = _response_arrays(actions, rewards, terminal, post_fit_additions)
    n, horizon = actions.shape
    predictions = tuple(np.zeros_like(rewards) for _ in range(3))
    coefficients, ranks, constants = [None] * horizon, [0] * horizon, [False] * horizon
    next_value = terminal.copy()
    fit_fn = least_squares if fit_fn is None else fit_fn
    for k in range(horizon - 1, -1, -1):
        feature = np.asarray(feature_fn(states[:, k], actions[:, k], k), dtype=float)
        if feature.ndim != 2 or feature.shape[0] != n or feature.shape[1] < 1 or not np.all(np.isfinite(feature)):
            raise ValueError("feature callback must return a finite (n,feature_count) matrix")
        response = rewards[:, k] + next_value if recursive else rewards[:, k]
        constants[k] = bool(np.all(response == response[0]))
        coefficient = np.asarray(fit_fn(feature, response), dtype=float)
        if coefficient.shape != (feature.shape[1], *response.shape[1:]) or not np.all(np.isfinite(coefficient)):
            raise ValueError("fit callback must return finite matching coefficients")
        coefficients[k] = coefficient
        if calculate_ranks:
            ranks[k] = int(np.linalg.matrix_rank(feature))
        for output, action in zip(predictions, (actions[:, k], np.zeros(n, dtype=int), np.ones(n, dtype=int))):
            output[:, k] = _predict(states[:, k], action, k, coefficient, feature_fn, predict_fn)
        p = probabilities[:, k]
        if response.ndim == 2:
            p = p[:, None]
        if design_mean_fn is None:
            next_value = p * predictions[2][:, k] + (1 - p) * predictions[1][:, k]
        else:
            next_value = np.asarray(design_mean_fn(states[:, k], probabilities[:, k], k, coefficient))
            if next_value.shape != response.shape or not np.all(np.isfinite(next_value)):
                raise ValueError("design mean callback must return finite participant responses")
        next_value = next_value + additions[:, k]
    return ContinuationFit(tuple(coefficients), predictions, tuple(ranks), tuple(constants))


def predict_continuation(fitted, states, actions, feature_fn, *, predict_fn=None):
    """Return Q at observed actions, all-zero actions and all-one actions.

    Evaluation uses no outcomes. Supply the training fit's same feature and
    prediction callbacks; a ContinuationFit does not retain those functions.
    Each output is (n,T) or (n,T,d), matching the fitted response dimension.
    """
    actions = np.asarray(actions, dtype=float)
    states, actions, _ = _observed(states, actions, .5)
    if len(fitted.coefficients) != actions.shape[1]:
        raise ValueError("evaluation horizon differs from fitted horizon")
    shape = (*actions.shape, *fitted.coefficients[0].shape[1:])
    outputs = tuple(np.zeros(shape) for _ in range(3))
    for k, coefficient in enumerate(fitted.coefficients):
        for output, action in zip(outputs, (actions[:, k], np.zeros(len(actions), dtype=int), np.ones(len(actions), dtype=int))):
            output[:, k] = _predict(states[:, k], action, k, coefficient, feature_fn, predict_fn)
    return outputs


def participant_splits(fold_ids, n):
    """Yield (label, training_mask, validation_mask) in sorted label order.

    All rows for a participant must have been combined before assigning folds.
    Labels may be nonconsecutive integers; each held-out fold has a nonempty
    complement. Independence of the supplied labels from outcomes is a caller
    obligation, not a property this shape check can establish.
    """
    folds = np.asarray(fold_ids)
    if folds.shape != (n,) or not np.issubdtype(folds.dtype, np.integer) or len(np.unique(folds)) < 2:
        raise ValueError("fold_ids must be an integer participant vector with at least two nonempty folds")
    for label in np.unique(folds):
        yield label, folds != label, folds == label


def crossfit_continuation(states, actions, probabilities, fold_ids, feature_fn, **kwargs):
    """Return held-out predictions with one complete fit per participant fold.

    Array-valued responses/additions are subset by participant; callbacks are
    reused unchanged and must not capture held-out outcomes. Learned derivative
    additions need a separate ordinary Q fit inside each outer training set:
    construct those with fit_continuation/predict_continuation, not global Q
    predictions passed here. Merely subsetting such predictions cannot remove
    information that entered their earlier fits.
    """
    states, actions, probabilities = _observed(states, actions, probabilities)
    rewards, terminal, additions = _response_arrays(actions, kwargs.pop("rewards", None),
                                                    kwargs.pop("terminal", None), kwargs.pop("post_fit_additions", None))
    outputs = tuple(np.zeros_like(rewards) for _ in range(3))
    for _, train, valid in participant_splits(fold_ids, len(actions)):
        fitted = fit_continuation(states[train], actions[train], probabilities[train], feature_fn,
                                  rewards=rewards[train], terminal=terminal[train],
                                  post_fit_additions=additions[train], **kwargs)
        predictions = predict_continuation(fitted, states[valid], actions[valid], feature_fn,
                                            predict_fn=kwargs.get("predict_fn"))
        for output, value in zip(outputs, predictions):
            output[valid] = value
    return outputs
