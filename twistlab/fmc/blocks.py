"""Exact block solving, which is what the skeleton search actually needs.

Greedy beam search on "how many block pieces are placed" does not work, and it
fails for a specific reason worth recording: completing a 2x2x2 block usually
requires temporarily *breaking* it, so the greedy score has to go down before
it can go up. Measured, a beam of 600 plateaus at 4 of 6 pieces and never
finishes, at any depth up to 10.

The fix is not a better heuristic on the same search. It is to make the block
subproblem exact. A 2x2x2 block is 6 pieces (1 corner, 3 edges, and the two
centres are fixed by the frame), which is a small enough coordinate space to
build a full pattern database by backwards BFS from solved. IDA* against an
admissible PDB heuristic then finds a provably optimal block solve in
milliseconds.

That admissibility matters downstream: the skeleton search wants *all* optimal
and near-optimal block solves, not one, because which block solve you pick
determines what is left for the rest of the skeleton. A heuristic search
returns one arbitrary answer; this returns the whole set at a given length.
"""

from __future__ import annotations

import pathlib
import pickle
import time
from dataclasses import dataclass

from twistlab.core import get_puzzle
from twistlab.core.cube_nxn import facelet_index
from twistlab.core.pieces import decompose

from .moves import cancel, parse, to_str

PUZZLE = get_puzzle("3x3")
PIECES = decompose(PUZZLE)
FACES = "URFDLB"
TURNS = (1, 2, 3)
OPPOSITE = {"U": "D", "D": "U", "R": "L", "L": "R", "F": "B", "B": "F"}


def _slot(face: str, r: int, c: int) -> int:
    return PIECES.slot_of_sticker[facelet_index(face, r, c, 3)]


# 2x2x2 block at DBL: the DBL corner plus the DB, DL and BL edges.
BLOCK_222 = sorted({
    _slot("D", 2, 0),           # DBL corner
    _slot("D", 2, 1),           # DB edge
    _slot("D", 1, 0),           # DL edge
    _slot("L", 1, 0),           # BL edge
})

# 2x2x3 extends the block up the B-L column.
BLOCK_223 = sorted(set(BLOCK_222) | {
    _slot("D", 0, 0),           # DFL corner region
    _slot("L", 0, 0),
    _slot("B", 0, 0),
})

# stickers to track, one block per coordinate
TRACK_222 = tuple(sorted(i for s in BLOCK_222 for i in PIECES.slots[s]))
TRACK_223 = tuple(sorted(i for s in BLOCK_223 for i in PIECES.slots[s]))


# --------------------------------------------------------------------------
# The block coordinate.
#
# The obvious coordinate -- the colours sitting at the block's home facelets --
# does NOT work, and the failure is instructive. Applying a move brings
# stickers in from outside the tracked set, and their colours are not
# determined by the coordinate, so moves are not well defined on it. It is not
# a quotient of the state space, just a lossy projection. BFS over it
# "exhausted" at 76,996 entries, well short of the true space, and produced
# solutions that did not solve the block.
#
# The correct coordinate tracks the block PIECES: where each one currently
# sits and how it is twisted. Moves act on that deterministically, because
# PIECES.moves[f][src] = (dst, shift) depends only on the slot. Size is
# 24 * 24 * 22 * 20 = 253,440 -- one corner (8 slots x 3 twists) and three
# edges (12 x 2, then 11 x 2, then 10 x 2).

MOVE_LIST = [(f, k) for f in FACES for k in TURNS]
MOVE_TOKEN = {(f, k): f + ("" if k == 1 else "2" if k == 2 else "'")
              for f, k in MOVE_LIST}

BLOCK_PIECES = tuple(BLOCK_222)
MOD = tuple(len(PIECES.slots[s]) for s in BLOCK_PIECES)


def _slot_tables():
    """Composed slot-level transitions for all 18 quarter/half/inverse turns."""
    tables = {}
    for f in FACES:
        base = PIECES.moves[f]
        cur = list(range(len(base))), [0] * len(base)
        pos = list(range(len(base)))
        ori = [0] * len(base)
        for k in (1, 2, 3):
            npos, nori = [0] * len(base), [0] * len(base)
            for srcslot in range(len(base)):
                d, sh = base[pos[srcslot]]
                npos[srcslot] = d
                nori[srcslot] = ori[srcslot] + sh
            pos, ori = npos, nori
            tables[(f, k)] = tuple((pos[i], ori[i]) for i in range(len(base)))
    return tables


SLOT_TABLE = _slot_tables()

START = tuple((s, 0) for s in BLOCK_PIECES)


def step(state, move):
    """Apply one move to a block coordinate."""
    tbl = SLOT_TABLE[move]
    return tuple(
        (tbl[sl][0], (o + tbl[sl][1]) % MOD[i])
        for i, (sl, o) in enumerate(state))


def coord_after(moves) -> tuple:
    """Block coordinate reached by applying a move sequence from solved."""
    st = START
    for m in (parse(moves) if isinstance(moves, str) else moves):
        st = step(st, m)
    return st


@dataclass
class BlockGraph:
    """The block coordinate space as an explicit graph.

    ``dist`` is the EXACT distance from each coordinate to the solved block,
    not a lower bound, because the coordinate space is small enough to
    enumerate completely. That changes the algorithm: with an exact distance
    function there is nothing to search. Every optimal solution is a path along
    which ``dist`` drops by exactly one at every step, so enumerating optimal
    block solves is a gradient walk rather than IDA*.

    This is the difference between a few milliseconds and minutes. The IDA*
    version of this, with the same table used as a heuristic, was too slow to
    finish a single scramble in pure Python.
    """

    index: dict          # coordinate -> node id
    dist: list           # node id -> exact distance to solved
    trans: list          # node id -> [node id per move]

    def node_of(self, coordinate) -> int | None:
        return self.index.get(coordinate)

    def h(self, coordinate) -> int:
        n = self.index.get(coordinate)
        return self.dist[n] if n is not None else 0


def build_graph(verbose: bool = False) -> BlockGraph:
    """Enumerate the block coordinate space by BFS from solved."""
    t0 = time.time()
    index = {START: 0}
    coords = [START]
    dist = [0]
    frontier = [0]
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        for nid in frontier:
            st = coords[nid]
            for m in MOVE_LIST:
                c = step(st, m)
                if c not in index:
                    index[c] = len(coords)
                    coords.append(c)
                    dist.append(depth)
                    nxt.append(index[c])
        frontier = nxt
        if verbose and nxt:
            print(f"    depth {depth}: {len(nxt):>7,} new, {len(coords):>7,} total")

    trans = [[0] * len(MOVE_LIST) for _ in range(len(coords))]
    for nid, st in enumerate(coords):
        row = trans[nid]
        for mi, m in enumerate(MOVE_LIST):
            row[mi] = index[step(st, m)]
    if verbose:
        print(f"    {len(coords):,} coordinates, max distance {max(dist)}, "
              f"{time.time() - t0:.0f}s")
    return BlockGraph(index, dist, trans)


_GRAPH_CACHE: dict = {}
GRAPH_FILE = pathlib.Path(__file__).with_name("block_graph.pkl")


def get_graph(verbose: bool = False) -> BlockGraph:
    if "g" in _GRAPH_CACHE:
        return _GRAPH_CACHE["g"]
    if GRAPH_FILE.exists():
        with open(GRAPH_FILE, "rb") as fh:
            _GRAPH_CACHE["g"] = pickle.load(fh)
            return _GRAPH_CACHE["g"]
    g = build_graph(verbose=verbose)
    _GRAPH_CACHE["g"] = g
    with open(GRAPH_FILE, "wb") as fh:
        pickle.dump(g, fh)
    return g


def solve_block(scramble, graph: BlockGraph | None = None,
                want: int = 40, extra: int = 0) -> list[list]:
    """All optimal block solutions, by walking the exact distance gradient.

    With ``extra`` > 0, also returns solutions that long past optimal, which
    the skeleton search wants: a block solve one move longer can leave a much
    better remainder, and that trade is the whole point of choosing among them.
    """
    graph = graph or get_graph()
    scr = cancel(parse(scramble)) if isinstance(scramble, str) else list(scramble)
    start = graph.node_of(coord_after(scr))
    if start is None:
        return []

    dist, trans = graph.dist, graph.trans
    out: list[list] = []
    budget = dist[start] + extra

    def walk(node, path):
        if len(out) >= want:
            return
        if dist[node] == 0:
            if path:
                out.append(list(path))
            return
        remaining = budget - len(path)
        if remaining < dist[node]:
            return
        last = path[-1][0] if path else None
        prev = path[-2][0] if len(path) > 1 else None
        for mi, m in enumerate(MOVE_LIST):
            f = m[0]
            if f == last:
                continue
            if last and OPPOSITE[last] == f and prev == f:
                continue
            nxt = trans[node][mi]
            if dist[nxt] > remaining - 1:
                continue
            path.append(m)
            walk(nxt, path)
            path.pop()

    walk(start, [])
    out.sort(key=len)
    return out

# The PDB-plus-IDA* implementation that used to live here has been removed.
#
# It was strictly worse and it was also silently *shadowing* the gradient walk
# above: defined later in the same module, it won the name `solve_block`, so
# every call went to the slow path. A depth-6 block took 78 seconds and 22
# million node expansions for two solutions. The gradient walk does the same
# work in milliseconds, because with an exact distance table there is nothing
# to search -- an optimal solution is any path along which the distance drops
# by one each move.
#
# Worth recording as a failure mode: the module imported cleanly, the results
# were correct, and the only symptom was the runtime.
