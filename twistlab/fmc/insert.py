"""Insertion finding: where to splice an algorithm, and which one.

    python -m fmc.insert

Given a skeleton leaving a 3-cycle, every insertion slot demands a *different*
algorithm -- the conjugate ``Q·X^-1·Q^-1`` for that slot's suffix ``Q``. So
the search is not "find one algorithm and try it everywhere"; it is one
database lookup per slot, and the slots differ in how much the answer cancels
against its neighbours.

That cancellation is the entire reason to prefer one slot over another. Two
slots can demand algorithms of identical length and differ by four moves in
the finished solution. Ranking on algorithm length instead of on spliced
length -- an easy mistake, since the algorithm is what you look up -- throws
away the only thing the search is for.

Multiple insertions are handled by beam search over the same primitive. After
one insertion the skeleton is longer and its leftover has changed, so the
second insertion is a fresh problem in the same shape.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from twistlab.core import compose, inverse as perm_inverse

from .algs import load
from .moves import cancel, length, parse, to_str
from .skeleton import PUZZLE, Skeleton, classify, perm_of


@dataclass
class Insertion:
    slot: int
    alg: list
    final: list
    cancelled: int

    @property
    def final_length(self) -> int:
        return len(self.final)

    def __str__(self) -> str:
        return (f"slot {self.slot:>2}: insert {to_str(self.alg):<28} "
                f"-> {self.final_length} moves "
                f"({self.cancelled} cancelled)")


def find(skel: Skeleton, table: dict | None = None,
         limit: int | None = None) -> list[Insertion]:
    """All single insertions that finish the skeleton, best first."""
    table = table if table is not None else load()
    sol = skel.solution
    scramble = parse(skel.scramble)
    x = perm_of(to_str(cancel(scramble + sol)))
    xi = perm_inverse(x)

    out: list[Insertion] = []
    for slot in range(len(sol) + 1):
        q = perm_of(to_str(sol[slot:]))
        need = compose(compose(q, xi), perm_inverse(q))
        alg = table.get(need)
        if alg is None:
            continue
        final = cancel(sol[:slot] + list(alg) + sol[slot:])
        saved = len(sol) + len(alg) - len(final)
        out.append(Insertion(slot, list(alg), final, saved))

    out.sort(key=lambda i: (i.final_length, -i.cancelled))
    return out[:limit] if limit else out


def verify(skel: Skeleton, ins: Insertion) -> bool:
    """Apply the finished solution to the scramble and check it solves."""
    seq = to_str(cancel(parse(skel.scramble) + ins.final))
    return PUZZLE.is_solved(PUZZLE.do(seq)) if seq else True


@dataclass
class Node:
    solution: list
    inserted: int = 0
    algs: list = field(default_factory=list)


def _leftover_of(scramble, sol):
    seq = to_str(cancel(parse(scramble) + sol))
    state = PUZZLE.do(seq) if seq else PUZZLE.solved
    return classify(state), state


def solve(skel: Skeleton, table: dict | None = None, max_insertions: int = 2,
          beam: int = 12) -> Insertion | None:
    """Finish a skeleton with up to ``max_insertions`` algorithms.

    Beam search: at each level keep the shortest partial solutions, since a
    partial that is already long cannot become the best finished one.
    """
    table = table if table is not None else load()
    frontier = [Node(skel.solution)]

    for depth in range(max_insertions):
        finished = []
        nxt: list[Node] = []
        for node in frontier:
            probe = Skeleton(skel.scramble, to_str(node.solution), "")
            for ins in find(probe, table, limit=beam):
                finished.append(Insertion(ins.slot, ins.alg, ins.final,
                                          ins.cancelled))
            if depth + 1 >= max_insertions:
                continue
            # partial insertions: reduce the leftover without finishing
            sol = node.solution
            for slot in range(0, len(sol) + 1, max(1, len(sol) // 8 or 1)):
                for alg in _candidates(table, beam):
                    cand = cancel(sol[:slot] + list(alg) + sol[slot:])
                    lo, _ = _leftover_of(skel.scramble, cand)
                    if lo.solved:
                        finished.append(
                            Insertion(slot, list(alg), cand,
                                      len(sol) + len(alg) - len(cand)))
                    else:
                        nxt.append(Node(cand, node.inserted + 1,
                                        node.algs + [alg]))
        if finished:
            finished.sort(key=lambda i: i.final_length)
            return finished[0]
        nxt.sort(key=lambda n: len(n.solution))
        frontier = nxt[:beam]
    return None


_CAND_CACHE: list | None = None


def _candidates(table: dict, n: int) -> list:
    global _CAND_CACHE
    if _CAND_CACHE is None:
        _CAND_CACHE = sorted(table.values(), key=len)
    return _CAND_CACHE[:n]


def main() -> None:
    import random

    from .bench import random_skeleton

    table = load()
    print("Insertion finding on generated skeletons")
    print()
    rng = random.Random(0)
    for i in range(5):
        skel, cycle_len = random_skeleton(rng, skeleton_len=14, table=table)
        found = find(skel, table)
        print(f"skeleton {len(skel):>2} moves, leftover "
              f"{skel.leftover().describe()}")
        if not found:
            print("  no insertion found")
            continue
        best = found[0]
        print(f"  {len(found)} slots admit an insertion; "
              f"best {best.final_length} moves, worst "
              f"{found[-1].final_length}")
        print(f"  {best}")
        print(f"  verified: {verify(skel, best)}")
        print()


if __name__ == "__main__":
    main()
