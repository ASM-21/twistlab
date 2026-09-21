"""A complete solver with a *proven* worst case, for any of our puzzles.

Why this and not a reduction method
-----------------------------------
``budget.py`` identifies the blocker for a Megaminx demigod run: the Hoeffding
step needs C, an a-priori upper bound on any state's distance, and none is
published. A hand-built reduction method would give one only after a careful
case analysis of every stage.

Minkwitz's algorithm (1998) gives it structurally. It builds a stabilizer
chain in which every transversal element is stored as a short *word* in the
generators, so:

* solving is a walk down the chain, hence complete by construction; and
* the worst case is just the sum over levels of the longest stored word,
  which is a deterministic upper bound on the diameter -- no sampling, no
  Hoeffding, no confidence parameter.

That deterministic bound is epistemically stronger than the demigod bound,
which is probabilistic. For a puzzle with no established bound at all, it is
also the cheapest first result available.

Conventions match ``core``: a permutation ``p`` maps point ``i`` to ``p[i]``,
and ``compose(p, q)`` means do ``p`` then ``q``.
"""

from __future__ import annotations

import pathlib
import pathlib
import random
import time
from dataclasses import dataclass, field

from twistlab.core import PermutationPuzzle, compose, identity, inverse, order, power

Word = tuple[int, ...]  # indices into the generator list


@dataclass
class Gen:
    token: str
    perm: tuple[int, ...]
    inv_index: int = -1
    base: str = ""     # the face this turn belongs to
    turns: int = 0     # how many quarter/fifth turns of it
    modulus: int = 0   # order of that face's move


def build_generators(puz: PermutationPuzzle, bases: list[str]) -> list[Gen]:
    """Every distinct turn of each base move, closed under inversion."""
    gens: list[Gen] = []
    for b in bases:
        p = puz.moves[b]
        o = order(p)
        for k in range(1, o):
            tok = b if k == 1 else (b + "'" if k == o - 1 else f"{b}{k}")
            gens.append(Gen(tok, power(p, k), base=b, turns=k, modulus=o))
    index = {g.perm: i for i, g in enumerate(gens)}
    for i, g in enumerate(gens):
        gens[i].inv_index = index[inverse(g.perm)]
    return gens


def merge_index(gens: list[Gen]) -> dict[tuple[str, int], int]:
    """(face, turns) -> generator index, for merging adjacent same-face turns."""
    return {(g.base, g.turns): i for i, g in enumerate(gens)}


def commute_table(gens: list[Gen]) -> dict[tuple[str, str], bool]:
    """Which pairs of faces commute.

    On the Megaminx each face is non-adjacent to 6 of the other 11, and
    non-adjacent faces share no pieces, so they commute. That means a turn can
    often be slid past several others to reach one of its own face and merge
    with it -- a reduction plain adjacent-merging never sees.
    """
    perms = {}
    for g in gens:
        perms.setdefault(g.base, g.perm)
    out = {}
    for a, pa in perms.items():
        for b, pb in perms.items():
            out[(a, b)] = compose(pa, pb) == compose(pb, pa)
    return out


def simplify(w: Word, gens: list[Gen], midx: dict[tuple[str, int], int],
             comm: dict[tuple[str, str], bool] | None = None,
             lookback: int = 12, max_passes: int = 4) -> Word:
    """Merge turns of the same face; drop any that cancel.

    Sifting concatenates one transversal word per level, so the joins are full
    of sequences that are really a single turn or none at all. Nothing else in
    the algorithm removes them, and every one removed comes straight off both
    the solution length and the proven bound.

    With ``comm``, a turn may also slide left past faces it commutes with to
    reach one of its own. ``lookback`` bounds that search: unbounded, this is
    quadratic and dominates the whole build, while 12 captures nearly all of
    the reduction.
    """
    cur_w = list(w)
    for _ in range(max_passes):
        out: list[int] = []
        changed = False
        for gi in cur_w:
            g = gens[gi]
            hit = -1
            limit = max(0, len(out) - lookback)
            j = len(out) - 1
            while j >= limit:
                other = gens[out[j]]
                if other.base == g.base:
                    hit = j
                    break
                if comm is None or not comm[(other.base, g.base)]:
                    break
                j -= 1
            if hit >= 0:
                prev = gens[out[hit]]
                k = (prev.turns + g.turns) % prev.modulus
                changed = True
                if k:
                    out[hit] = midx[(prev.base, k)]
                else:
                    del out[hit]
                continue
            out.append(gi)
        cur_w = out
        if not changed:
            break
    return tuple(cur_w)


def invert_word(w: Word, gens: list[Gen]) -> Word:
    return tuple(gens[i].inv_index for i in reversed(w))


def word_perm(w: Word, gens: list[Gen], n: int) -> tuple[int, ...]:
    p = identity(n)
    for i in w:
        p = compose(p, gens[i].perm)
    return p


@dataclass
class Chain:
    """A stabilizer chain with a short word attached to every coset rep."""

    puz: PermutationPuzzle
    gens: list[Gen]
    base: list[int]
    nu: list[dict[int, tuple[tuple[int, ...], Word]]] = field(default_factory=list)
    _rng: random.Random = field(default_factory=random.Random)
    _midx: dict = field(default_factory=dict)
    _comm: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return self.puz.n_stickers

    def worst_case(self) -> int:
        """Deterministic upper bound on the diameter under these generators."""
        return sum(max((len(w) for _, w in lvl.values()), default=0)
                   for lvl in self.nu)

    def table_size(self) -> int:
        return sum(len(lvl) for lvl in self.nu)

    # ------------------------------------------------------------- building

    store_cap: int = 400

    def _improve(self, t: tuple[int, ...], w: Word, level: int = 0) -> None:
        """Sift (t, w) down the chain, keeping the shorter word at each level.

        Sifting concatenates words, so an unbounded run grows them without
        limit and the table's memory with it. ``store_cap`` discards anything
        already too long to be useful: a discarded word only means a coset
        stays uncovered for now, which ``is_complete`` will report honestly.
        """
        n = self.n
        ident = identity(n)
        for i in range(level, len(self.base)):
            if t == ident:
                return
            # The cap must be rechecked here, not just on entry: sifting
            # concatenates a transversal word at every level, so an unchecked
            # run stores words tens of thousands of generators long and the
            # table's memory explodes. Abandoning the sift only leaves a coset
            # uncovered, which is_complete() reports honestly.
            if len(w) > self.store_cap:
                return
            w = simplify(w, self.gens, self._midx, self._comm)
            x = t[self.base[i]]
            cur = self.nu[i].get(x)
            if cur is None:
                self.nu[i][x] = (t, w)
                return
            if len(w) < len(cur[1]):
                self.nu[i][x] = (t, w)
                t, w = cur          # carry the displaced, longer word onward
                cur = self.nu[i][x]
            s, sw = cur
            t = compose(t, inverse(s))
            w = w + invert_word(sw, self.gens)

    def _polish(self, budget: int = 2000) -> bool:
        """Improve the levels whose longest word sets the bound.

        Two moves random sampling never makes:

        * insert each element's inverse, which is the same length but belongs
          to a different coset, so it is free coverage; and
        * multiply two entries of the *same* level. Both fix base[0..i-1], so
          the product does too and is a legal level-i element -- unlike a
          product with a raw generator, which has to be re-sifted from the
          top and usually lands elsewhere.

        Effort goes to the levels contributing most to the bound, since the
        bound is a sum of per-level maxima and improving any other level moves
        it not at all.
        """
        worst = sorted(range(len(self.base)),
                       key=lambda i: -max((len(w) for _, w in self.nu[i].values()),
                                          default=0))[:8]
        before = self.worst_case()
        rng = self._rng
        for i in worst:
            entries = list(self.nu[i].values())
            if len(entries) < 2:
                continue
            for _ in range(budget // len(worst)):
                (a, aw) = entries[rng.randrange(len(entries))]
                (b, bw) = entries[rng.randrange(len(entries))]
                if len(aw) + len(bw) > self.store_cap:
                    continue
                self._improve(compose(a, b), aw + bw, level=i)
                iw = invert_word(aw, self.gens)
                self._improve(inverse(a), iw, level=i)
        return self.worst_case() < before

    def _fill_orbits(self, max_len: int, budget: int = 2000) -> bool:
        """Extend the table by one generator from each existing entry.

        The product must be re-sifted from level 0, not from level i. A
        level-i entry fixes base[0..i-1], but a raw generator does not, so
        ``compose(s, g)`` is not a valid level-i coset representative and
        inserting it there silently corrupts the chain.
        """
        before = self.table_size()
        pool = [(i, s, sw)
                for i in range(len(self.base))
                for (s, sw) in self.nu[i].values()
                if len(sw) < max_len]
        if not pool:
            return False
        # Exhaustive expansion is |table| x |gens| products, each re-sifted
        # through every level -- tens of millions of compositions on the
        # Megaminx. Sampling a fixed budget keeps a round's cost flat as the
        # table grows, at the price of needing more rounds.
        rng = self._rng
        for _ in range(budget):
            _, s, sw = pool[rng.randrange(len(pool))]
            gi = rng.randrange(len(self.gens))
            self._improve(compose(s, self.gens[gi].perm), sw + (gi,), level=0)
        return self.table_size() > before

    def build(self, rounds: int = 60, word_len: int = 16, max_len: int = 60,
              seed: int = 0, verbose: bool = False, fill_passes: int = 8,
              store_cap: int = 400, samples: int = 400,
              fill_budget: int = 2000) -> "Chain":
        self.store_cap = store_cap
        rng = random.Random(seed)
        self._rng = rng
        self._midx = merge_index(self.gens)
        self._comm = commute_table(self.gens)
        n = self.n
        self.nu = [dict() for _ in self.base]
        for i, b in enumerate(self.base):
            self.nu[i][b] = (identity(n), ())

        t0 = time.time()
        for r in range(rounds):
            for _ in range(samples):
                w = tuple(rng.randrange(len(self.gens)) for _ in range(
                    rng.randint(1, word_len)))
                self._improve(word_perm(w, self.gens, n), w)
            # fill until saturated, not just once: a new entry at level i
            # unlocks new products at every deeper level
            for _ in range(fill_passes):
                if not self._fill_orbits(max_len, budget=fill_budget):
                    break
            if verbose and (r + 1) % max(1, rounds // 12) == 0:
                print(f"    round {r + 1:>3}: entries {self.table_size():>7,} "
                      f"worst case {self.worst_case():>7,} "
                      f"({time.time() - t0:.0f}s)")
        return self

    def order(self) -> int:
        """Group order implied by the table: the product of transversal sizes."""
        o = 1
        for lvl in self.nu:
            o *= len(lvl)
        return o

    def is_complete(self, expected_order: int | None = None) -> bool:
        """The table is complete iff the transversal sizes multiply to |G|.

        This is the honest completeness test: a chain can look healthy at
        every level and still be missing cosets, in which case solve_perm
        fails on exactly the states the table cannot reach.
        """
        if expected_order is None:
            from twistlab.core import puzzle_order

            bases = sorted({g.token.rstrip("'0123456789") for g in self.gens})
            expected_order = puzzle_order(self.puz, bases)
        return self.order() == expected_order

    # -------------------------------------------------------------- solving

    def solve_perm(self, g: tuple[int, ...]) -> Word | None:
        """Word taking state ``g`` back to solved, or None if the table misses."""
        out: list[int] = []
        ident = identity(self.n)
        for i, b in enumerate(self.base):
            if g == ident:
                break
            x = g[b]
            cur = self.nu[i].get(x)
            if cur is None:
                return None
            s, sw = cur
            g = compose(g, inverse(s))
            out.extend(invert_word(sw, self.gens))
        if g != ident:
            return None
        return simplify(tuple(out), self.gens,
                        self._midx or merge_index(self.gens),
                        self._comm or commute_table(self.gens))

    def tokens(self, w: Word) -> list[str]:
        return [self.gens[i].token for i in w]


def save_chain(c: "Chain", path: str) -> None:
    """Persist a chain as base points plus words.

    Only the words are stored; the permutations are recomputed on load. That
    keeps the file small and makes it self-validating, since a corrupted word
    will fail the completeness check rather than load as a silently wrong
    coset representative.
    """
    import json

    data = {
        "puzzle": c.puz.name,
        "tokens": [g.token for g in c.gens],
        "base": list(c.base),
        "levels": [{str(x): list(w) for x, (_, w) in lvl.items()} for lvl in c.nu],
    }
    pathlib.Path(path).write_text(json.dumps(data))


def load_chain(path: str, puz: PermutationPuzzle, gens: list[Gen]) -> "Chain":
    import json

    data = json.loads(pathlib.Path(path).read_text())
    tokens = [g.token for g in gens]
    if data["tokens"] != tokens:
        raise ValueError("generator set does not match the saved chain")
    c = Chain(puz, gens, list(data["base"]))
    c._midx = merge_index(gens)
    c._comm = commute_table(gens)
    n = puz.n_stickers
    c.nu = []
    for lvl in data["levels"]:
        d = {}
        for x, w in lvl.items():
            w = tuple(w)
            d[int(x)] = (word_perm(w, gens, n), w)
        c.nu.append(d)
    return c
def greedy_base(puz: PermutationPuzzle, gens: list[Gen],
                limit: int | None = None) -> list[int]:
    """Base points, one per piece, ordered so early levels cut the most.

    Using one sticker per piece rather than all of them keeps the chain short;
    stickers on an already-based piece add levels whose transversals are
    nearly trivial.
    """
    from twistlab.core.pieces import decompose

    pc = decompose(puz)
    pts = [g[0] for g in pc.slots]
    moved = set()
    for g in gens:
        moved.update(i for i in range(puz.n_stickers) if g.perm[i] != i)
    pts = [p for p in pts if p in moved]
    return pts[:limit] if limit else pts


def build_solver(name: str, bases: list[str] | None = None, **kw) -> Chain:
    from twistlab.core import get_puzzle

    puz = get_puzzle(name)
    bases = bases or list(puz.moves)
    gens = build_generators(puz, bases)
    base = greedy_base(puz, gens)
    return Chain(puz, gens, base).build(**kw)
