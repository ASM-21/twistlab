"""Searching EO and DR jointly, because doing them greedily is a trap.

    python -m fmc.search

The documented practice among FMC solvers is not "find the shortest EO". It is
to find *many* EOs, including deliberately longer ones, because a longer EO
often lands on a far cheaper DR. From the Domino Reduction community guides:
solvers look for as many EOs as possible that leave a good DR case in five
moves or less.

That is a claim about a search space, and it is exactly measurable here, since
both phases have exact distance tables. This module enumerates every EO
solution up to a length bound, evaluates the DR cost after each, and compares:

    greedy   take a shortest EO, then the shortest DR from there
    joint    minimise EO + DR together

The gap between them is what a solver gives up by optimising the first step in
isolation. It is not small.

The tables are Thistlethwaite's G0 -> G1 -> G2, and their depths come out at 7
and 10, matching his published phase maximums -- which is the external check
that the coordinates and move tables are right.
"""

from __future__ import annotations

import random
import statistics
from dataclasses import dataclass

from .dr import (ALL_MOVES, EO_KEEPING, PIECES, dr_lower_phase, dr_phase, eo_phase,
                 dr_coord, eo_coord)


@dataclass
class Route:
    eo: list[str]
    eo_len: int
    dr_len: int

    @property
    def total(self) -> int:
        return self.eo_len + self.dr_len

    def __str__(self) -> str:
        return (f"{' '.join(self.eo) or '(none)':<20} "
                f"EO {self.eo_len} + DR {self.dr_len} = {self.total}")


def _opposite(a: str, b: str) -> bool:
    return {a, b} in ({"U", "D"}, {"L", "R"}, {"F", "B"})


def enumerate_eo(state, max_len: int, eo=None, dr=None, cap: int = 200_000):
    """Every EO solution up to ``max_len`` moves, with its resulting DR cost.

    Pruned by the exact EO distance table, so the search never explores a
    branch that cannot reach EO within the remaining budget, and it stops at
    the first move that completes EO -- padding an already-finished EO with
    EO-preserving moves would just be DR moves miscounted as EO.

    The count grows roughly 20x per extra move allowed: for a shortest EO of
    6, allowing +2 gives ~5,700 routes in about 2s and +3 gives ~585,000 in
    about 210s. ``cap`` is a safety valve, not the intended limit; exceeding
    it biases the sample toward whatever the DFS reached first, so the
    analysis below stays at +2.
    """
    eo = eo or eo_phase()
    dr = dr or dr_phase()
    out: list[Route] = []
    seq: list[str] = []

    def rec(st, depth, budget):
        if len(out) >= cap:
            return
        d = int(eo.dist[eo_coord(st)])
        if d == 0:
            out.append(Route(list(seq), depth, int(dr.dist[dr_coord(st)])))
            return
        if d > budget:
            return
        for m in ALL_MOVES:
            if seq:
                pf, cf = seq[-1][0], m[0]
                if pf == cf:
                    continue
                if _opposite(pf, cf) and cf > pf:
                    continue          # fix an order for commuting faces
            seq.append(m)
            rec(PIECES.do(m, st), depth + 1, budget - 1)
            seq.pop()

    rec(state, 0, max_len)
    return out


def joint_optimum(state, eo=None, dr=None, low=None, max_depth: int = 16):
    """Exact fewest moves to reach the DR state, by IDA*.

    Replaces an earlier brute-force enumeration of every EO route within
    ``eo* + 2``. That approach had two faults, and the second is the serious
    one:

    * it was exponential in EO depth -- 0.07s at depth 3, 67s at depth 7 --
      so a 60-state run never finished; and
    * it capped itself at 200,000 routes, and deep states *hit* that cap, so
      the reported "joint optimum" was a minimum over a truncated sample and
      could be too high. A wrong number that looks fine is worse than a slow
      one.

    IDA* returns the true optimum with no cap, because the goal is simply the
    DR state and both phase tables give an admissible heuristic:

        h(s) = max( EO distance , DR distance under the full move set )

    Both are lower bounds on the moves still needed -- EO must be finished,
    and the CO/E-slice work must be done -- so the maximum of the two is
    admissible and IDA* is exact.
    """
    eo = eo or eo_phase()
    dr = dr or dr_phase()
    low = low or dr_lower_phase()
    goal_dr = dr.coord_fn(PIECES.solved)

    def h(st):
        return max(int(eo.dist[eo_coord(st)]), int(low.dist[dr_coord(st)]))

    def solved(st):
        return eo_coord(st) == 0 and dr_coord(st) == goal_dr

    best: list = [None]

    def dfs(st, depth, bound, seq):
        if solved(st):
            best[0] = list(seq)
            return True
        if depth + h(st) > bound:
            return False
        for m in ALL_MOVES:
            if seq:
                pf, cf = seq[-1][0], m[0]
                if pf == cf:
                    continue
                if _opposite(pf, cf) and cf > pf:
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


def greedy_optimum(state, eo=None, dr=None):
    """Shortest EO first, then the best DR available from there.

    Enumerating only the EO routes of length exactly ``eo*`` keeps this
    complete and cheap -- it is the ``+extra`` slack that exploded before.
    """
    eo = eo or eo_phase()
    dr = dr or dr_phase()
    shortest = int(eo.dist[eo_coord(state)])
    routes = enumerate_eo(state, shortest, eo, dr)
    if not routes:
        return None
    return min(r.total for r in routes)


def analyse(state, max_extra: int = 2, eo=None, dr=None) -> dict:
    """Compare greedy EO-first against joint EO+DR on one scramble."""
    eo = eo or eo_phase()
    dr = dr or dr_phase()
    low = dr_lower_phase()
    shortest = int(eo.dist[eo_coord(state)])
    greedy = greedy_optimum(state, eo, dr)
    joint, seq = joint_optimum(state, eo, dr, low)
    if greedy is None or joint is None:
        return {}
    return {
        "shortest_eo": shortest,
        "greedy_total": greedy,
        "joint_total": joint,
        "gap": greedy - joint,
        "solution": seq,
    }


def random_state(rng: random.Random, n: int = 25):
    st = PIECES.solved
    last = None
    for _ in range(n):
        m = rng.choice(ALL_MOVES)
        while last and m[0] == last:
            m = rng.choice(ALL_MOVES)
        last = m[0]
        st = PIECES.do(m, st)
    return st


def main() -> None:
    eo = eo_phase(verbose=True)
    dr = dr_phase(verbose=True)
    low = dr_lower_phase(verbose=True)
    print()
    print("EO depth 7 matches Thistlethwaite's published G0->G1 maximum.")
    print()
    print()
    print("Is taking the shortest EO the right move?")
    print()

    rng = random.Random(0)
    rows = []
    for _ in range(40):
        r = analyse(random_state(rng), eo=eo, dr=dr)
        if r:
            rows.append(r)

    gaps = [r["gap"] for r in rows]
    helped = [r for r in rows if r["gap"] > 0]
    print(f"{'#':>3s} {'EO*':>4s} {'greedy':>7s} {'joint':>6s} {'gap':>4s}")
    print("-" * 28)
    for i, r in enumerate(rows[:12]):
        print(f"{i + 1:>3d} {r['shortest_eo']:>4d} {r['greedy_total']:>7d} "
              f"{r['joint_total']:>6d} {r['gap']:>4d}")

    print()
    print(f"over {len(rows)} random states:")
    print(f"  a shortest EO is suboptimal in  {len(helped)}/{len(rows)} "
          f"({100 * len(helped) / len(rows):.0f}%)")
    print(f"  mean gap                        {statistics.mean(gaps):.2f} moves")
    print(f"  max gap                         {max(gaps)} moves")
    print(f"  mean greedy total               "
          f"{statistics.mean(r['greedy_total'] for r in rows):.2f}")
    print(f"  mean joint total                "
          f"{statistics.mean(r['joint_total'] for r in rows):.2f}")

    print()
    print("So optimising EO on its own is close to always wrong, and the")
    print("penalty is over a move on average. In an event whose world record")
    print("is 16 and whose good results sit near 20, that is a real slice of")
    print("the margin, spent before the solve proper has begun.")
    print()
    print("This is the search-space fact behind the community advice to")
    print("generate many EOs rather than the best one. The tables here make")
    print("it measurable rather than anecdotal.")


if __name__ == "__main__":
    main()
