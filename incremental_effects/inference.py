"""Inference from supplied participant contributions, independent of any DGP.

Rows are independent sampling units (whole participants), not decision times.
The caller supplies already constructed scalar or vector contributions. This
module neither fits nuisance functions nor knows a simulation's target or law.
Its sample covariance is the usual contribution/sandwich covariance estimate;
validity of that inference still requires the caller's statistical assumptions.
"""
from __future__ import annotations

import numpy as np

NORMAL_975 = 1.959963984540054


def _contributions(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.ndim not in (1, 2) or values.shape[0] < 2:
        raise ValueError("contributions must have shape (n,) or (n,d), with n >= 2")
    if values.ndim == 2 and values.shape[1] == 0:
        raise ValueError("vector contributions must have at least one coordinate")
    if not np.all(np.isfinite(values)):
        raise ValueError("contributions must be finite")
    return values


def _scalar_or_array(value):
    return float(value) if np.ndim(value) == 0 else value


def contribution_covariance(values):
    """Sample covariance of participant contributions, with ddof=1.

    Returns a scalar for (n,) input and a (d,d) matrix for (n,d) input,
    including a (1,1) matrix for a single vector coordinate. This is NOT
    the covariance of the sample mean; use ``mean_covariance`` for that.
    """
    values = _contributions(values)
    if values.ndim == 1:
        return float(np.var(values, ddof=1))
    return np.atleast_2d(np.cov(values, rowvar=False, ddof=1))


def mean_covariance(values):
    """Covariance of the mean contribution: contribution covariance divided by n."""
    values = _contributions(values)
    return contribution_covariance(values) / len(values)


def standard_error(values):
    """Coordinatewise sample SD / sqrt(n), preserving a scalar input's shape."""
    values = _contributions(values)
    return _scalar_or_array(np.std(values, axis=0, ddof=1) / np.sqrt(len(values)))


def participant_summary(values) -> dict:
    """Return mean, SE and both explicitly named covariance scales.

    For vector contributions, coordinates retain their supplied order; no
    independence between coordinates is assumed and no covariance is discarded.
    """
    values = _contributions(values)
    covariance = contribution_covariance(values)
    return {
        "n": len(values),
        "mean": _scalar_or_array(np.mean(values, axis=0)),
        "se": standard_error(values),
        "covariance": covariance,
        "mean_covariance": covariance / len(values),
    }


def _wald_inputs(estimate, se, critical_value):
    estimate, se = np.asarray(estimate, dtype=float), np.asarray(se, dtype=float)
    critical_value = np.asarray(critical_value, dtype=float)
    if estimate.shape != se.shape:
        raise ValueError("estimate and se must have the same shape")
    if (not np.all(np.isfinite(estimate)) or not np.all(np.isfinite(se))
            or np.any(se < 0)):
        raise ValueError("estimates must be finite and standard errors finite and nonnegative")
    if critical_value.ndim != 0 or not np.isfinite(critical_value) or critical_value <= 0:
        raise ValueError("critical_value must be a finite positive scalar")
    return estimate, se, float(critical_value)


def wald_interval(estimate, se, *, critical_value=NORMAL_975):
    """Pointwise Wald endpoints; simultaneous inference needs its own cutoff.

    Historical studies using 1.96 pass that value explicitly rather than
    silently changing their reported coverage at a boundary.
    """
    estimate, se, critical_value = _wald_inputs(estimate, se, critical_value)
    return (_scalar_or_array(estimate - critical_value * se),
            _scalar_or_array(estimate + critical_value * se))


def interval_covers(estimate, se, value, *, critical_value=NORMAL_975):
    """Whether a pointwise interval contains a supplied scalar or matched array.

    This helper also supports checking Monte Carlo coverage when the caller
    supplies truth. The reference value is not inferred from a study or DGP.
    """
    estimate, se, critical_value = _wald_inputs(estimate, se, critical_value)
    value = np.asarray(value, dtype=float)
    if value.shape not in ((), estimate.shape) or not np.all(np.isfinite(value)):
        raise ValueError("reference value must be finite and scalar or match the estimate shape")
    covered = np.abs(estimate - value) <= critical_value * se
    return bool(covered) if covered.ndim == 0 else covered
