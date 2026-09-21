"""Finding skeletons, not just finishing them.

    python -m fmc.skeletons

``insert.py`` takes a skeleton and splices in an algorithm. This produces the
skeletons. It is the harder half: a skeleton is a partial solution chosen not
because it is short but because what it *leaves behind* is cheap to fix, and
those two objectives pull against each other.

The search
----------
Iterative deepening over move sequences, scored by how close the resulting
leftover is to something the insertion finder can finish in one algorithm.
Two things make it tractable:

**Score on the leftover, not on solvedness.** A sequence that leaves a clean
3-cycle is a good skeleton even if it solves fewer pieces than one leaving a
scattered mess. Counting solved pieces -- the obvious heuristic -- actively
prefers the wrong thing, because a skeleton that solves 18 pieces and leaves
a 4-cycle plus a twist is worse than one solving 17 and leaving a 3-cycle.

**Search normal and inverse together (NISS).** A skeleton can extend from
either end. Since ``W = N + invert(I)``, extending on the inverse is the same
search with the scramble inverted, so both directions run in one loop with no
duplicated machinery. This is not an optimisation -- competitors use NISS
because some skeletons are only findable from the inverse, and a search
without it simply cannot see them.

What "good" means here is measured, not asserted: ``bench_end_to_end`` runs
generator plus insertion finder on random scrambles and reports the finished
move count, which is the only number an FMC solver cares about.
"""

from __future__ import annotations

import heapq
import random
import time
from dataclasses import dataclass, field

from twistlab.core import get_puzzle

from .algs import load
from .moves import cancel, invert, parse, to_str
from .skeleton import PUZZLE, Skeleton, classify

FACES = "URFDLB"
TURNS = (1, 2, 3)
OPPOSITE = {"U": "D", "D": "U", "R": "L", "L": "R", "F": "B", "B": "F"}


@dataclass(order=True)
class Candidate:
    score: float
    moves: list = field(compare=False, default_factory=list)
    on_inverse: bool = field(compare=False, default=False)
    leftover: object = field(compare=False, default=None)

    @property
    def length(self) -> int:
        return len(self.moves)


# 2x2x2 block in the DBL corner, then 2x2x3 extending it: the standard
# opening. Slots are indexed into PIECES.slots by the sticker set they hold.
def _block_slots():
    from .skeleton import PIECES, PUZZLE
    from twistlab.core.cube_nxn import facelet_index

    def slot_of(face, r, c):
        return PIECES.slot_of_sticker[facelet_index(face, r, c, 3)]

    # DBL 2x2x2: corner DBL, edges DB, DL, BL
    b222 = {slot_of("D", 2, 0), slot_of("D", 2, 1), slot_of("D", 1, 0),
            slot_of("L", 1, 0), slot_of("B", 1, 0), slot_of("B", 2, 0)}
    # extend down the L-B edge to a 2x2x3
    b223 = set(b222) | {slot_of("D", 0, 0), slot_of("L", 0, 0),
                        slot_of("B", 0, 0), slot_of("L", 1, 1)}
    return b222, b223


BLOCK_222, BLOCK_223 = _block_slots()


def block_progress(state) -> tuple[int, int]:
    """How many pieces of the 2x2x2 and 2x2x3 blocks are placed."""
    from .skeleton import PIECES, PUZZLE

    solved = PUZZLE.solved
    def placed(slots):
        n = 0
        for slot in slots:
            idx = PIECES.slots[slot]
            if all(state[i] == solved[i] for i in idx):
                n += 1
        return n
    return placed(BLOCK_222), placed(BLOCK_223)


def leftover_cost(lo) -> float:
    """How expensive is this leftover to fix with insertions?

    A pure 3-cycle is one insertion. Four or five misplaced pieces of one type
    is usually two. Mixed corner-and-edge leftovers are worse than the piece
    count suggests, because no single 3-cycle touches both.
    """
    c, e = lo.n_corners, lo.n_edges
    if c == 0 and e == 0:
        return 0.0
    if c == 3 and e == 0:
        return 1.0
    if e == 3 and c == 0:
        return 1.0
    if c == 0 or e == 0:
        n = c or e
        return 2.0 + 0.35 * max(0, n - 3)
    return 3.0 + 0.35 * (c + e - 6)


def score(lo, n_moves: int, state=None, stage: str = "block") -> float:
    """Predicted total cost of finishing from here.

    Scoring straight at "is the leftover a 3-cycle" does not work: from a
    random scramble no 3-cycle is reachable within any searchable depth, so
    every node scores the same and the beam wanders. Measured, that search
    finds zero skeletons at depth 10 with a beam of 800.

    Real FMC solving is stagewise -- build a block, extend it, then finish --
    so the score is stagewise too. During the block stage the objective is
    block progress; once a block is built the objective becomes the leftover.
    """
    if stage == "block" and state is not None:
        n222, n223 = block_progress(state)
        return n_moves + 3.0 * (6 - n222) + 1.2 * (10 - n223)
    return n_moves + 12.0 * leftover_cost(lo)


def _state_after(scramble: list, seq: list):
    combined = cancel(scramble + seq)
    s = to_str(combined)
    return PUZZLE.do(s) if s else PUZZLE.solved


def search(scramble: str, max_depth: int = 8, beam: int = 400,
           use_niss: bool = True, want: int = 20, stage: str = "block",
           verbose: bool = False) -> list[Skeleton]:
    """Beam search for skeletons leaving a cheap-to-fix remainder."""
    scr = cancel(parse(scramble))
    inv_scr = invert(scr)

    directions = [(False, scr)] + ([(True, inv_scr)] if use_niss else [])
    frontier: list[Candidate] = []
    for on_inv, base in directions:
        st = _state_after(base, [])
        lo = classify(st)
        frontier.append(Candidate(score(lo, 0, st, stage), [], on_inv, lo))

    found: list[tuple[float, Skeleton, object]] = []
    seen: set = set()

    for depth in range(1, max_depth + 1):
        nxt: list[Candidate] = []
        for cand in frontier:
            base = inv_scr if cand.on_inverse else scr
            last = cand.moves[-1][0] if cand.moves else None
            prev = cand.moves[-2][0] if len(cand.moves) > 1 else None
            for f in FACES:
                if f == last:
                    continue
                # canonical ordering for commuting pairs: R L yes, L R no
                if last and OPPOSITE[last] == f and prev == f:
                    continue
                for k in TURNS:
                    seq = cand.moves + [(f, k)]
                    state = _state_after(base, seq)
                    lo = classify(state)
                    key = (cand.on_inverse, tuple(cancel(seq)))
                    if key in seen:
                        continue
                    seen.add(key)
                    s = score(lo, len(cancel(seq)), state, stage)
                    c2 = Candidate(s, cancel(seq), cand.on_inverse, lo)
                    nxt.append(c2)
                    if leftover_cost(lo) <= 1.0 and not lo.solved:
                        skel = (Skeleton(scramble, "", to_str(invert(c2.moves)))
                                if c2.on_inverse
                                else Skeleton(scramble, to_str(c2.moves), ""))
                        found.append((len(skel), skel, lo))
        if not nxt:
            break
        nxt.sort(key=lambda c: c.score)
        frontier = nxt[:beam]
        if verbose:
            best = frontier[0]
            print(f"  depth {depth}: {len(nxt):>7,} nodes, kept {len(frontier)}, "
                  f"best score {best.score:.1f} "
                  f"({best.leftover.describe()}), skeletons {len(found)}")
        if len(found) >= want:
            break

    found.sort(key=lambda t: t[0])
    out, seen_sol = [], set()
    for _, skel, _ in found:
        s = skel.solution_str
        if s in seen_sol:
            continue
        seen_sol.add(s)
        out.append(skel)
        if len(out) >= want:
            break
    return out


def solve(scramble: str, table: dict | None = None, max_depth: int = 8,
          beam: int = 400, want: int = 20, use_niss: bool = True) -> dict | None:
    """Full pipeline: find skeletons, finish each, return the shortest."""
    from .insert import find, verify

    table = table if table is not None else load()
    skels = search(scramble, max_depth=max_depth, beam=beam,
                   use_niss=use_niss, want=want)
    best = None
    for skel in skels:
        for ins in find(skel, table)[:3]:
            if not verify(skel, ins):
                continue
            if best is None or ins.final_length < best["moves"]:
                best = {
                    "moves": ins.final_length,
                    "solution": to_str(ins.final),
                    "skeleton": skel.solution_str,
                    "skeleton_len": len(skel),
                    "leftover": skel.leftover().describe(),
                    "insertion": to_str(ins.alg),
                    "slot": ins.slot,
                    "on_inverse": bool(skel.inverse),
                }
    return best


def main() -> None:
    from .bench import random_moves

    table = load()
    rng = random.Random(0)
    print("End-to-end: scramble -> skeleton search -> insertion")
    print()
    results = []
    for i in range(6):
        scramble = to_str(random_moves(rng, 20))
        t0 = time.time()
        r = solve(scramble, table, max_depth=7, beam=300, want=25)
        dt = time.time() - t0
        if r is None:
            print(f"{i + 1}. {scramble}\n   no solution found ({dt:.0f}s)")
            continue
        results.append(r["moves"])
        print(f"{i + 1}. {scramble}")
        print(f"   {r['moves']} moves in {dt:.0f}s   "
              f"(skeleton {r['skeleton_len']}, {r['leftover']}"
              f"{', on inverse' if r['on_inverse'] else ''})")
        print(f"   {r['solution']}")
        seq = to_str(cancel(parse(scramble) + parse(r["solution"])))
        print(f"   verified: {PUZZLE.is_solved(PUZZLE.do(seq)) if seq else True}")
        print()

    if results:
        print(f"mean {sum(results) / len(results):.1f} moves over "
              f"{len(results)} scrambles "
              f"(best {min(results)}, worst {max(results)})")
        print()
        print("For scale: the FMC world record single is 16 and competitive")
        print("means sit near 20-25, both found by humans over a full hour.")


if __name__ == "__main__":
    main()
