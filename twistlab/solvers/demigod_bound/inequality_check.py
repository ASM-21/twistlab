"""Does the demigod inequality survive on a non-vertex-transitive puzzle graph?

The method rests on two facts that both need vertex-transitivity:

  (T2) D <= 2 * mu, where mu is the mean distance over all ordered pairs.
  (L4) mu equals the mean distance from any single fixed vertex.

(L4) is what makes the experiment cheap: sample uniform states, solve each,
average. Without vertex-transitivity, the quantity you measure is mu_solved
(the mean distance *from the solved state*), which need not equal mu, and (T2)
need not hold either.

This script measures, on a small puzzle with interchangeable pieces:
  * D              -- diameter (max eccentricity, exact if enough sources)
  * mu_solved      -- mean distance from solved, i.e. what the method samples
  * spread of mu_v -- how much the per-vertex mean moves around

and reports whether 2 * mu_solved would still have been a valid bound.
"""

from __future__ import annotations

import random
import time
from collections import Counter

from twistlab.core import get_puzzle

from .vertex_transitivity import MaskedPuzzle, apply_perm, bfs_profile


def mean_from_profile(prof: Counter) -> float:
    total = sum(prof.values())
    return sum(d * n for d, n in prof.items()) / (total - 1)


def run(samples: int = 40, seed: int = 0, verbose: bool = True) -> dict:
    p = get_puzzle("pyraminx")
    # merge the L and R face colours: several pieces become interchangeable,
    # mirroring the 4x4x4's four identical centres per face
    mp = MaskedPuzzle(p, (0, 1, 1, 3), ("U", "L", "R", "B"))
    turns = mp.all_turns()

    rng = random.Random(seed)
    t0 = time.time()

    base = bfs_profile(mp.solved, turns)
    n = sum(base.values())
    mu_solved = mean_from_profile(base)
    ecc_solved = max(base)

    means = [mu_solved]
    eccs = [ecc_solved]
    for i in range(samples):
        s = mp.solved
        for _ in range(80):
            s = apply_perm(s, rng.choice(turns))
        prof = bfs_profile(s, turns)
        assert sum(prof.values()) == n, "state graph is not connected as expected"
        means.append(mean_from_profile(prof))
        eccs.append(max(prof))
        if verbose and (i + 1) % 10 == 0:
            print(f"  {i + 1}/{samples} sources, {time.time() - t0:.0f}s")

    D = max(eccs)
    mu_lo, mu_hi = min(means), max(means)
    # mu (all ordered pairs) lies between the smallest and largest per-vertex
    # mean; the sampled values bracket it
    out = {
        "n_states": n,
        "sources": len(means),
        "diameter_lower_bound": D,
        "mu_solved": mu_solved,
        "mu_min": mu_lo,
        "mu_max": mu_hi,
        "mu_spread": mu_hi - mu_lo,
        "ecc_min": min(eccs),
        "ecc_max": D,
        "demigod_bound_from_solved": 2 * mu_solved,
        "bound_holds": D <= 2 * mu_solved,
    }
    if verbose:
        print(f"\nstates                {out['n_states']:,}")
        print(f"sources measured      {out['sources']}")
        print(f"eccentricity range    {out['ecc_min']} to {out['ecc_max']}")
        print(f"mean dist from solved {mu_solved:.4f}")
        print(f"per-vertex mean range {mu_lo:.4f} to {mu_hi:.4f} "
              f"(spread {out['mu_spread']:.4f})")
        print(f"2 * mu_solved         {out['demigod_bound_from_solved']:.3f}")
        print(f"diameter (>= )        {D}")
        print(f"bound would hold:     {out['bound_holds']}")
    return out


if __name__ == "__main__":
    run()
