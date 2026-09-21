"""Enumerate last-layer algorithm cases.

Cases are *generated*, not typed in.  OLL is every legal orientation of the
four LL corners and four LL edges with the rest of the cube solved; PLL is
every legal permutation of those pieces with everything oriented.  Cases are
then collapsed into equivalence classes under AUF, ``g ~ U^i g U^j``.

That the orbit counts come out at exactly 57 and 21 is the correctness test:
those are the numbers the speedsolving community arrived at by hand.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations, product

from twistlab.core import get_puzzle, compose, inverse, power
from twistlab.core.pieces import Pieces, decompose

U_FACE = 0


@dataclass(frozen=True)
class Case:
    """A last-layer case: a name, a group element, and its AUF class key."""

    family: str          # "OLL" or "PLL"
    index: int
    perm: tuple[int, ...]   # sticker permutation taking solved -> this case
    key: tuple[int, ...]    # canonical form, identical across the AUF class
    detail: str


class LastLayer:
    """LL slot bookkeeping for the 3x3x3."""

    def __init__(self):
        self.puz = get_puzzle("3x3")
        self.pc = decompose(self.puz)
        u_slots = [
            i
            for i, g in enumerate(self.pc.slots)
            if any(self.puz.stickers[s].face == U_FACE for s in g)
        ]
        self.corners = [i for i in u_slots if len(self.pc.slots[i]) == 3]
        self.edges = [i for i in u_slots if len(self.pc.slots[i]) == 2]
        assert len(self.corners) == 4 and len(self.edges) == 4
        # order both rings cyclically the way U turns move them
        self.corners = self._ring(self.corners)
        self.edges = self._ring(self.edges)
        self.u_perm = self.puz.moves["U"]

    def _ring(self, slots: list[int]) -> list[int]:
        tbl = self.pc.moves["U"]
        ring = [slots[0]]
        while len(ring) < len(slots):
            ring.append(tbl[ring[-1]][0])
        assert sorted(ring) == sorted(slots)
        return ring

    # ---------------------------------------------------------------- build

    def state_to_perm(self, state) -> tuple[int, ...]:
        """Sticker permutation realising a piece-level state."""
        perm = [0] * self.puz.n_stickers
        for dst, (pid, ori) in enumerate(state):
            home = self.pc.slots[pid]
            here = self.pc.slots[dst]
            m = len(home)
            for k in range(m):
                perm[home[k]] = here[(k + ori) % m]
        return tuple(perm)

    def build(self, corner_perm, corner_ori, edge_perm, edge_ori):
        """Assemble a full piece state from LL corner/edge data."""
        state = list(self.pc.solved)
        for k, slot in enumerate(self.corners):
            state[slot] = (self.corners[corner_perm[k]], corner_ori[k])
        for k, slot in enumerate(self.edges):
            state[slot] = (self.edges[edge_perm[k]], edge_ori[k])
        return tuple(state)

    def auf_key(self, perm: tuple[int, ...]) -> tuple[int, ...]:
        """Canonical representative of ``perm`` under pre- and post-AUF."""
        best = None
        for i in range(4):
            left = power(self.u_perm, i)
            for j in range(4):
                cand = compose(compose(left, perm), power(self.u_perm, j))
                if best is None or cand < best:
                    best = cand
        return best  # type: ignore[return-value]


def _orientation_sign(ll: LastLayer) -> bool:
    """Check that the piece orientation convention is globally consistent."""
    import random

    rng = random.Random(0)
    for _ in range(50):
        seq = [rng.choice("RUFLDB") + rng.choice(["", "'", "2"]) for _ in range(15)]
        st = ll.pc.do(seq)
        c = sum(o for s, (p, o) in enumerate(st) if len(ll.pc.slots[s]) == 3)
        e = sum(o for s, (p, o) in enumerate(st) if len(ll.pc.slots[s]) == 2)
        if c % 3 or e % 2:
            return False
    return True


def enumerate_oll(ll: LastLayer | None = None) -> list[Case]:
    ll = ll or LastLayer()
    assert _orientation_sign(ll), "orientation convention is not consistent"
    ident = (0, 1, 2, 3)
    seen: dict[tuple, Case] = {}
    for co in product(range(3), repeat=4):
        if sum(co) % 3:
            continue
        for eo in product(range(2), repeat=4):
            if sum(eo) % 2:
                continue
            if not any(co) and not any(eo):
                continue  # solved
            perm = ll.state_to_perm(ll.build(ident, co, ident, eo))
            key = ll.auf_key(perm)
            if key not in seen:
                seen[key] = Case("OLL", 0, perm, key, f"co={co} eo={eo}")
    out = sorted(seen.values(), key=lambda c: c.key)
    return [
        Case(c.family, i + 1, c.perm, c.key, c.detail) for i, c in enumerate(out)
    ]


def _parity(p) -> int:
    p = list(p)
    seen = [False] * len(p)
    par = 0
    for i in range(len(p)):
        if seen[i]:
            continue
        j, ln = i, 0
        while not seen[j]:
            seen[j] = True
            j = p[j]
            ln += 1
        par ^= (ln - 1) & 1
    return par


def enumerate_pll(ll: LastLayer | None = None) -> list[Case]:
    ll = ll or LastLayer()
    zero = (0, 0, 0, 0)
    ident = tuple(range(ll.puz.n_stickers))
    solved_key = ll.auf_key(ident)  # a bare AUF is not a case
    seen: dict[tuple, Case] = {}
    for cp in permutations(range(4)):
        for ep in permutations(range(4)):
            if _parity(cp) != _parity(ep):
                continue  # unreachable: overall permutation must be even
            perm = ll.state_to_perm(ll.build(cp, zero, ep, zero))
            key = ll.auf_key(perm)
            if key == solved_key:
                continue  # solved, or solved up to AUF
            if key not in seen:
                seen[key] = Case("PLL", 0, perm, key, f"cp={cp} ep={ep}")
    out = sorted(seen.values(), key=lambda c: c.key)
    return [
        Case(c.family, i + 1, c.perm, c.key, c.detail) for i, c in enumerate(out)
    ]


def all_cases() -> list[Case]:
    ll = LastLayer()
    return enumerate_oll(ll) + enumerate_pll(ll)
