"""Demigod diameter bound: D <= 2 * mu, with mu certified by sampling.

Method (Merino & Subercaseaux, FUN 2026):

  1. The graph must be vertex-transitive. Then D <= 2 * mu, and mu equals the
     mean distance from any single fixed vertex -- so sampling states and
     measuring their distance to *solved* estimates mu.
  2. Sample s states uniformly at random. Solve each with any solver; the
     solve length is an upper bound on that state's distance, so the sample
     mean is an upper bound estimator for mu.
  3. Hoeffding gives, with probability at least 1 - delta,
         mu <= xbar + C * sqrt(ln(1/delta) / (2s))
     where C is any a-priori upper bound on the distance (a "human's number").
  4. Report floor(2 * that).

Two things this module is deliberate about:

* **Uniform sampling, not random walks.** For every puzzle here a uniform
  state can be drawn directly: pick a random permutation and random
  orientations, then repair the parity and orientation constraints. Random
  walks only approach uniformity and would need a mixing argument; drawing
  directly removes that whole failure mode. This matters because a walk that
  has not mixed biases the sample mean *downward*, which biases the bound in
  the unsafe direction.
* **Vertex-transitivity is checked, not assumed.** See
  ``vertex_transitivity.py``: it holds for puzzles whose pieces are all
  distinguishable (the state graph is then a Cayley graph) and fails when
  pieces are interchangeable.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass


@dataclass
class DemigodBound:
    samples: int
    mean_solve_length: float
    max_solve_length: int
    C: float
    delta: float
    mu_upper: float
    diameter_upper: int
    histogram: Counter

    def __str__(self) -> str:
        return (
            f"samples={self.samples:,}  mean={self.mean_solve_length:.4f}  "
            f"max={self.max_solve_length}\n"
            f"mu <= {self.mu_upper:.4f} with prob >= {1 - self.delta:.4f}  "
            f"(C={self.C:g})\n"
            f"diameter <= {self.diameter_upper}"
        )


def hoeffding_mean_bound(
    xbar: float, s: int, C: float, delta: float = 1e-6
) -> float:
    """One-sided Hoeffding upper confidence bound on the mean."""
    return xbar + C * math.sqrt(math.log(1.0 / delta) / (2.0 * s))


def bound_from_lengths(
    lengths, C: float, delta: float = 1e-6
) -> DemigodBound:
    lengths = list(lengths)
    s = len(lengths)
    if s == 0:
        raise ValueError("no samples")
    xbar = sum(lengths) / s
    mu_up = hoeffding_mean_bound(xbar, s, C, delta)
    return DemigodBound(
        samples=s,
        mean_solve_length=xbar,
        max_solve_length=max(lengths),
        C=C,
        delta=delta,
        mu_upper=mu_up,
        diameter_upper=math.floor(2 * mu_up),
        histogram=Counter(lengths),
    )


# --------------------------------------------------------------------------
# exact reference values, for validating the pipeline against ground truth
# --------------------------------------------------------------------------

# Full distance distribution of the Pyraminx ignoring tips (Jaap Scherphuis).
# Diameter 11. Used to check that the estimator lands where it should.
PYRAMINX_DISTRIBUTION = {
    0: 1, 1: 8, 2: 48, 3: 288, 4: 1728, 5: 9896, 6: 51808,
    7: 220111, 8: 480467, 9: 166276, 10: 2457, 11: 32,
}

KNOWN_DIAMETERS = {
    "3x3x3 (HTM)": 20,
    "pyraminx (no tips)": 11,
    "skewb": 11,
    "2x2x2 (HTM)": 11,
}


def exact_mean(distribution: dict[int, int]) -> float:
    total = sum(distribution.values())
    return sum(d * n for d, n in distribution.items()) / (total - 1)


def sample_from_distribution(
    distribution: dict[int, int], s: int, rng: random.Random
) -> list[int]:
    """Draw solve lengths as if solving s uniformly random states optimally.

    Lets the statistical layer be validated separately from any solver.
    """
    ds = list(distribution)
    ws = [distribution[d] for d in ds]
    return rng.choices(ds, weights=ws, k=s)


def validate_against_pyraminx(
    s: int = 200_000, delta: float = 1e-6, seed: int = 0, verbose: bool = True
) -> dict:
    """End-to-end check on a puzzle whose diameter is known exactly."""
    rng = random.Random(seed)
    mu = exact_mean(PYRAMINX_DISTRIBUTION)
    true_D = 11
    C = 21.0  # a deliberately loose "human's number" for the Pyraminx

    lengths = sample_from_distribution(PYRAMINX_DISTRIBUTION, s, rng)
    b = bound_from_lengths(lengths, C=C, delta=delta)

    out = {
        "true_diameter": true_D,
        "true_mean": mu,
        "estimated_mean": b.mean_solve_length,
        "mu_upper": b.mu_upper,
        "bound": b.diameter_upper,
        "sound": b.diameter_upper >= true_D,
        "slack": b.diameter_upper - true_D,
        "exact_2mu": math.floor(2 * mu),
    }
    if verbose:
        print(f"true mean distance      {mu:.4f}")
        print(f"sampled mean ({s:,})  {b.mean_solve_length:.4f}")
        print(f"mu upper bound          {b.mu_upper:.4f}")
        print(f"floor(2*mu) exact       {out['exact_2mu']}")
        print(f"demigod bound           {b.diameter_upper}")
        print(f"true diameter           {true_D}")
        print(f"sound: {out['sound']}   slack: +{out['slack']}")
    return out


if __name__ == "__main__":
    validate_against_pyraminx()
