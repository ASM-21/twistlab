"""twistlab.core -- shared cube-state representations and move tables.

    from twistlab.core import get_puzzle
    c = get_puzzle("3x3")
    s = c.do("R U R' U'")
    c.is_solved(s)

Every puzzle is a :class:`PermutationPuzzle`: stickers + named permutations.
Puzzle definitions are derived from 3D geometry rather than hand-typed
cycles, and each one is validated against its published state count in
``tests/test_core.py``.
"""

from __future__ import annotations

from functools import lru_cache

from .cube_nxn import FACES, build_cube, facelet_index, pretty
from .group import KNOWN_ORDERS, group_order, puzzle_order
from .puzzle import (
    Perm,
    PermutationPuzzle,
    State,
    Sticker,
    compile_perm,
    compose,
    cycles,
    identity,
    inverse,
    order,
    power,
    support,
)
from .search import bfs, expand_moves, ida_star, pruning_table
from .twisty import build_megaminx, build_pyraminx, build_skewb

__all__ = [
    "PermutationPuzzle", "Sticker", "Perm", "State", "get_puzzle", "PUZZLES",
    "build_cube", "build_skewb", "build_pyraminx", "build_megaminx",
    "compose", "compile_perm", "inverse", "power", "order", "support", "cycles", "identity",
    "bfs", "ida_star", "pruning_table", "expand_moves",
    "group_order", "puzzle_order", "KNOWN_ORDERS",
    "pretty", "facelet_index", "FACES",
]

PUZZLES = {
    "2x2": lambda: build_cube(2),
    "3x3": lambda: build_cube(3),
    "4x4": lambda: build_cube(4),
    "5x5": lambda: build_cube(5),
    "6x6": lambda: build_cube(6),
    "7x7": lambda: build_cube(7),
    "skewb": build_skewb,
    "pyraminx": build_pyraminx,
    "megaminx": build_megaminx,
}


@lru_cache(maxsize=None)
def get_puzzle(name: str) -> PermutationPuzzle:
    """Build (and cache) a puzzle by name. Building is not cheap; reuse it."""
    key = name.lower().strip()
    if key not in PUZZLES:
        raise KeyError(f"unknown puzzle {name!r}; have {sorted(PUZZLES)}")
    return PUZZLES[key]()
