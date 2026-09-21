"""Generic sticker-permutation puzzle framework.

Everything in twistlab is built on top of this. A puzzle is:
  * a list of stickers, each with a home face and a 3D position
  * a dict of named moves, each a permutation of sticker indices

Permutation convention: ``p[i]`` is the index that the sticker currently at
index ``i`` moves *to*.  So applying ``p`` to a state array ``s`` gives
``t`` with ``t[p[i]] = s[i]``.

Composition ``compose(p, q)`` means "do p, then q".
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

Vec = tuple[float, float, float]
Perm = tuple[int, ...]
State = tuple[int, ...]

# --------------------------------------------------------------------------
# small vector helpers
# --------------------------------------------------------------------------


def dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec, b: Vec) -> Vec:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def scale(a: Vec, k: float) -> Vec:
    return (a[0] * k, a[1] * k, a[2] * k)


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def norm(a: Vec) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Vec) -> Vec:
    return scale(a, 1.0 / norm(a))


def pkey(v: Vec, nd: int = 6) -> tuple[float, float, float]:
    """Hashable rounded key for a position (kills -0.0 and float noise)."""
    return tuple(round(c, nd) + 0.0 for c in v)  # type: ignore[return-value]


def rotation(axis: Vec, degrees: float) -> Callable[[Vec], Vec]:
    """Right-hand-rule rotation about ``axis`` by ``degrees``.

    A *clockwise* face turn viewed from outside the puzzle is a rotation of
    -90 / -120 / -72 degrees about the outward face normal.
    """
    n = unit(axis)
    th = math.radians(degrees)
    c, s = math.cos(th), math.sin(th)

    def rot(v: Vec) -> Vec:
        return add(
            add(scale(v, c), scale(cross(n, v), s)),
            scale(n, dot(n, v) * (1.0 - c)),
        )

    return rot


# --------------------------------------------------------------------------
# permutations
# --------------------------------------------------------------------------


def identity(n: int) -> Perm:
    return tuple(range(n))


def compose(p: Perm, q: Perm) -> Perm:
    """Do ``p``, then ``q``."""
    return tuple(q[p[i]] for i in range(len(p)))


def inverse(p: Perm) -> Perm:
    r = [0] * len(p)
    for i, d in enumerate(p):
        r[d] = i
    return tuple(r)


def power(p: Perm, k: int) -> Perm:
    if k < 0:
        return power(inverse(p), -k)
    out = identity(len(p))
    base = p
    while k:
        if k & 1:
            out = compose(out, base)
        base = compose(base, base)
        k >>= 1
    return out


def order(p: Perm) -> int:
    """Order of the permutation (lcm of cycle lengths)."""
    seen = [False] * len(p)
    o = 1
    for i in range(len(p)):
        if seen[i]:
            continue
        ln = 0
        j = i
        while not seen[j]:
            seen[j] = True
            j = p[j]
            ln += 1
        o = o * ln // math.gcd(o, ln)
    return o


def support(p: Perm) -> int:
    """Number of non-fixed points."""
    return sum(1 for i, d in enumerate(p) if i != d)


def cycles(p: Perm) -> list[list[int]]:
    seen = [False] * len(p)
    out = []
    for i in range(len(p)):
        if seen[i] or p[i] == i:
            seen[i] = True
            continue
        cyc = []
        j = i
        while not seen[j]:
            seen[j] = True
            cyc.append(j)
            j = p[j]
        out.append(cyc)
    return out


# --------------------------------------------------------------------------
# stickers / puzzle
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Sticker:
    face: int
    pos: Vec
    tag: object = None
    anchor: object = None  # identifies the piece this sticker belongs to


TOKEN_RE = re.compile(r"^([0-9]*[A-Za-z]+w?)([0-9]*)('?)$")


class PermutationPuzzle:
    """A twisty puzzle defined by sticker permutations."""

    def __init__(
        self,
        name: str,
        stickers: Sequence[Sticker],
        moves: dict[str, Perm],
        face_names: Sequence[str],
        aliases: dict[str, str] | None = None,
    ):
        self.name = name
        self.stickers = list(stickers)
        self.moves = dict(moves)
        self.face_names = list(face_names)
        self.aliases = dict(aliases or {})
        self.n_stickers = len(self.stickers)
        self.solved: State = tuple(s.face for s in self.stickers)

    # -- state ops ---------------------------------------------------------

    def apply(self, state: State, perm: Perm) -> State:
        out = [0] * len(state)
        for i, d in enumerate(perm):
            out[d] = state[i]
        return tuple(out)

    def is_solved(self, state: State) -> bool:
        return tuple(state) == self.solved

    # -- notation ----------------------------------------------------------

    def parse_token(self, tok: str) -> Perm:
        m = TOKEN_RE.match(tok)
        if not m:
            raise ValueError(f"{self.name}: cannot parse move {tok!r}")
        base, rep, prime = m.groups()
        base = self.aliases.get(base, base)
        if base not in self.moves:
            raise ValueError(f"{self.name}: unknown move {base!r} (in {tok!r})")
        k = int(rep) if rep else 1
        if prime:
            k = -k
        return power(self.moves[base], k)

    def parse(self, alg: str | Iterable[str]) -> Perm:
        toks = alg.split() if isinstance(alg, str) else list(alg)
        out = identity(self.n_stickers)
        for t in toks:
            out = compose(out, self.parse_token(t))
        return out

    def do(self, alg: str | Iterable[str], state: State | None = None) -> State:
        return self.apply(self.solved if state is None else state, self.parse(alg))

    # -- scrambling --------------------------------------------------------

    def random_walk(
        self,
        length: int,
        rng: random.Random | None = None,
        move_set: Sequence[str] | None = None,
    ) -> tuple[State, list[str]]:
        rng = rng or random.Random()
        names = list(move_set or self.moves.keys())
        state = self.solved
        seq: list[str] = []
        for _ in range(length):
            base = rng.choice(names)
            k = rng.choice([1, 2, 3]) if order(self.moves[base]) == 4 else rng.choice(
                list(range(1, order(self.moves[base])))
            )
            tok = base + ("" if k == 1 else str(k))
            seq.append(tok)
            state = self.apply(state, power(self.moves[base], k))
        return state, seq

    # -- introspection -----------------------------------------------------

    def facelets(self, state: State) -> str:
        """Compact string of face letters, one char per sticker."""
        letters = [f[0] for f in self.face_names]
        return "".join(letters[c] for c in state)

    def check_moves(self) -> None:
        """Sanity-check that every move is a genuine permutation."""
        n = self.n_stickers
        for name, p in self.moves.items():
            assert len(p) == n, f"{name}: wrong length"
            assert sorted(p) == list(range(n)), f"{name}: not a bijection"

    def __repr__(self) -> str:
        return (
            f"<{self.name}: {self.n_stickers} stickers, "
            f"{len(self.moves)} base moves>"
        )


# --------------------------------------------------------------------------
# builder: derive permutations from geometry
# --------------------------------------------------------------------------


def compile_perm(p: Perm):
    """Compile a permutation into a fast ``state -> state`` callable.

    ~3x faster than :meth:`PermutationPuzzle.apply` because the whole gather
    happens in C.  Use this in solver inner loops.
    """
    from operator import itemgetter

    return itemgetter(*inverse(p))


def build_move(
    stickers: Sequence[Sticker],
    moved: Callable[[Sticker], bool],
    rot: Callable[[Vec], Vec],
) -> Perm:
    """Build a sticker permutation from a predicate + a rigid rotation."""
    lookup = {pkey(s.pos): i for i, s in enumerate(stickers)}
    if len(lookup) != len(stickers):
        raise ValueError("duplicate sticker positions")
    perm = list(range(len(stickers)))
    for i, s in enumerate(stickers):
        if not moved(s):
            continue
        k = pkey(rot(s.pos))
        j = lookup.get(k)
        if j is None:
            raise ValueError(f"rotation left the sticker set: {s} -> {k}")
        perm[i] = j
    return tuple(perm)
