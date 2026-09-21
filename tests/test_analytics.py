"""Tests for the WCA analytics pipeline.

The core claim is that the estimator recovers a known rate. These pin that,
plus the two bugs that had to be fixed to make it true.
"""

from __future__ import annotations

import numpy as np
import pytest

from twistlab.analytics.curves import (best_of_n_correction, cv_from_single_average_ratio,
                              fit_curve, fit_with_correction)
from twistlab.analytics.simulate import Career, SimConfig, population, simulate_career


def test_fit_is_exact_without_noise():
    c = Career(t0=10.0, a=40.0, rate=0.8, cv=0.25, cv_floor=0.08)
    n = np.arange(40, dtype=float)
    f = fit_curve(n, c.mean_at(n))
    assert abs(f.rate - 0.8) < 0.01
    assert abs(f.t0 - 10.0) < 0.05


def test_fit_is_unbiased_under_multiplicative_noise():
    """Regression for both estimator bugs at once.

    Capping t0 at min(y), or fitting absolute instead of log residuals, each
    pushes this well past the tolerance.
    """
    c = Career(t0=10.0, a=40.0, rate=0.8, cv=0.25, cv_floor=0.08)
    n = np.arange(40, dtype=float)
    truth = c.mean_at(n)
    rates = []
    for s in range(120):
        y = truth * np.random.default_rng(s).lognormal(0, 0.15, size=len(truth))
        f = fit_curve(n, y)
        if np.isfinite(f.rate):
            rates.append(f.rate)
    assert abs(np.median(rates) / 0.8 - 1) < 0.05


def test_t0_is_not_capped_at_fastest_observation():
    """The asymptote must be reachable above the fastest observed time."""
    c = Career(t0=10.0, a=40.0, rate=0.8, cv=0.25, cv_floor=0.08)
    n = np.arange(40, dtype=float)
    y = c.mean_at(n)
    y[-1] *= 0.6  # one lucky solve well under the true floor
    f = fit_curve(n, y)
    assert f.t0 > y.min() * 1.05


def test_best_of_n_discount_grows_with_inconsistency():
    tight = best_of_n_correction(0.05, k=5)
    loose = best_of_n_correction(0.35, k=5)
    assert loose < tight < 1.0


def test_cv_inversion_roundtrips():
    """single/average ratio must map back to the CV that produced it."""
    from twistlab.analytics.curves import order_stat_table

    cvs, _, to_avg = order_stat_table(5)
    for target in (0.08, 0.15, 0.25, 0.40):
        ratio = float(np.interp(target, cvs, to_avg))
        assert abs(float(cv_from_single_average_ratio(ratio)) - target) < 0.03


def test_order_statistic_biases_the_naive_fit_downward():
    """Best-of-5 masks improvement; the sign of this is the whole finding."""
    people = population(80, seed=1)
    errs = []
    for i, c in enumerate(people):
        n, singles, _, _ = simulate_career(
            c, SimConfig(seed=i, order_statistic=True,
                         endogenous_attendance=False, cutoff=None))
        if len(n) < 8:
            continue
        f = fit_curve(n, singles)
        if np.isfinite(f.rate):
            errs.append((f.rate - c.rate) / c.rate)
    assert np.median(errs) < -0.04, "expected a downward bias from best-of-5"


@pytest.mark.slow
def test_correction_removes_most_of_the_bias():
    people = population(150, seed=2)
    naive, corrected = [], []
    for i, c in enumerate(people):
        cfg = SimConfig(seed=2000 + i, order_statistic=True,
                        endogenous_attendance=True, cutoff=None)
        n, singles, averages, _ = simulate_career(c, cfg)
        if len(n) < 8:
            continue
        f0 = fit_curve(n, singles)
        f1 = fit_with_correction(n, singles, averages)
        if np.isfinite(f0.rate):
            naive.append((f0.rate - c.rate) / c.rate)
        if np.isfinite(f1.rate):
            corrected.append((f1.rate - c.rate) / c.rate)
    assert abs(np.median(corrected)) < abs(np.median(naive))
    assert abs(np.median(corrected)) < 0.06
