"""A database of 3-cycle algorithms, keyed by exact permutation.

Insertions must realise a specific permutation -- ``Q·X^-1·Q^-1`` for the slot
in question -- so the lookup key is the permutation itself, not a human case
name. Every slot in a skeleton asks for a different conjugate of the same
cycle, which is exactly why the table has to cover all of them rather than one
representative per case.

Generation is by commutator enumeration, which is how these algorithms are
built by hand and by existing tools:

    [A, B] = A B A' B'      with a short interchange A and insertion B
    S [A, B] S'             conjugated by a setup

Enumerating all short sequences directly and filtering for 3-cycles is not an
option: a pure corner 3-cycle needs roughly 8 moves, and a full breadth-first
sweep to that depth is ~10^10 states. Commutators land in the right subgroup by
construction, which is the whole reason the technique exists.

These are shortest-found, not proven optimal. ``algdb/``'s meet-in-the-middle
engine could prove optimality per case, but at ~1000 corner cases and a
per-case forward search it is hours rather than minutes, and near-optimal
insertions are enough to rank slots correctly.
"""

from __future__ import annotations

import pickle
import time
from pathlib import Path

from twistlab.core import compose, inverse

from .moves import cancel, length, to_str
from .skeleton import PUZZLE, classify

CACHE = Path(__file__).with_name("cycles.pkl")
FACES = "URFDLB"
TURNS = {1: "", 2: "2", 3: "'"}


def _tokens(seq):
    return " ".join(f + TURNS[k] for f, k in seq)


def _sequences(max_len: int):
    """All HTM sequences up to ``max_len`` with no immediate face repeat."""
    out = [[]]
    frontier = [[]]
    for _ in range(max_len):
        nxt = []
        for seq in frontier:
            last = seq[-1][0] if seq else None
            for f in FACES:
                if f == last:
                    continue
                for k in (1, 2, 3):
                    nxt.append(seq + [(f, k)])
        out.extend(nxt)
        frontier = nxt
    return [s for s in out if s]


def _perm(seq, cache):
    key = tuple(seq)
    p = cache.get(key)
    if p is None:
        p = PUZZLE.parse(_tokens(seq))
        cache[key] = p
    return p


def build(a_len: int = 2, b_len: int = 3, setup_len: int = 3,
          verbose: bool = True) -> dict:
    """Generate the table: permutation -> shortest known algorithm.

    ``setup_len`` defaults to 3, not 2. At 2 the build is faster but corner
    coverage comes out 992/1008, and the 16 missing cases are slots a skeleton
    can genuinely land on. The default has to be the value that reproduces the
    shipped result, or a fresh clone silently gets a worse database than the
    one the tests assert against.
    """
    t0 = time.time()
    cache: dict = {}
    A = _sequences(a_len)
    B = _sequences(b_len)
    if verbose:
        print(f"  commutators: {len(A)} x {len(B)} = {len(A) * len(B):,}")

    pa = {tuple(a): _perm(a, cache) for a in A}
    pb = {tuple(b): _perm(b, cache) for b in B}
    ia = {k: inverse(v) for k, v in pa.items()}
    ib = {k: inverse(v) for k, v in pb.items()}

    table: dict[tuple[int, ...], list] = {}

    def offer(perm, seq):
        seq = cancel(seq)
        cur = table.get(perm)
        if cur is None or len(seq) < len(cur):
            table[perm] = seq

    for a in A:
        ka = tuple(a)
        pa_, ia_ = pa[ka], ia[ka]
        for b in B:
            kb = tuple(b)
            p = compose(compose(compose(pa_, pb[kb]), ia_), ib[kb])
            lo = classify(PUZZLE.apply(PUZZLE.solved, p))
            if lo.solved:
                continue
            if (lo.n_corners == 3 and lo.n_edges == 0) or \
               (lo.n_edges == 3 and lo.n_corners == 0):
                seq = list(a) + list(b) + [(f, (-k) % 4) for f, k in reversed(a)] \
                    + [(f, (-k) % 4) for f, k in reversed(b)]
                offer(p, seq)

    if verbose:
        print(f"  base commutators giving 3-cycles: {len(table):,} "
              f"({time.time() - t0:.0f}s)")

    # conjugate by setups, which multiplies coverage without new search
    setups = _sequences(setup_len)
    base = list(table.items())
    for s in setups:
        ps = _perm(s, cache)
        ips = inverse(ps)
        pre = list(s)
        post = [(f, (-k) % 4) for f, k in reversed(s)]
        for perm, seq in base:
            offer(compose(compose(ps, perm), ips), pre + list(seq) + post)

    if verbose:
        lens = [len(v) for v in table.values()]
        print(f"  after {len(setups):,} setups: {len(table):,} cases, "
              f"mean length {sum(lens) / len(lens):.1f}, "
              f"max {max(lens)} ({time.time() - t0:.0f}s)")
    return table


def coverage(table: dict) -> dict:
    """How much of the 3-cycle space is covered.

    Corner 3-cycles: C(8,3)*2 arrangements * 3^2 twist patterns = 1008.
    Edge 3-cycles:   C(12,3)*2 arrangements * 2^2 flip patterns = 1760.
    """
    corner = edge = 0
    for perm in table:
        lo = classify(PUZZLE.apply(PUZZLE.solved, perm))
        if lo.n_corners == 3:
            corner += 1
        else:
            edge += 1
    return {
        "corner": corner, "corner_total": 1008,
        "edge": edge, "edge_total": 1760,
    }


def load(rebuild: bool = False, **kw) -> dict:
    if CACHE.exists() and not rebuild:
        with open(CACHE, "rb") as fh:
            return pickle.load(fh)
    table = build(**kw)
    with open(CACHE, "wb") as fh:
        pickle.dump(table, fh)
    return table


def main() -> None:
    print("Building 3-cycle algorithm database")
    table = load(rebuild=True)
    c = coverage(table)
    print()
    print(f"corner 3-cycles  {c['corner']:>5,} / {c['corner_total']:,}  "
          f"({100 * c['corner'] / c['corner_total']:.1f}%)")
    print(f"edge 3-cycles    {c['edge']:>5,} / {c['edge_total']:,}  "
          f"({100 * c['edge'] / c['edge_total']:.1f}%)")
    print(f"cached to {CACHE.name}")


if __name__ == "__main__":
    main()
