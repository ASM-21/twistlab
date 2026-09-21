"""Build a complete solver and report its proven worst case.

    python -m solvers.minkwitz.run --puzzle megaminx --rounds 40
    python -m solvers.minkwitz.run --puzzle pyraminx --rounds 25

The worst case is a *deterministic* upper bound on the diameter under the
given generators: the sum over levels of the longest word in that level's
transversal. Any state is solved by concatenating one word per level, so no
state can be further away than that sum. There is no sampling and no
confidence parameter, which makes it epistemically stronger than the demigod
bound even when it is numerically much weaker.

It also supplies the constant C that ``solvers/diameter/budget.py`` flags as
the blocker for a Megaminx demigod run: Hoeffding needs an a-priori distance
bound before it can certify a better one, and none was published.
"""

from __future__ import annotations

import argparse
import pathlib
import random
import time

from twistlab.core import get_puzzle, puzzle_order

from .chain import (Chain, build_generators, greedy_base, load_chain,
                    save_chain, word_perm)

PRESETS = {
    "pyraminx": (["U", "L", "R", "B"], 25),
    "skewb": (["U", "R", "L", "B"], 25),
    "2x2": (["U", "R", "F"], 25),
    "3x3": (["U", "R", "F", "D", "L", "B"], 40),
    "megaminx": (None, 40),
}


def build(name, bases=None, rounds=40, samples=300, word_len=16,
          store_cap=120, fill_budget=4000, seed=1, verbose=True,
          checkpoint=None) -> Chain:
    """Build a chain, optionally resuming from and saving to `checkpoint`.

    The bound only ever improves (a round can replace a stored word with a
    shorter one, never a longer one), so resuming and running more rounds is
    always progress rather than a restart.
    """
    puz = get_puzzle(name)
    bases = bases or PRESETS.get(name, (None, 0))[0] or list(puz.face_names)
    gens = build_generators(puz, bases)
    if checkpoint and pathlib.Path(checkpoint).exists():
        c = load_chain(checkpoint, puz, gens)
        if verbose:
            print(f"  resumed: entries {c.table_size():,}  "
                  f"worst case {c.worst_case():,}")
        c.store_cap = store_cap
    else:
        c = Chain(puz, gens, greedy_base(puz, gens))
        c.build(rounds=1, word_len=word_len, fill_passes=0,
                store_cap=store_cap, samples=samples, seed=seed)
    rng = random.Random(seed)
    c._rng = rng
    n = puz.n_stickers
    t0 = time.time()
    for r in range(1, rounds + 1):
        for _ in range(samples):
            w = tuple(rng.randrange(len(gens))
                      for _ in range(rng.randint(1, word_len)))
            c._improve(word_perm(w, gens, n), w)
        c._fill_orbits(store_cap, budget=fill_budget)
        c._polish(budget=fill_budget)
        if verbose and r % max(1, rounds // 8) == 0:
            print(f"  round {r:>3}: entries {c.table_size():>6,}  "
                  f"worst case {c.worst_case():>6,}  "
                  f"({time.time() - t0:.0f}s)", flush=True)
        if checkpoint and r % 10 == 0:
            save_chain(c, checkpoint)
    if checkpoint:
        save_chain(c, checkpoint)
    return c


def report(c: Chain, bases, trials=200, walk=60, seed=7) -> None:
    puz = c.puz
    expected = puzzle_order(puz, bases)
    complete = c.order() == expected
    print()
    print(f"puzzle              {puz.name}")
    print(f"generators          {len(c.gens)}")
    print(f"base points         {len(c.base)}")
    print(f"table entries       {c.table_size():,}")
    print(f"table order         {c.order():.6e}")
    print(f"|G|                 {expected:.6e}")
    print(f"complete            {complete}")
    if not complete:
        print("  -> the chain is missing cosets; the bound below is NOT valid")
        return

    rng = random.Random(seed)
    lens = []
    for _ in range(trials):
        st, seq = puz.random_walk(walk, rng, bases)
        w = c.solve_perm(puz.parse(seq))
        assert w is not None, "complete table failed to solve"
        assert puz.is_solved(puz.apply(st, puz.parse(c.tokens(w)))), "bad solution"
        lens.append(len(w))
    mean = sum(lens) / len(lens)
    print()
    print(f"solved              {len(lens)}/{trials}, every solution verified")
    print(f"mean length         {mean:.1f}")
    print(f"max observed        {max(lens)}")
    print()
    print(f"PROVEN DIAMETER BOUND   {c.worst_case():,}")
    print(f"  (deterministic: sum over levels of the longest transversal word)")
    print(f"demigod bound from this solver  {int(2 * mean)}")
    print(f"  (probabilistic, and only valid where the graph is a Cayley graph)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--puzzle", default="megaminx")
    ap.add_argument("--rounds", type=int, default=None)
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--checkpoint", default=None,
                    help="checkpoint file; the build resumes from it and "
                         "extends it. The bound only ever improves, so runs "
                         "can be chained indefinitely.")
    args = ap.parse_args()

    bases, default_rounds = PRESETS.get(args.puzzle, (None, 40))
    puz = get_puzzle(args.puzzle)
    bases = bases or list(puz.face_names)
    rounds = args.rounds or default_rounds

    print(f"Building Minkwitz chain for {args.puzzle} ({rounds} rounds)")
    c = build(args.puzzle, bases, rounds=rounds, seed=args.seed,
              checkpoint=args.checkpoint)
    report(c, bases, trials=args.trials)


if __name__ == "__main__":
    main()
