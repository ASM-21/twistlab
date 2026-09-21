"""Run the whole demigod pipeline where the answer is already known.

    python -m solvers.diameter.pipeline

On the Pyraminx and the 2x2x2 we can enumerate everything, so we can run the
real pipeline -- uniform sampling, per-state solving, Hoeffding, doubling --
against exact ground truth, with the "solver" being a lookup in the complete
distance table. That makes it optimal by construction, which isolates the
statistical layer: any error left is sampling error and nothing else.

The point is to separate the three ways the method can lose accuracy:

    solver slack     solver mean minus true mu       (zero here, by design)
    sampling slack   Hoeffding term, ~C*sqrt(ln(1/delta)/2s)
    structural slack 2*mu minus D, the factor-of-2 step

study.py measures the third and project.py projects it. This measures the
second, and shows it is the smallest of the three by a wide margin -- which is
why the brief's focus on sampling and mixing was aimed at the wrong term.
"""

from __future__ import annotations

import math
import random

import numpy as np

from twistlab.core import get_puzzle

from .exact import bfs_full, distance_table, lookup
from .sampler import sampler_for, spec_state_count

CASES = [
    ("Pyraminx", "pyraminx", ["U", "L", "R", "B"], "half", 11, 21.0),
    ("2x2x2 HTM", "2x2", ["U", "R", "F"], "half", 11, 21.0),
]


def chi_square(observed: dict[int, int], expected_p: dict[int, float],
               n: int) -> float:
    stat = 0.0
    for d, p in expected_p.items():
        e = p * n
        if e < 5:
            continue
        stat += (observed.get(d, 0) - e) ** 2 / e
    return stat


def run(label, key, bases, metric, true_D, C, samples=200_000, delta=1e-9,
        seed=0):
    puz = get_puzzle(key)
    exact = bfs_full(puz, bases, metric, verbose=False)
    keys, dists = distance_table(puz, bases, metric)
    pc, spec, draw = sampler_for(key, bases)

    assert spec_state_count(pc, spec) == exact.total, "sampler spec is wrong"

    rng = random.Random(seed)
    states = [draw(rng) for _ in range(samples)]
    lens = lookup(keys, dists, states, puz.n_stickers)  # raises if unreachable

    xbar = float(lens.mean())
    hoeff = C * math.sqrt(math.log(1.0 / delta) / (2.0 * samples))
    mu_up = xbar + hoeff
    bound = math.floor(2 * mu_up)

    obs = {int(d): int(c) for d, c in zip(*np.unique(lens, return_counts=True))}
    exp_p = {d: c / exact.total for d, c in enumerate(exact.counts)}
    chi = chi_square(obs, exp_p, samples)
    dof = sum(1 for d, p in exp_p.items() if p * samples >= 5) - 1

    print(f"== {label} ==")
    print(f"  states                  {exact.total:,}")
    print(f"  true diameter D         {true_D}")
    print(f"  true mean mu            {exact.mean_distance:.4f}")
    print(f"  sampled mean ({samples:,})  {xbar:.4f}"
          f"   [solver slack {xbar - exact.mean_distance:+.4f}]")
    print(f"  Hoeffding term          {hoeff:.4f}   (C={C:g}, delta={delta:g})")
    print(f"  mu upper bound          {mu_up:.4f}")
    print(f"  demigod bound           {bound}")
    print(f"  exact floor(2*mu)       {exact.demigod_bound}")
    print(f"  sound (bound >= D)      {bound >= true_D}")
    print(f"  chi-square vs exact     {chi:.1f} on {dof} dof "
          f"({'consistent' if chi < 2.5 * dof else 'SUSPECT'})")
    print(f"  slack breakdown         structural {exact.demigod_bound - true_D:+d}"
          f"   sampling +{bound - exact.demigod_bound}"
          f"   solver +0 (exact lookup)")
    print()
    return {
        "label": label, "D": true_D, "mu": exact.mean_distance,
        "xbar": xbar, "hoeff": hoeff, "bound": bound,
        "structural": exact.demigod_bound - true_D,
        "sampling": bound - exact.demigod_bound, "chi": chi, "dof": dof,
    }


def degrade(keys, dists, draw, n_stickers, rng, samples, prob, slack):
    """Simulate a suboptimal solver: overshoot by `slack` on `prob` of states.

    The three slack terms are not independent in cost. This isolates the one
    the 4x4x4 attempt actually dies on, by holding sampling and the
    factor-of-2 step fixed and moving only solver quality.
    """
    states = [draw(rng) for _ in range(samples)]
    lens = lookup(keys, dists, states, n_stickers).astype(int)
    bump = np.array([slack if rng.random() < prob else 0 for _ in range(samples)])
    return lens + bump


def solver_sensitivity(samples: int = 50_000, seed: int = 1) -> None:
    """How much bound does each move of solver overshoot cost?"""
    puz = get_puzzle("pyraminx")
    bases = ["U", "L", "R", "B"]
    keys, dists = distance_table(puz, bases, "half")
    _, _, draw = sampler_for("pyraminx", bases)
    rng = random.Random(seed)

    print()
    print("Solver sensitivity: sampling held fixed, solver quality varied")
    print("(Pyraminx, true D = 11, true mu = 7.7955)")
    print()
    print(f"{'solver':>18s} {'mean':>8s} {'bound':>6s} {'vs D':>6s}")
    print("-" * 42)
    for prob, slack in [(0.0, 0), (0.1, 1), (0.3, 1), (0.5, 2), (1.0, 3)]:
        lens = degrade(keys, dists, draw, puz.n_stickers, rng,
                       samples, prob, slack)
        xbar = float(lens.mean())
        bound = math.floor(2 * xbar)
        desc = "optimal" if prob == 0 else f"+{slack} on {int(prob * 100)}%"
        print(f"{desc:>18s} {xbar:>8.3f} {bound:>6d} {bound - 11:>+6d}")
    print()
    print("Every move of average solver overshoot costs exactly two moves of")
    print("bound. That is the whole arithmetic of the 4x4x4 failure: the best")
    print("published solver averages 65 where mu is ~41, so it hands back ~48")
    print("moves before the factor-of-2 step is even applied.")


def main() -> None:
    print("Demigod pipeline against exact ground truth")
    print("(solver = lookup in the complete distance table, so optimal)")
    print()
    rows = [run(*c) for c in CASES]

    print("Summary of where the slack goes")
    print()
    print(f"{'puzzle':12s} {'D':>3s} {'bound':>6s} {'structural':>11s} "
          f"{'sampling':>9s}")
    print("-" * 46)
    for r in rows:
        print(f"{r['label']:12s} {r['D']:>3d} {r['bound']:>6d} "
              f"{r['structural']:>+11d} {r['sampling']:>+9d}")
    print()
    print("Sampling contributes a fraction of a move at 200k samples; the")
    print("factor-of-2 step contributes several. On the 4x4x4 the structural")
    print("term is ~+31 and the solver term ~+47 (see project.py), so the")
    print("statistical layer the brief worried about is the one part of this")
    print("that was never the problem.")
    solver_sensitivity()


if __name__ == "__main__":
    main()
