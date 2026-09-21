"""Generating skeletons with a known leftover, and benchmarking insertions.

    python -m fmc.bench

Test skeletons are constructed exactly rather than found by search. Pick a
random skeleton ``W`` and a 3-cycle ``X`` from the database, then define the
scramble as ``S = X · W^-1``. Now ``S·W = X`` by construction, so ``W`` is a
skeleton leaving precisely ``X`` and nothing else.

This matters because the alternative -- scramble at random and hope a partial
solve leaves a 3-cycle -- gives no control over the leftover and no ground
truth to check against. Here the leftover is known before the finder runs.

The benchmark reports the quantity that matters for FMC: how many moves the
best slot saves over the worst, since that difference is exactly what a solver
gains from searching slots rather than appending an algorithm at the end.
"""

from __future__ import annotations

import random
import statistics

from .algs import load
from .moves import cancel, invert, parse, to_str
from .skeleton import PUZZLE, Skeleton

FACES = "URFDLB"
TURNS = {1: "", 2: "2", 3: "'"}


def random_moves(rng: random.Random, n: int) -> list[tuple[str, int]]:
    seq: list[tuple[str, int]] = []
    while len(seq) < n:
        f = rng.choice(FACES)
        if seq and seq[-1][0] == f:
            continue
        seq.append((f, rng.choice([1, 2, 3])))
    return seq


def random_skeleton(rng: random.Random, skeleton_len: int = 14,
                    table: dict | None = None) -> tuple[Skeleton, int]:
    """A skeleton of the requested length leaving a known 3-cycle."""
    table = table if table is not None else load()
    keys = list(table.keys())
    w = cancel(random_moves(rng, skeleton_len))
    cyc = rng.choice(keys)
    alg = table[cyc]
    # scramble = X * W^-1, written as (algorithm for X) then invert(W)
    scramble = cancel(list(alg) + invert(w))
    return Skeleton(to_str(scramble), to_str(w), ""), len(alg)


def run(trials: int = 200, skeleton_len: int = 14, seed: int = 0) -> dict:
    from .insert import find, verify

    table = load()
    rng = random.Random(seed)
    best_lens, worst_lens, gaps, saved, slots, alg_lens = [], [], [], [], [], []
    failures = 0

    for _ in range(trials):
        skel, alen = random_skeleton(rng, skeleton_len, table)
        found = find(skel, table)
        if not found:
            failures += 1
            continue
        if not verify(skel, found[0]):
            raise AssertionError("insertion did not solve the cube")
        best_lens.append(found[0].final_length)
        worst_lens.append(found[-1].final_length)
        gaps.append(found[-1].final_length - found[0].final_length)
        saved.append(found[0].cancelled)
        slots.append(len(found))
        alg_lens.append(alen)

    return {
        "trials": trials, "failures": failures,
        "best": statistics.mean(best_lens), "worst": statistics.mean(worst_lens),
        "gap": statistics.mean(gaps), "max_gap": max(gaps),
        "cancelled": statistics.mean(saved),
        "slots": statistics.mean(slots),
        "alg": statistics.mean(alg_lens),
        "skeleton_len": skeleton_len,
    }


def main() -> None:
    print("Insertion benchmark on generated skeletons")
    print("(skeleton length fixed; leftover is a known 3-cycle)")
    print()
    print(f"{'skel':>5s} {'slots':>6s} {'alg':>5s} {'best':>6s} {'worst':>6s} "
          f"{'gap':>5s} {'max':>4s} {'cancel':>7s}")
    print("-" * 52)
    for n in (10, 14, 18, 22):
        r = run(trials=120, skeleton_len=n)
        print(f"{n:>5d} {r['slots']:>6.1f} {r['alg']:>5.1f} {r['best']:>6.1f} "
              f"{r['worst']:>6.1f} {r['gap']:>5.1f} {r['max_gap']:>4d} "
              f"{r['cancelled']:>7.1f}")

    print()
    print("'gap' is the cost of not searching: moves between the best slot and")
    print("the worst one that still admits an insertion. It is the entire")
    print("value of an insertion finder, and it grows with skeleton length")
    print("because a longer skeleton offers more places to cancel against.")
    print()
    print("'slots' is how many of the skeleton's insertion points admit any")
    print("algorithm at all. Every slot needs a different conjugate, so this")
    print("is bounded by database coverage, not by the skeleton.")


if __name__ == "__main__":
    main()
