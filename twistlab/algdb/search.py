"""Optimal algorithm search under a move-set constraint.

Bidirectional (meet-in-the-middle) search.  One backward table is built once
from the goal set and then reused by every case, which is what makes running
all 78 last-layer cases cheap.

Guarantee: with a backward table complete to depth ``B`` and a forward search
to depth ``F``, every solution of length <= ``B + F`` is reachable (split any
such solution as ``f = max(0, L - B)`` forward moves and the rest backward).
Scanning forward depths in increasing order and stopping once the depth
reaches the best length found therefore returns a genuine optimum.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from operator import itemgetter
from typing import Callable, Iterable, Sequence

from twistlab.core import PermutationPuzzle, compose, inverse, order, power


@dataclass(frozen=True)
class MoveEntry:
    token: str
    base: str
    turns: int
    perm: tuple[int, ...]
    apply: Callable


def expand(puz: PermutationPuzzle, bases: Sequence[str]) -> list[MoveEntry]:
    """All distinct turns of each base move, as tokens plus fast appliers."""
    out: list[MoveEntry] = []
    for b in bases:
        p = puz.moves[b]
        o = order(p)
        for k in range(1, o):
            if k == 1:
                tok = b
            elif k == o - 1:
                tok = b + "'"
            else:
                tok = f"{b}{k}"
            q = power(p, k)
            out.append(MoveEntry(tok, b, k, q, itemgetter(*inverse(q))))
    return out


def order_of_base(moves: Sequence[MoveEntry], base: str) -> int:
    return max(m.turns for m in moves if m.base == base) + 1


def invert_alg(tokens: Sequence[str], moves: Sequence[MoveEntry]) -> list[str]:
    by_base = {(m.base, m.turns): m.token for m in moves}
    by_token = {m.token: m for m in moves}
    out = []
    for tok in reversed(list(tokens)):
        m = by_token[tok]
        o = order_of_base(moves, m.base)
        out.append(by_base[(m.base, (o - m.turns) % o)])
    return out


@dataclass
class Solution:
    tokens: list[str]
    length: int
    seed: int  # which pre-AUF variant of the case it applies to

    def __str__(self) -> str:
        return " ".join(self.tokens)


@dataclass
class MITM:
    puz: PermutationPuzzle
    moves: list[MoveEntry]
    goals: list[tuple[int, ...]]
    depth: int = 7
    table: dict[bytes, bytes] = field(default_factory=dict)
    active: tuple[int, ...] = ()
    build_seconds: float = 0.0
    max_states: int = 3_000_000
    _blocked: tuple[frozenset[str], ...] = ()

    # ------------------------------------------------------------- helpers

    def key(self, state) -> bytes:
        return bytes(state[i] for i in self.active)

    def _init_commuting(self) -> None:
        """Precompute, per move, which bases may not follow it.

        Same base is always blocked (two turns of one face collapse). Bases
        whose permutations commute are blocked in one direction only, so that
        exactly one ordering of e.g. ``R L`` is explored.
        """
        bases = []
        for m in self.moves:
            if m.base not in bases:
                bases.append(m.base)
        rank = {b: i for i, b in enumerate(bases)}
        perms = {m.base: m.perm for m in self.moves}
        blocked = []
        for m in self.moves:
            bad = {m.base}
            for b in bases:
                if b == m.base:
                    continue
                if rank[b] < rank[m.base] and compose(perms[m.base], perms[b]) == compose(
                    perms[b], perms[m.base]
                ):
                    bad.add(b)
            blocked.append(frozenset(bad))
        self._blocked = tuple(blocked)

    def _init_active(self) -> None:
        n = self.puz.n_stickers
        moved = set()
        for m in self.moves:
            moved.update(i for i in range(n) if m.perm[i] != i)
        self.active = tuple(sorted(moved))

    # --------------------------------------------------------------- build

    def build(self, verbose: bool = False) -> "MITM":
        t0 = time.time()
        self._init_active()
        self._init_commuting()
        self.table = {}
        frontier: list[tuple] = []
        for g in self.goals:
            k = self.key(g)
            if k not in self.table:
                self.table[k] = b""
                frontier.append((g, b""))
        capped = False
        for d in range(1, self.depth + 1):
            nxt = []
            for state, alg in frontier:
                bad = self._blocked[alg[-1]] if alg else frozenset()
                for mi, m in enumerate(self.moves):
                    if m.base in bad:
                        continue
                    ns = m.apply(state)
                    k = bytes(ns[i] for i in self.active)
                    if k in self.table:
                        continue
                    na = alg + bytes([mi])
                    self.table[k] = na
                    nxt.append((ns, na))
                if len(self.table) > self.max_states:
                    capped = True
                    break
            if capped:
                # this ply is only partially expanded, so the last depth that
                # is genuinely complete -- and that the coverage bound may
                # rely on -- is the previous one
                self.depth = d - 1
                if verbose:
                    print(f"  table cap hit inside depth {d}; "
                          f"complete to depth {d - 1} only")
                break
            frontier = nxt
            if verbose:
                print(f"  backward depth {d}: {len(nxt):>9,} new, "
                      f"{len(self.table):>9,} total")
            if len(self.table) > self.max_states:
                self.depth = d
                if verbose:
                    print(f"  table cap reached; complete to depth {d} only")
                break
        self.build_seconds = time.time() - t0
        return self

    # --------------------------------------------------------------- solve

    def solve(self, seeds: Sequence[tuple[int, ...]], max_forward: int = 8
              ) -> Solution | None:
        """Shortest algorithm from any seed state to any goal state.

        Returns None if no solution of length <= ``max_forward + depth``
        exists under this move set.
        """
        best: Solution | None = None
        frontier = []
        seen: set[bytes] = set()
        for si, s in enumerate(seeds):
            k = self.key(s)
            hit = self.table.get(k)
            if hit is not None:
                cand = Solution(self._finish([], hit), len(hit), si)
                if best is None or cand.length < best.length:
                    best = cand
            if k not in seen:
                seen.add(k)
                frontier.append((s, b"", si))

        for f in range(1, max_forward + 1):
            # the table is complete to self.depth, so after finishing forward
            # depth f-1 every solution of length <= (f-1) + depth was found
            if best is not None and best.length <= (f - 1) + self.depth:
                break
            if best is not None and f >= best.length:
                break
            nxt = []
            for state, alg, si in frontier:
                bad = self._blocked[alg[-1]] if alg else frozenset()
                for mi, m in enumerate(self.moves):
                    if m.base in bad:
                        continue
                    ns = m.apply(state)
                    k = bytes(ns[i] for i in self.active)
                    if k in seen:
                        continue
                    seen.add(k)
                    na = alg + bytes([mi])
                    hit = self.table.get(k)
                    if hit is not None:
                        total = f + len(hit)
                        if best is None or total < best.length:
                            best = Solution(
                                self._finish(list(na), hit), total, si
                            )
                    nxt.append((ns, na, si))
            frontier = nxt
        return best

    def _finish(self, forward: list[int], backward: bytes) -> list[str]:
        fwd = [self.moves[i].token for i in forward]
        bwd = [self.moves[i].token for i in backward]
        return fwd + invert_alg(bwd, self.moves)

    # ------------------------------------------------------------- utility

    def verify(self, tokens: Sequence[str], seed: tuple[int, ...]) -> bool:
        by_token = {m.token: m for m in self.moves}
        state = seed
        for tok in tokens:
            state = by_token[tok].apply(state)
        gk = {self.key(g) for g in self.goals}
        return self.key(state) in gk
