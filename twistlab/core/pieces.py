"""Piece-level view of a puzzle, derived from the sticker model.

Stickers tell you colours; *pieces* tell you permutation and orientation,
which is what algorithm cases (OLL, PLL, COLL, parity) are actually defined
over.  Rather than hand-declaring cubies, pieces are recovered from geometry:
two stickers belong to the same piece exactly when they sit on different
faces and physically touch.  That rule works unchanged for cubes, the Skewb,
the Pyraminx and the Megaminx.

A piece-level state is a tuple of ``(piece_id, orientation)`` per slot.
``orientation`` is the index, within the slot's canonical sticker ordering,
of the piece's sticker 0.  Coordinates built from subsets of slots are closed
under the move group, so they make valid pattern databases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import math

from .puzzle import Perm, PermutationPuzzle, cross, dot, unit

PieceState = tuple[tuple[int, int], ...]  # slot -> (piece_id, orientation)


@dataclass
class Pieces:
    """Piece decomposition of a puzzle plus induced piece-level moves."""

    puz: PermutationPuzzle
    slots: list[list[int]]                  # slot -> canonical sticker indices
    slot_of_sticker: list[int]
    moves: dict[str, tuple[tuple[int, int], ...]]  # move -> per-slot (dest, shift)

    # ---------------------------------------------------------------- state

    @property
    def n_slots(self) -> int:
        return len(self.slots)

    @property
    def solved(self) -> PieceState:
        return tuple((i, 0) for i in range(self.n_slots))

    def apply(self, state: PieceState, move: str) -> PieceState:
        tbl = self.moves[move]
        out = list(state)
        for src, (dst, shift) in enumerate(tbl):
            pid, ori = state[src]
            out[dst] = (pid, (ori + shift) % len(self.slots[dst]))
        return tuple(out)

    def do(self, alg: str | Iterable[str], state: PieceState | None = None) -> PieceState:
        toks = alg.split() if isinstance(alg, str) else list(alg)
        st = self.solved if state is None else state
        for tok in toks:
            base, k = _split_token(tok)
            for _ in range(k % _order_of(self, base)):
                st = self.apply(st, base)
        return st

    def size(self, slot: int) -> int:
        return len(self.slots[slot])

    # ---------------------------------------------------------- coordinates

    def coord(self, state: PieceState, slots: Sequence[int]) -> tuple:
        """Coordinate over a subset of slots (a valid pattern-DB projection)."""
        return tuple(state[s] for s in slots)

    def to_stickers(self, state: PieceState) -> tuple[int, ...]:
        """Render a piece-level state back to sticker colours."""
        out = [0] * self.puz.n_stickers
        for slot, (pid, ori) in enumerate(state):
            here = self.slots[slot]
            home = self.slots[pid]
            for k, sticker in enumerate(here):
                out[sticker] = self.puz.stickers[home[(k - ori) % len(home)]].face
        return tuple(out)


def _split_token(tok: str) -> tuple[str, int]:
    base = tok.rstrip("'0123456789")
    rest = tok[len(base):]
    k = int(rest.rstrip("'") or 1)
    return base, -k if rest.endswith("'") else k


def _order_of(p: Pieces, base: str) -> int:
    from .puzzle import order

    return order(p.puz.moves[base])


def decompose(puz: PermutationPuzzle) -> Pieces:
    """Recover pieces from the sticker anchors set by the puzzle builders.

    Every builder tags each sticker with the feature of the underlying solid
    that its piece is attached to (a cubie centre, a vertex, an edge
    midpoint). Grouping by anchor is exact; distance clustering is not, since
    on the Megaminx and Pyraminx the gap between "same piece" and "different
    piece" is only about 12%.
    """
    n = puz.n_stickers
    if any(s.anchor is None for s in puz.stickers):
        raise ValueError(f"{puz.name}: stickers are missing piece anchors")

    groups: dict[object, list[int]] = {}
    for i, s in enumerate(puz.stickers):
        groups.setdefault(s.anchor, []).append(i)

    slots = sorted(
        (_canonical_order(puz, g) for g in groups.values()), key=lambda g: g[0]
    )
    slot_of = [0] * n
    for si, g in enumerate(slots):
        for s_i in g:
            slot_of[s_i] = si

    moves: dict[str, tuple[tuple[int, int], ...]] = {}
    for name, perm in puz.moves.items():
        tbl: list[tuple[int, int]] = []
        for si, g in enumerate(slots):
            images = [perm[s_i] for s_i in g]
            dst = slot_of[images[0]]
            if any(slot_of[im] != dst for im in images):
                raise ValueError(f"move {name} tears piece {si} apart")
            shift = slots[dst].index(images[0])
            m = len(g)
            for k in range(m):
                if slots[dst][(k + shift) % m] != images[k]:
                    raise ValueError(
                        f"move {name} is not a cyclic shift on piece {si}; "
                        "canonical ordering is inconsistent"
                    )
            tbl.append((dst, shift))
        moves[name] = tuple(tbl)

    return Pieces(puz, slots, slot_of, moves)


def _canonical_order(puz: PermutationPuzzle, group: list[int]) -> list[int]:
    """Order a piece's stickers consistently around its outward axis.

    Sorting by face index would reverse the cyclic order on half the corners
    (UFR reads U,R,F clockwise but UBR reads U,B,R), which breaks the
    "orientation is a cyclic shift" model.  Ordering by angle about the
    piece's outward axis is chirality-consistent everywhere.
    """
    if len(group) <= 2:
        return sorted(group, key=lambda i: puz.stickers[i].face)
    pts = [puz.stickers[i].pos for i in group]
    axis = unit(tuple(sum(p[k] for p in pts) / len(pts) for k in range(3)))  # type: ignore
    origin = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
    ref = pts[0]
    u = tuple(ref[k] - origin[k] for k in range(3))
    u = unit(tuple(u[k] - dot(u, axis) * axis[k] for k in range(3)))  # type: ignore
    w = cross(axis, u)

    def angle(i: int) -> float:
        v = tuple(puz.stickers[i].pos[k] - origin[k] for k in range(3))
        return math.atan2(dot(v, w), dot(v, u)) % (2 * math.pi)

    ring = sorted(group, key=angle)
    start = min(range(len(ring)), key=lambda k: puz.stickers[ring[k]].face)
    return ring[start:] + ring[:start]


def piece_kinds(p: Pieces) -> dict[int, list[int]]:
    """Group slots by number of stickers (1 = centre, 2 = edge, 3 = corner)."""
    out: dict[int, list[int]] = {}
    for si, g in enumerate(p.slots):
        out.setdefault(len(g), []).append(si)
    return out
