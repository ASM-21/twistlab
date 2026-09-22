"""Fitting learning curves to a competitor's result history.

Two forms, both standard in the skill-acquisition literature:

    power        t(n) = t0 + a * (n + 1)^-rate
    exponential  t(n) = t0 + a * exp(-rate * n)

The parameter of interest is ``rate``; ``t0`` is the competitor's asymptotic
floor and is itself worth reporting, since "how fast are they improving" and
"where will they end up" are different questions that a single-number summary
conflates.

Two choices here were made by measurement rather than by reflex, because both
of the obvious ones are biased. See ``validate.py``.

**Log residuals, not absolute.** Solve times carry multiplicative noise: the
spread scales with the level. Absolute least squares therefore lets the slow
early competitions dominate the fit. Residuals are ``log(model) - log(y)``,
which is the right likelihood for lognormal noise. Note this is not
log-linearizing the model -- with a non-zero floor ``t0`` it is not log-linear,
and the fit stays nonlinear.

**The asymptote is not capped at the fastest observed time.** Bounding
``t0 <= min(y)`` looks obviously safe, since nobody is slower than their own
floor. It is not: with multiplicative noise, observed times dip below the true
floor, the bound binds, and ``t0`` is pinned low. Measured, that single bound
cost 8% on ``t0`` and 9% on ``rate``. Relaxing it removes essentially all of
the estimator's own bias.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares


@dataclass
class Fit:
    t0: float
    a: float
    rate: float
    form: str
    rmse: float
    n_points: int
    converged: bool

    def predict(self, n) -> np.ndarray:
        n = np.asarray(n, dtype=float)
        if self.form == "power":
            return self.t0 + self.a * np.power(n + 1.0, -self.rate)
        return self.t0 + self.a * np.exp(-self.rate * n)


def _model(p, n, form):
    t0, a, rate = p
    if form == "power":
        return t0 + a * np.power(n + 1.0, -rate)
    return t0 + a * np.exp(-rate * n)


def fit_curve(n, y, form: str = "power", robust: bool = False) -> Fit:
    """Fit a learning curve to (competition index, time) pairs."""
    n = np.asarray(n, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(n) & np.isfinite(y)
    n, y = n[ok], y[ok]
    if len(n) < 4:
        return Fit(np.nan, np.nan, np.nan, form, np.nan, len(n), False)

    if np.any(y <= 0):
        return Fit(np.nan, np.nan, np.nan, form, np.nan, len(n), False)

    # upper bound on t0 is y.max(), NOT y.min() -- see the module docstring
    bounds = ([0.0, 1e-6, 1e-3], [float(y.max()), 1e4, 10.0])
    p0 = [max(y.min() * 0.8, 0.5), max(y.max() - y.min(), 1e-3), 0.5]
    p0 = [min(max(v, lo), hi) for v, lo, hi in zip(p0, *bounds)]

    logy = np.log(y)

    def resid(p):
        return np.log(np.maximum(_model(p, n, form), 1e-9)) - logy

    try:
        res = least_squares(
            resid, p0, bounds=bounds,
            loss="soft_l1" if robust else "linear", f_scale=0.2,
            max_nfev=5000)
    except Exception:
        return Fit(np.nan, np.nan, np.nan, form, np.nan, len(n), False)

    resid = _model(res.x, n, form) - y
    return Fit(float(res.x[0]), float(res.x[1]), float(res.x[2]), form,
               float(np.sqrt(np.mean(resid**2))), len(n), bool(res.success))


def _order_stat_table(k: int = 5, draws: int = 40000, seed: int = 0):
    """Tabulate, against CV: E[best of k]/mean, and E[best of k]/E[trimmed].

    Both are computed on unit-mean lognormals, so they are pure functions of
    the coefficient of variation.
    """
    rng = np.random.default_rng(seed)
    cvs = np.linspace(0.02, 0.60, 60)
    to_mean, to_avg = [], []
    for cv in cvs:
        sigma = np.sqrt(np.log(1.0 + cv * cv))
        x = rng.lognormal(mean=-0.5 * sigma**2, sigma=sigma, size=(draws, k))
        best = x.min(axis=1)
        trimmed = np.sort(x, axis=1)[:, 1:-1].mean(axis=1)
        to_mean.append(best.mean())
        to_avg.append((best / trimmed).mean())
    return cvs, np.array(to_mean), np.array(to_avg)


_TABLE_CACHE: dict = {}


def order_stat_table(k: int = 5):
    if k not in _TABLE_CACHE:
        _TABLE_CACHE[k] = _order_stat_table(k)
    return _TABLE_CACHE[k]


def cv_from_single_average_ratio(ratio, k: int = 5) -> np.ndarray:
    """Infer a competitor's consistency at one competition from their result.

    The export records both a single (best of k) and an average (trimmed mean
    of k) from the *same* five attempts, so their ratio measures spread
    directly at that moment. No assumption about how consistency evolves is
    needed -- which matters, because assuming it evolves linearly is what made
    the first version of this correction worse than no correction at all.
    """
    cvs, _, to_avg = order_stat_table(k)
    ratio = np.asarray(ratio, dtype=float)
    # to_avg decreases as cv rises, so flip for interpolation
    return np.interp(ratio, to_avg[::-1], cvs[::-1])


def best_of_n_correction(cv: float, k: int = 5, draws: int = 20000,
                         seed: int = 0) -> float:
    """E[min of k lognormal draws] / mean, for a given coefficient of variation.

    A recorded ``single`` is the best of up to five attempts, so it sits below
    the competitor's mean by a factor that depends on their consistency. Since
    consistency improves as competitors get faster, that factor drifts over a
    career and masquerades as extra improvement. This returns the multiplier so
    it can be divided out.
    """
    rng = np.random.default_rng(seed)
    sigma = np.sqrt(np.log(1.0 + cv * cv))
    x = rng.lognormal(mean=-0.5 * sigma**2, sigma=sigma, size=(draws, k))
    return float(x.min(axis=1).mean())


def fit_with_correction(n, singles, averages, k: int = 5,
                        form: str = "power") -> Fit:
    """Fit after undoing the drifting best-of-k bias, using observed spread.

    A recorded single is the minimum of k attempts, so it sits below the
    competitor's mean by a factor set by their consistency. Consistency
    improves over a career, so that factor drifts, and the drift is confounded
    with genuine improvement. Estimating consistency per competition from the
    single/average ratio and dividing the factor out removes the confound.
    """
    n = np.asarray(n, dtype=float)
    singles = np.asarray(singles, dtype=float)
    averages = np.asarray(averages, dtype=float)
    ok = np.isfinite(n) & np.isfinite(singles) & np.isfinite(averages)
    ok &= averages > 0
    n, singles, averages = n[ok], singles[ok], averages[ok]
    if len(n) < 4:
        return Fit(np.nan, np.nan, np.nan, form, np.nan, len(n), False)

    cvs, to_mean, _ = order_stat_table(k)
    est_cv = cv_from_single_average_ratio(singles / averages, k)
    factors = np.interp(est_cv, cvs, to_mean)
    return fit_curve(n, singles / factors, form=form)


class InsufficientUnits(ValueError):
    """Raised instead of returning a degenerate population estimate."""


def require_independent_units(series_by_unit: dict, min_units: int = 30,
                              min_points: int = 8) -> dict:
    """Refuse to fit a population learning curve on too few competitors.

    Checks independent units, not field presence. A single-subject source
    (one cuber's 235,000 practice solves exists publicly, for instance) passes
    every schema check and then yields a zero-width interval, because the
    variation that matters here is between people, not within one person.
    """
    usable = {u: s for u, s in series_by_unit.items() if len(s) >= min_points}
    if len(usable) < min_units:
        raise InsufficientUnits(
            f"{len(usable)} competitors with >= {min_points} competitions; "
            f"need {min_units}. Refusing rather than returning a degenerate fit.")
    return usable
