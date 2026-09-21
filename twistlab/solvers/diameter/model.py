"""Predicting the whole distance distribution, not just the diameter.

Hirata (arXiv:2404.07337) estimates a puzzle's diameter with a modified
coupon-collector argument: treat each BFS level as a batch of near-uniform
draws, and call the diameter the step at which cumulative draws pass
E[T_N] = N ln N + gamma N.

    C(t) = r * S(t-1)                 redundant states generated at step t
    S(t) = N * (1 - exp(-C(t)/N))     distinct ones among them
    T(t) = C(0) + ... + C(t)          cumulative

He validates the predicted *diameter* against 2x2x2 and 3x3x3. Nobody has
checked the predicted *mean distance*, which is the quantity the demigod bound
actually consumes -- and which we now know exactly for five puzzles from
complete BFS.

That matters because the demigod bound on the 4x4x4 is 2*mu, and mu is not
directly measurable there. If Hirata's model reproduces our exact means, it
can supply mu for puzzles beyond BFS reach and the projection becomes a
computation instead of an extrapolation.

The model implies a distribution, so the mean follows from it:

    new(t) = N * (exp(-T(t-1)/N) - exp(-T(t)/N))
    mu     = sum_t t * new(t) / (N - 1)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

GAMMA = 0.5772156649015329


@dataclass
class ModelResult:
    label: str
    n_states: float
    branching: float
    diameter: int
    mean_distance: float
    new_per_level: list[float]

    @property
    def demigod_bound(self) -> int:
        return math.floor(2 * self.mean_distance)

    @property
    def tightness(self) -> float:
        return self.diameter / self.mean_distance


def predict(label: str, n_states: float, branching: float,
            exact_levels: list[int] | None = None,
            max_steps: int = 400) -> ModelResult:
    """Run the coupon-collector recursion.

    ``exact_levels`` are true BFS counts for the first few depths; they are
    used verbatim before the recursion takes over, exactly as Hirata does.
    """
    N = float(n_states)
    r = float(branching)
    ETN = N * math.log(N) + GAMMA * N

    S: list[float] = []
    C: list[float] = []
    for lvl in (exact_levels or [1]):
        S.append(float(lvl))
        C.append(float(lvl))
    T = [sum(C[: i + 1]) for i in range(len(C))]

    diameter = None
    while len(S) < max_steps:
        c = r * S[-1]
        t_prev = T[-1]
        t_now = t_prev + c
        C.append(c)
        T.append(t_now)
        S.append(-N * math.expm1(-min(c / N, 700.0)))
        if t_now > ETN:
            diameter = len(S) - 1
            break
    if diameter is None:
        raise RuntimeError(f"{label}: no diameter within {max_steps} steps")

    # implied distribution and its mean
    # N*(exp(-T[t-1]/N) - exp(-T[t]/N)), written to survive tiny exponents:
    # for T/N << 1 both terms round to 1.0 and the difference vanishes, so
    # factor out the leading exponential and use expm1 on the increment.
    new = []
    for t in range(len(T)):
        prev_t = T[t - 1] if t else 0.0
        step = (T[t] - prev_t) / N
        new.append(math.exp(-prev_t / N) * (-N * math.expm1(-min(step, 700.0))))
    total = sum(t * new[t] for t in range(len(new)))
    mu = total / (N - 1.0)
    return ModelResult(label, N, r, diameter, mu, new)


def branching_from_levels(levels: list[int]) -> float:
    """Hirata's r: the growth ratio of the last two exactly-known levels."""
    return levels[-1] / levels[-2]
