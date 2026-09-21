"""Edge orientation and Domino Reduction: the modern FMC opening.

Domino Reduction is how essentially every low-move solution is found today,
including Tronto's 16-move world record. It reduces the cube to a state
solvable in ``<U, D, L2, R2, F2, B2>`` -- a 3x3x2 "domino" -- and is reached
in two steps, which are Thistlethwaite's G0 -> G1 -> G2:

    EO   orient all edges w.r.t. the F/B axis.
         Afterwards the cube is solvable in <U, D, L, R, F2, B2>.
    DR   from there, orient the corners w.r.t. U/D and get the four E-slice
         edges into the E slice.
         Afterwards the cube is solvable in <U, D, L2, R2, F2, B2>.

Coordinates
-----------
    EO       2^11               = 2,048
    CO       3^7                = 2,187
    E-slice  C(12,4)            =   495
    DR       CO x E-slice       = 1,082,565

Small enough that both phases get an exact distance table rather than a
heuristic, so every EO and every DR reported here is optimal for its step.

A coordinate is only usable if a move's effect on it does not depend on which
full state you picked to represent it. That is asserted everywhere and checked
nowhere in most implementations; here ``verify_tables`` finds several
representatives per coordinate and confirms they agree.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from twistlab.core import get_puzzle
from twistlab.core.pieces import decompose

PUZZLE = get_puzzle("3x3")
PIECES = decompose(PUZZLE)

CORNERS = [i for i, g in enumerate(PIECES.slots) if len(g) == 3]
EDGES = [i for i, g in enumerate(PIECES.slots) if len(g) == 2]

ALL_MOVES = [f + s for f in "URFDLB" for s in ("", "2", "'")]
# moves preserving EO w.r.t. F/B: F and B only as half turns
EO_KEEPING = [m for m in ALL_MOVES if m[0] not in "FB" or m[1:] == "2"]
# moves preserving DR: L, R also only as half turns
DR_KEEPING = [m for m in EO_KEEPING if m[0] not in "LR" or m[1:] == "2"]


def _edge_axis_groups():
    """Split edge slots by which axis pair they belong to.

    Derived from geometry rather than hard-coded: an E-slice edge is one whose
    two stickers both lie on side faces (never U or D).
    """
    e_slice, other = [], []
    for slot in EDGES:
        faces = {PUZZLE.stickers[s].face for s in PIECES.slots[slot]}
        if 0 in faces or 3 in faces:      # touches U or D
            other.append(slot)
        else:
            e_slice.append(slot)
    return e_slice, other


E_SLICE, NON_E_SLICE = _edge_axis_groups()
assert len(E_SLICE) == 4, E_SLICE


def _derive_convention(subgroup: list[str], slots: list[int],
                       modulus: int) -> dict[int, int]:
    """Find the orientation convention that the given subgroup preserves.

    ``core``'s piece model measures orientation geometrically -- the index of
    a piece's first sticker within its slot's canonical ring. That is a
    perfectly good convention but it is not the speedcubing one, and none of
    the three axis subgroups preserves it.

    Any two orientation conventions differ by a per-slot and a per-piece
    offset, and at home slot equals piece, so a single offset array ``c``
    suffices. The convention preserved by ``subgroup`` is then whichever ``c``
    satisfies

        c[piece] - c[slot] = -ori   (mod m)

    for every (slot, piece, ori) the subgroup can produce, so that the
    corrected orientation ``ori + c[piece] - c[slot]`` is zero throughout. That
    is a weighted union-find over Z_m, and its consistency is itself the check
    that such a convention exists -- deriving it beats trusting a remembered
    rule about which facelet to look at.

    Note the sign. Mod 2 it does not matter, since ``-ori == ori``, so an
    inverted constraint still produces a working EO and only breaks on CO.
    """
    parent = {s_: s_ for s_ in slots}
    offset = {s_: 0 for s_ in slots}

    def find(x):
        if parent[x] == x:
            return x, 0
        root, off = find(parent[x])
        parent[x] = root
        offset[x] = (offset[x] + off) % modulus
        return root, offset[x]

    def union(a, b, delta):
        """c[b] - c[a] = delta"""
        ra, oa = find(a)
        rb, ob = find(b)
        if ra == rb:
            if (ob - oa) % modulus != delta % modulus:
                raise AssertionError("no consistent orientation convention")
            return
        parent[rb] = ra
        offset[rb] = (oa + delta - ob) % modulus

    seen = {PIECES.solved}
    q = deque([PIECES.solved])
    while q:
        st = q.popleft()
        for slot in slots:
            piece, ori = st[slot]
            union(slot, piece, (-ori) % modulus)
        for m in subgroup:
            nxt = PIECES.do(m, st)
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
        if len(seen) > 60000:
            break

    return {s_: find(s_)[1] for s_ in slots}


EO_SUBGROUP = [m for m in ALL_MOVES if m[0] not in "FB" or m[1:] == "2"]
DR_SUBGROUP = [m for m in ALL_MOVES
               if m[0] in "UD" or m[1:] == "2"]

_EO_FIX = _derive_convention(EO_SUBGROUP, EDGES, 2)
_CO_FIX = _derive_convention(DR_SUBGROUP, CORNERS, 3)


def edge_ori(state, slot: int) -> int:
    piece, ori = state[slot]
    return (ori + _EO_FIX[piece] - _EO_FIX[slot]) % 2


def corner_ori(state, slot: int) -> int:
    piece, ori = state[slot]
    return (ori + _CO_FIX[piece] - _CO_FIX[slot]) % 3


def eo_coord(state) -> int:
    """Edge-orientation coordinate; 11 free bits, the 12th is parity."""
    bits = 0
    for k, slot in enumerate(EDGES[:-1]):
        bits |= edge_ori(state, slot) << k
    return bits


def co_coord(state) -> int:
    """Corner-orientation coordinate; 7 free trits."""
    v = 0
    for slot in CORNERS[:-1]:
        v = v * 3 + corner_ori(state, slot)
    return v


def eslice_coord(state) -> int:
    """Which 4 of the 12 edge slots currently hold E-slice pieces."""
    occupied = tuple(sorted(
        k for k, slot in enumerate(EDGES) if state[slot][0] in E_SLICE))
    return _ESLICE_INDEX[occupied]


def _build_eslice_index():
    from itertools import combinations

    return {c: i for i, c in enumerate(combinations(range(12), 4))}


_ESLICE_INDEX = _build_eslice_index()


@dataclass
class Phase:
    """One reduction step: a coordinate, a move set, and an exact table."""

    name: str
    size: int
    moves: list[str]
    table: np.ndarray          # coord x move -> coord
    dist: np.ndarray           # coord -> optimal distance to goal
    coord_fn: object

    def distance(self, state) -> int:
        return int(self.dist[self.coord_fn(state)])


def _coord_bfs(coord_fn, size: int, moves: list[str]):
    """One representative full state per coordinate value.

    BFS is keyed on the *coordinate*, not the full state. Keying on the full
    state instead walks the whole 4.3e19 group and exhausts memory long before
    the coordinate space is covered -- the coordinate is the quotient, so the
    search has to happen there.
    """
    start = PIECES.solved
    reps = {coord_fn(start): start}
    q = deque([start])
    while q and len(reps) < size:
        st = q.popleft()
        for m in moves:
            nxt = PIECES.do(m, st)
            c = coord_fn(nxt)
            if c not in reps:
                reps[c] = nxt
                q.append(nxt)
    return reps


def coord_table(coord_fn, size: int, moves: list[str]) -> np.ndarray:
    """Move table for a coordinate: coord x move -> coord."""
    reps = _coord_bfs(coord_fn, size, moves)
    if len(reps) != size:
        raise RuntimeError(f"only reached {len(reps)}/{size} coordinates")
    table = np.zeros((size, len(moves)), dtype=np.int32)
    for c, st in reps.items():
        for mi, m in enumerate(moves):
            table[c, mi] = coord_fn(PIECES.do(m, st))
    return table


def bfs_distances(table: np.ndarray, goal: int) -> np.ndarray:
    size = table.shape[0]
    dist = np.full(size, -1, dtype=np.int8)
    dist[goal] = 0
    frontier = np.array([goal], dtype=np.int32)
    d = 0
    while len(frontier):
        d += 1
        nxt = np.unique(table[frontier].ravel())
        nxt = nxt[dist[nxt] < 0]
        if not len(nxt):
            break
        dist[nxt] = d
        frontier = nxt
    return dist


def build_phase(name: str, coord_fn, size: int, moves: list[str],
                verbose: bool = False) -> Phase:
    table = coord_table(coord_fn, size, moves)
    dist = bfs_distances(table, coord_fn(PIECES.solved))
    if verbose:
        print(f"  {name}: {size:,} coords, depth {dist.max()}, "
              f"mean {dist.mean():.2f}")
    return Phase(name, size, moves, table, dist, coord_fn)


def build_dr_phase(verbose: bool = False) -> Phase:
    """DR as the product of two independent coordinates.

    CO and E-slice each transform on their own, so the 1,082,565-entry table
    is the composition of a 2,187 and a 495 table rather than a million-state
    search. Storing a representative state per DR coordinate would need
    gigabytes; this needs a few megabytes.
    """
    co = coord_table(co_coord, 2187, EO_KEEPING)
    es = coord_table(eslice_coord, 495, EO_KEEPING)
    size = 2187 * 495
    table = np.zeros((size, len(EO_KEEPING)), dtype=np.int32)
    co_idx = np.repeat(np.arange(2187), 495)
    es_idx = np.tile(np.arange(495), 2187)
    for mi in range(len(EO_KEEPING)):
        table[:, mi] = co[co_idx, mi] * 495 + es[es_idx, mi]
    goal = co_coord(PIECES.solved) * 495 + eslice_coord(PIECES.solved)
    dist = bfs_distances(table, goal)
    if verbose:
        print(f"  DR: {size:,} coords, depth {dist.max()}, "
              f"mean {dist.mean():.2f}")
    return Phase("DR", size, EO_KEEPING, table, dist, dr_coord)


def build_dr_lower_phase(verbose: bool = False) -> Phase:
    """DR distance under the FULL move set: an admissible lower bound.

    ``build_dr_phase`` measures distance to DR using only EO-keeping moves,
    which is the cost *after* EO is done. This measures it under every move,
    so it is a valid lower bound on the DR work remaining from any state,
    EO-solved or not. That is exactly what an IDA* search over the combined
    EO+DR problem needs as a heuristic.

    Built by the same composition trick: CO and E-slice transform
    independently, so two small tables compose into the million-entry one.
    A direct BFS with a representative state per coordinate takes minutes and
    gigabytes instead.
    """
    co = coord_table(co_coord, 2187, ALL_MOVES)
    es = coord_table(eslice_coord, 495, ALL_MOVES)
    size = 2187 * 495
    table = np.zeros((size, len(ALL_MOVES)), dtype=np.int32)
    co_idx = np.repeat(np.arange(2187), 495)
    es_idx = np.tile(np.arange(495), 2187)
    for mi in range(len(ALL_MOVES)):
        table[:, mi] = co[co_idx, mi] * 495 + es[es_idx, mi]
    goal = co_coord(PIECES.solved) * 495 + eslice_coord(PIECES.solved)
    dist = bfs_distances(table, goal)
    if verbose:
        print(f"  DR-lower: {size:,} coords, depth {dist.max()}, "
              f"mean {dist.mean():.2f}")
    return Phase("DR-lower", size, ALL_MOVES, table, dist, dr_coord)


def dr_lower_phase(verbose: bool = False) -> Phase:
    if "dr_low" not in _CACHE:
        _CACHE["dr_low"] = build_dr_lower_phase(verbose)
    return _CACHE["dr_low"]


def verify_tables(phase: Phase, coord_fn, trials: int = 4000,
                  seed: int = 0) -> int:
    """Confirm the coordinate is well defined under every move.

    If two full states share a coordinate but a move sends them to different
    coordinates, the projection is not a valid quotient and every distance in
    the table is meaningless. Representatives are gathered by random walk, so
    they are unrelated to the ones the table was built from.
    """
    import random

    rng = random.Random(seed)
    seen: dict[int, object] = {}
    st = PIECES.solved
    checked = 0
    for _ in range(trials):
        st = PIECES.do(rng.choice(ALL_MOVES), st)
        c = coord_fn(st)
        other = seen.get(c)
        if other is None:
            seen[c] = st
            continue
        if other == st:
            continue
        for mi, m in enumerate(phase.moves):
            a = coord_fn(PIECES.do(m, st))
            b = coord_fn(PIECES.do(m, other))
            if a != b:
                raise AssertionError(
                    f"{phase.name}: coord {c} not well defined under {m}")
            if phase.table[c, mi] != a:
                raise AssertionError(
                    f"{phase.name}: table disagrees with states at {c}/{m}")
            checked += 1
    return checked


_CACHE: dict = {}


def eo_phase(verbose: bool = False) -> Phase:
    if "eo" not in _CACHE:
        _CACHE["eo"] = build_phase("EO", eo_coord, 2048, ALL_MOVES, verbose)
    return _CACHE["eo"]


def dr_coord(state) -> int:
    return co_coord(state) * 495 + eslice_coord(state)


def dr_phase(verbose: bool = False) -> Phase:
    if "dr" not in _CACHE:
        _CACHE["dr"] = build_dr_phase(verbose)
    return _CACHE["dr"]
