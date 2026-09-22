"""SUBSTITUTION NOTICE: real WCA results were unreachable during development,
so this module GENERATES synthetic careers. Nothing it produces is observed
data, and every result derived from it carries provenance="simulated".

A generative model of a competitor's career, with known parameters.

Why simulate when real data exists
----------------------------------
The WCA export is the obvious input, but it cannot answer the question the
analysis depends on: *does the estimator recover the truth?* No competitor's
real learning rate is observable, so a power-law fit to real results has
nothing to be checked against. Simulating a career from known parameters and
then fitting it does have a check, and it turns out to matter -- see
``validate.py``, where two structural features of WCA data bias a naive fit
badly.

What the WCA export actually records
------------------------------------
Three things that a "times over time" reading quietly ignores:

* **Results are order statistics.** A ``single`` is the best of up to five
  attempts, and an ``average`` trims the best and worst of five. Neither is a
  draw from the underlying skill distribution, and the gap between the best of
  five and the mean grows with a competitor's variance -- which itself shrinks
  as they improve.
* **Attendance is endogenous.** A competitor appears in the data only when
  they choose to compete, and improving competitors compete more. Observation
  times are correlated with the thing being estimated.
* **Cutoffs and DNFs censor.** Failing a cutoff removes the slow tail of a
  competitor's distribution from the record entirely.

The model here has all three, each switchable, so their contributions to
estimator bias can be separated rather than argued about.
"""

from __future__ import annotations

PROVENANCE = "simulated"

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Career:
    """Ground truth for one simulated competitor."""

    t0: float           # asymptotic best time (seconds), the skill floor
    a: float            # scale of improvement above the floor
    rate: float         # learning exponent (power law) or decay (exponential)
    cv: float           # coefficient of variation of single solves, at start
    cv_floor: float     # CV shrinks toward this as the competitor improves
    form: str = "power"

    def mean_at(self, n: np.ndarray) -> np.ndarray:
        """True mean single-solve time after ``n`` competitions."""
        n = np.asarray(n, dtype=float)
        if self.form == "power":
            return self.t0 + self.a * np.power(n + 1.0, -self.rate)
        return self.t0 + self.a * np.exp(-self.rate * n)

    def cv_at(self, n: np.ndarray) -> np.ndarray:
        """Consistency improves alongside speed, which is the usual finding."""
        mu = self.mean_at(n)
        span = self.mean_at(0.0) - self.t0
        frac = np.clip((mu - self.t0) / max(span, 1e-9), 0.0, 1.0)
        return self.cv_floor + (self.cv - self.cv_floor) * frac


@dataclass
class SimConfig:
    n_competitions: int = 40
    attempts: int = 5
    order_statistic: bool = True      # record best-of-5, not a single draw
    endogenous_attendance: bool = True
    cutoff: float | None = None       # seconds; attempts above this are DNF
    seed: int = 0


def _solve_times(rng, mu: float, cv: float, k: int) -> np.ndarray:
    """Attempt times: lognormal, which is the standard shape for solve times.

    Right-skewed with a hard floor, so mishaps stretch the upper tail without
    ever producing an impossibly fast solve.
    """
    sigma = np.sqrt(np.log(1.0 + cv * cv))
    return rng.lognormal(mean=np.log(mu) - 0.5 * sigma**2, sigma=sigma, size=k)


def simulate_career(career: Career, cfg: SimConfig):
    """Return (comp_index, recorded_single, recorded_average, true_mean)."""
    rng = np.random.default_rng(cfg.seed)
    idx, singles, averages, truth = [], [], [], []

    n = 0.0
    for _ in range(cfg.n_competitions):
        mu = float(career.mean_at(n))
        cv = float(career.cv_at(n))
        times = _solve_times(rng, mu, cv, cfg.attempts)

        if cfg.cutoff is not None:
            times = np.where(times > cfg.cutoff, np.inf, times)
        valid = times[np.isfinite(times)]
        if len(valid) == 0:
            n += 1.0
            continue

        single = float(valid.min()) if cfg.order_statistic else float(times[0])
        if len(valid) == cfg.attempts and cfg.attempts >= 5:
            trimmed = np.sort(valid)[1:-1]
            average = float(trimmed.mean())
        else:
            average = float("nan")

        idx.append(n)
        singles.append(single)
        averages.append(average)
        truth.append(mu)

        if cfg.endogenous_attendance:
            # improving competitors compete more; plateaued ones drift away
            improving = (mu - career.t0) / max(career.mean_at(0.0) - career.t0, 1e-9)
            n += 1.0 if rng.random() < 0.35 + 0.5 * improving else 2.0
        else:
            n += 1.0

    return (np.array(idx), np.array(singles), np.array(averages),
            np.array(truth))


def population(n_people: int, seed: int = 0) -> list[Career]:
    """A spread of competitors, loosely shaped like the 3x3 field."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_people):
        out.append(Career(
            t0=float(rng.uniform(6.0, 20.0)),
            a=float(rng.uniform(15.0, 60.0)),
            rate=float(rng.uniform(0.3, 1.2)),
            cv=float(rng.uniform(0.18, 0.35)),
            cv_floor=float(rng.uniform(0.06, 0.12)),
        ))
    return out
