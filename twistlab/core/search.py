"""Search primitives shared by every solver in twistlab.

Nothing here knows about cubes specifically: you hand it a start state, a
successor function, and (optionally) a heuristic.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Hashable, Iterable, Iterator, Sequence

from .puzzle import Perm, PermutationPuzzle, power

Move = tuple[str, int]  # (base move name, repetition count)


# --------------------------------------------------------------------------
# move sets
# --------------------------------------------------------------------------


def expand_moves(
    puz: PermutationPuzzle, bases: Sequence[str] | None = None
) -> list[tuple[str, Perm]]:
    """All (token, permutation) pairs for the given base moves.

    ``R`` of order 4 expands to R, R2, R'; a move of order 3 expands to X, X';
    order 5 to X, X2, X2', X'.
    """
    from .puzzle import order as perm_order

    out: list[tuple[str, Perm]] = []
    for b in bases or list(puz.moves):
        p = puz.moves[b]
        o = perm_order(p)
        for k in range(1, o):
            if k == 1:
                tok = b
            elif k == o - 1:
                tok = b + "'"
            elif o - k < k:
                tok = f"{b}{o - k}'"
            else:
                tok = f"{b}{k}"
            out.append((tok, power(p, k)))
    return out


def base_of(token: str) -> str:
    return token.rstrip("'0123456789")


# --------------------------------------------------------------------------
# breadth-first search / pruning tables
# --------------------------------------------------------------------------


def bfs(
    start: Hashable,
    successors: Callable[[Hashable], Iterable[Hashable]],
    max_depth: int | None = None,
    report: Callable[[int, int], None] | None = None,
) -> dict[Hashable, int]:
    """Full BFS from ``start``; returns {state: distance}."""
    dist: dict[Hashable, int] = {start: 0}
    frontier = [start]
    d = 0
    while frontier and (max_depth is None or d < max_depth):
        d += 1
        nxt = []
        for s in frontier:
            for t in successors(s):
                if t not in dist:
                    dist[t] = d
                    nxt.append(t)
        frontier = nxt
        if report:
            report(d, len(frontier))
    return dist


def puzzle_successors(
    puz: PermutationPuzzle, moves: Sequence[tuple[str, Perm]]
) -> Callable[[tuple[int, ...]], Iterator[tuple[int, ...]]]:
    def succ(state):
        for _, p in moves:
            yield puz.apply(state, p)

    return succ


def pruning_table(
    puz: PermutationPuzzle,
    coord: Callable[[tuple[int, ...]], Hashable],
    moves: Sequence[tuple[str, Perm]],
    max_depth: int | None = None,
) -> dict[Hashable, int]:
    """Backwards BFS in a coordinate (pattern-database) space.

    ``coord`` must be a well-defined projection: if two full states share a
    coordinate, every move must take them to states that again share one.
    """
    start = coord(puz.solved)
    seen: dict[Hashable, int] = {start: 0}
    frontier = [puz.solved]
    d = 0
    while frontier and (max_depth is None or d < max_depth):
        d += 1
        nxt = []
        for s in frontier:
            for _, p in moves:
                t = puz.apply(s, p)
                c = coord(t)
                if c not in seen:
                    seen[c] = d
                    nxt.append(t)
        frontier = nxt
    return seen


# --------------------------------------------------------------------------
# IDA*
# --------------------------------------------------------------------------


def ida_star(
    start,
    is_goal: Callable[[object], bool],
    moves: Sequence[tuple[str, Perm]],
    apply_move: Callable[[object, Perm], object],
    heuristic: Callable[[object], int],
    max_depth: int = 30,
    prune_pairs: Callable[[str, str], bool] | None = None,
) -> list[str] | None:
    """Iterative-deepening A*.  Returns a token list, or None if not found.

    ``prune_pairs(prev_token, next_token)`` returns True when the pair should
    be skipped (e.g. two turns of the same face in a row).
    """
    if prune_pairs is None:

        def prune_pairs(a: str, b: str) -> bool:
            return base_of(a) == base_of(b)

    path: list[str] = []

    def search(state, g: int, bound: int):
        f = g + heuristic(state)
        if f > bound:
            return f
        if is_goal(state):
            return "FOUND"
        best = float("inf")
        for tok, p in moves:
            if path and prune_pairs(path[-1], tok):
                continue
            path.append(tok)
            r = search(apply_move(state, p), g + 1, bound)
            if r == "FOUND":
                return r
            best = min(best, r)
            path.pop()
        return best

    bound = heuristic(start)
    while bound <= max_depth:
        r = search(start, 0, bound)
        if r == "FOUND":
            return list(path)
        if r == float("inf"):
            return None
        bound = r
    return None
