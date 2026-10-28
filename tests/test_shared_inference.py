"""Checks use fixed participant arrays; no simulation law enters inference."""
import numpy as np
import pytest

from incremental_effects.inference import (
    NORMAL_975,
    contribution_covariance,
    interval_covers,
    mean_covariance,
    participant_summary,
    standard_error,
    wald_interval,
)


def test_scalar_mean_and_covariance_scales():
    result = participant_summary([1., 2., 4., 5.])
    assert result["n"] == 4
    assert result["mean"] == 3.
    assert result["covariance"] == pytest.approx(10 / 3)
    assert result["mean_covariance"] == pytest.approx(5 / 6)
    assert result["se"] ** 2 == pytest.approx(result["mean_covariance"])


def test_vector_inference_keeps_correlations_and_coordinate_order():
    values = np.array([[1., -2.], [2., -4.], [4., -8.], [5., -10.]])
    expected_covariance = np.array([[10 / 3, -20 / 3], [-20 / 3, 40 / 3]])
    result = participant_summary(values)
    np.testing.assert_allclose(result["mean"], [3., -6.])
    np.testing.assert_allclose(result["covariance"], expected_covariance)
    np.testing.assert_allclose(result["mean_covariance"], expected_covariance / 4)
    np.testing.assert_allclose(result["se"] ** 2, np.diag(expected_covariance) / 4)
    np.testing.assert_allclose(mean_covariance(values[:, ::-1]), expected_covariance[::-1, ::-1] / 4)


def test_linear_contrast_uses_full_joint_covariance():
    values = np.array([[1., 3.], [2., 0.], [4., 1.], [7., 6.]])
    contrast = np.array([.5, -2.])
    assert standard_error(values @ contrast) ** 2 == pytest.approx(
        contrast @ mean_covariance(values) @ contrast)


def test_scalar_and_single_coordinate_vector_shapes_are_distinct():
    values = np.array([1., 2., 4.])
    assert np.shape(contribution_covariance(values)) == ()
    assert np.shape(contribution_covariance(values[:, None])) == (1, 1)
    assert np.shape(standard_error(values[:, None])) == (1,)
    np.testing.assert_allclose(contribution_covariance(values[:, None]), [[contribution_covariance(values)]])


def test_shift_and_scale_equivariance_and_zero_variance():
    values = np.array([-1., 2., 5., 8.])
    assert standard_error(values + 100) == standard_error(values)
    assert standard_error(-3 * values) == pytest.approx(3 * standard_error(values))
    assert standard_error(np.ones(4)) == 0
    assert wald_interval(2., 0.) == (2., 2.)
    assert interval_covers(2., 0., 2.)
    assert not interval_covers(2., 0., 2.0001)


def test_explicit_legacy_cutoff_preserves_boundary_coverage():
    value = (1.96 + NORMAL_975) / 2
    assert interval_covers(0., 1., value, critical_value=1.96)
    assert not interval_covers(0., 1., value)
    low, high = wald_interval([0., 2.], [1., .5], critical_value=1.96)
    np.testing.assert_allclose(low, [-1.96, 1.02])
    np.testing.assert_allclose(high, [1.96, 2.98])
    np.testing.assert_array_equal(interval_covers([0., 2.], [1., .5], 0., critical_value=1.96), [True, False])


@pytest.mark.parametrize("values", [[], [1.], [[1., 2.]], np.empty((3, 0)),
                                  np.ones((2, 3, 1)), [0., np.nan], [0., np.inf]])
def test_invalid_contribution_units_are_rejected(values):
    for function in (standard_error, contribution_covariance, mean_covariance, participant_summary):
        with pytest.raises(ValueError):
            function(values)


@pytest.mark.parametrize("estimate,se,critical", [([1., 2.], 1., 1.96),
                                                (0., -1., 1.96),
                                                (np.nan, 1., 1.96),
                                                (0., np.inf, 1.96),
                                                (0., 1., 0.),
                                                (0., 1., np.inf),
                                                (0., 1., [1.96])])
def test_invalid_wald_inputs_are_rejected(estimate, se, critical):
    with pytest.raises(ValueError):
        wald_interval(estimate, se, critical_value=critical)
    with pytest.raises(ValueError):
        interval_covers(estimate, se, 0., critical_value=critical)


def test_reference_shape_cannot_broadcast_into_a_different_comparison():
    with pytest.raises(ValueError):
        interval_covers([0., 1.], [1., 1.], [[0.], [1.]])
    with pytest.raises(ValueError):
        interval_covers(0., 1., np.nan)
