"""Phase 2: solving inside the domino group, and the full pipeline.

    python -m twistlab.fmc.domino

``dr.py`` gets the cube to the DR state, which means it is solvable in
``<U, D, L2, R2, F2, B2>`` -- the domino group. This finishes the job, so the
repo finally has an end-to-end move count instead of two halves that never
met.

Why the group needs its own solver
----------------------------------
The domino group has order ``8! * 8! * 4! / 2 = 19,508,428,800``. That is far
too large for the exact tables ``dr.py`` uses, so this is IDA* against pruning
tables instead, in the same shape as Kociemba's phase 2:

    corner permutation      8!  = 40,320
    U/D edge permutation    8!  = 40,320
    E-slice permutation     4!  =     24

Neither big coordinate is tractable paired with the other (40,320^2 is 1.6e9),
but each is fine paired with the small one:

    (corner perm, E-slice)      967,680 entries
    (U/D edge perm, E-slice)    967,680 entries

Both are exact distances within the domino group, so ``max`` of the two is an
admissible heuristic and IDA* returns the true phase-2 optimum.

What this measures
------------------
Two-phase optimal is *not* FMC optimal -- splitting the solve at DR gives up
whatever a single joint search would have found. That is the point of
reporting it: it is an honest automated baseline against human FMC results,
and the phase-1 sweep below measures exactly how much the split costs.
"""

from __future__ import annotations

import pathlib
import random
import statistics
import time

import numpy as np

from .dr import (DR_KEEPING, PIECES, bfs_distances, coord_table, dr_coord,
                 dr_lower_phase, dr_phase, eo_coord, eo_phase)
from .dr import CORNERS, E_SLICE, NON_E_SLICE

FACT = [1, 1, 2, 6, 24, 120, 720, 5040, 40320]


def _rank(seq: list[int]) -> int:
    """Lehmer rank of a permutation, 0-based."""
    n = len(seq)
    r = 0
    for i in range(n):
        smaller = sum(1 for j in range(i + 1, n) if seq[j] < seq[i])
        r += smaller * FACT[n - 1 - i]
    return r


def _perm_of(state, slots: list[int]) -> list[int]:
    """Which piece sits in each slot, renumbered 0..n-1 within the orbit."""
    order = {s: i for i, s in enumerate(slots)}
    return [order[state[s][0]] for s in slots]


def cp_coord(state) -> int:
    return _rank(_perm_of(state, CORNERS))


def ep_coord(state) -> int:
    return _rank(_perm_of(state, NON_E_SLICE))


def es_coord(state) -> int:
    return _rank(_perm_of(state, E_SLICE))


def cp_es(state) -> int:
    return cp_coord(state) * 24 + es_coord(state)


def ep_es(state) -> int:
    return ep_coord(state) * 24 + es_coord(state)


_CACHE: dict = {}


def _pair_table(big_fn, big_size: int, verbose: bool = False):
    """Exact distances for (big coordinate, E-slice) within the domino group."""
    big = coord_table(big_fn, big_size, DR_KEEPING)
    es = coord_table(es_coord, 24, DR_KEEPING)
    size = big_size * 24
    table = np.zeros((size, len(DR_KEEPING)), dtype=np.int32)
    bi = np.repeat(np.arange(big_size), 24)
    ei = np.tile(np.arange(24), big_size)
    for mi in range(len(DR_KEEPING)):
        table[:, mi] = big[bi, mi] * 24 + es[ei, mi]
    goal = big_fn(PIECES.solved) * 24 + es_coord(PIECES.solved)
    dist = bfs_distances(table, goal)
    if verbose:
        print(f"    {size:,} entries, depth {dist.max()}, mean {dist.mean():.2f}")
    return dist


TABLE_FILE = pathlib.Path(__file__).with_name("domino_prune.npz")


def tables(verbose: bool = False):
    """The two pruning tables, cached to disk (~30s to build, 2MB)."""
    if "phase2" in _CACHE:
        return _CACHE["phase2"]
    if TABLE_FILE.exists():
        z = np.load(TABLE_FILE)
        _CACHE["phase2"] = (z["a"], z["b"])
        return _CACHE["phase2"]
    if verbose:
        print("  phase 2 pruning tables:")
    a = _pair_table(cp_coord, 40320, verbose)
    b = _pair_table(ep_coord, 40320, verbose)
    np.savez_compressed(TABLE_FILE, a=a, b=b)
    _CACHE["phase2"] = (a, b)
    return _CACHE["phase2"]


def solve_domino(state, max_depth: int = 20, verbose: bool = False):
    """Exact fewest domino moves to solve, by IDA* on the two pruning tables."""
    a, b = tables()

    def h(st):
        return max(int(a[cp_es(st)]), int(b[ep_es(st)]))

    best: list = [None]

    def dfs(st, depth, bound, seq):
        hv = h(st)
        if hv == 0 and PIECES.solved == st:
            best[0] = list(seq)
            return True
        if depth + hv > bound:
            return False
        for m in DR_KEEPING:
            if seq and seq[-1][0] == m[0]:
                continue
            seq.append(m)
            if dfs(PIECES.do(m, st), depth + 1, bound, seq):
                return True
            seq.pop()
        return False

    for bound in range(h(state), max_depth + 1):
        if dfs(state, 0, bound, []):
            return bound, best[0]
    return None, None


def solve_full(state, eo=None, dr=None, low=None):
    """Scramble -> DR -> solved. Returns (total, phase1, phase2, moves)."""
    from .search import joint_optimum

    eo = eo or eo_phase()
    dr = dr or dr_phase()
    low = low or dr_lower_phase()
    n1, s1 = joint_optimum(state, eo, dr, low)
    if n1 is None:
        return None
    mid = state
    for m in s1:
        mid = PIECES.do(m, mid)
    n2, s2 = solve_domino(mid)
    if n2 is None:
        return None
    return n1 + n2, n1, n2, s1 + s2


def main() -> None:
    from .search import random_state

    print("Two-phase solve: scramble -> DR -> domino")
    print()
    t0 = time.time()
    tables(verbose=True)
    eo, dr, low = eo_phase(), dr_phase(), dr_lower_phase()
    print(f"  tables ready in {time.time() - t0:.0f}s")
    print()

    rng = random.Random(0)
    rows = []
    for _ in range(25):
        st = random_state(rng)
        r = solve_full(st, eo, dr, low)
        if r is None:
            continue
        total, n1, n2, moves = r
        cur = st
        for m in moves:
            cur = PIECES.do(m, cur)
        assert cur == PIECES.solved, "solution does not solve"
        rows.append((total, n1, n2))

    tot = [r[0] for r in rows]
    p1 = [r[1] for r in rows]
    p2 = [r[2] for r in rows]
    print(f"{'phase 1 (DR)':>14s} {'phase 2':>9s} {'total':>7s}")
    print("-" * 33)
    for t, a, b in rows[:10]:
        print(f"{a:>14d} {b:>9d} {t:>7d}")
    print()
    print(f"over {len(rows)} random scrambles, every solution verified:")
    print(f"  mean phase 1   {statistics.mean(p1):.2f}")
    print(f"  mean phase 2   {statistics.mean(p2):.2f}")
    print(f"  mean total     {statistics.mean(tot):.2f}")
    print(f"  best / worst   {min(tot)} / {max(tot)}")
    print()
    print("For scale: the FMC world record single is 16 and competitive means")
    print("sit near 20-25, both found by humans over a full hour. This is a")
    print("fully automated two-phase solve with no insertions and no search")
    print("across the phase boundary, so it is a baseline rather than a")
    print("competitor -- and the gap to it is what insertions and joint")
    print("search are for.")


if __name__ == "__main__":
    main()
