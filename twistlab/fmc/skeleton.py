"""Skeletons, NISS, and what a partial solution leaves behind.

A skeleton is a partial solution that leaves a small number of pieces
unsolved -- typically a 3-cycle -- to be fixed by inserting an algorithm
somewhere inside it. Getting the algebra right is the whole game, so it is
derived here rather than asserted, and the tests check it against the cube.

NISS
----
Competitors switch between the scramble and its inverse mid-solve. If ``N``
are the moves done on the normal scramble and ``I`` the moves done on the
inverse, the combined solution is

    W = N + invert(I)

Derivation: after ``N`` the state is ``S·N``, so the inverse scramble facing
the solver is ``(S·N)^-1``. Solving it with ``I`` means ``(S·N)^-1 · I = e``,
so ``I = S·N`` and ``invert(I) = N^-1·S^-1``. Then
``S·(N + invert(I)) = S·N·N^-1·S^-1 = e``.

Insertions
----------
Insert ``A`` at slot ``i`` of ``W``. Writing ``P = S·W[:i]`` and ``Q = W[i:]``,
the spliced solution works exactly when ``P·A·Q = e``, so

    A = (Q·P)^-1 = Q · X^-1 · Q^-1        where X = S·W is the leftover

That last form is what makes the search tractable: the required insertion at
every slot is a *conjugate* of the leftover, so if the leftover is a 3-cycle
then so is every candidate, and one database of 3-cycles serves all slots.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from twistlab.core import compose, get_puzzle, inverse as perm_inverse
from twistlab.core.pieces import decompose

from .moves import cancel, invert, length, parse, to_str

PUZZLE = get_puzzle("3x3")
PIECES = decompose(PUZZLE)

CORNERS = [i for i, g in enumerate(PIECES.slots) if len(g) == 3]
EDGES = [i for i, g in enumerate(PIECES.slots) if len(g) == 2]


def perm_of(moves) -> tuple[int, ...]:
    if isinstance(moves, list):
        moves = to_str(moves)
    return PUZZLE.parse(moves) if moves.strip() else tuple(
        range(PUZZLE.n_stickers))


@dataclass
class Leftover:
    """What a skeleton leaves unsolved, described in piece terms."""

    corner_slots: list[int] = field(default_factory=list)
    edge_slots: list[int] = field(default_factory=list)
    corner_twists: int = 0
    edge_flips: int = 0

    @property
    def n_corners(self) -> int:
        return len(self.corner_slots)

    @property
    def n_edges(self) -> int:
        return len(self.edge_slots)

    @property
    def solved(self) -> bool:
        return not self.corner_slots and not self.edge_slots

    def describe(self) -> str:
        if self.solved:
            return "solved"
        bits = []
        if self.corner_slots:
            bits.append(f"{self.n_corners} corners")
        if self.edge_slots:
            bits.append(f"{self.n_edges} edges")
        return " + ".join(bits)


def classify(state) -> Leftover:
    """Which pieces are out of place, from a sticker-colour state."""
    lo = Leftover()
    solved = PUZZLE.solved
    for slot in CORNERS:
        idx = PIECES.slots[slot]
        if any(state[s] != solved[s] for s in idx):
            lo.corner_slots.append(slot)
    for slot in EDGES:
        idx = PIECES.slots[slot]
        if any(state[s] != solved[s] for s in idx):
            lo.edge_slots.append(slot)
    return lo


def is_pure_cycle(state, kind: str, n: int = 3) -> bool:
    """A pure n-cycle of one piece type, everything else untouched."""
    lo = classify(state)
    if kind == "corner":
        return lo.n_corners == n and lo.n_edges == 0
    return lo.n_edges == n and lo.n_corners == 0


@dataclass
class Skeleton:
    """A scramble plus a partial solution, possibly built with NISS."""

    scramble: str
    normal: str = ""
    inverse: str = ""

    @property
    def solution(self) -> list[tuple[str, int]]:
        return cancel(parse(self.normal) + invert(parse(self.inverse)))

    @property
    def solution_str(self) -> str:
        return to_str(self.solution)

    def __len__(self) -> int:
        return len(self.solution)

    def state(self):
        """Cube state after scramble + skeleton."""
        return PUZZLE.do(to_str(cancel(parse(self.scramble) + self.solution)))

    def leftover(self) -> Leftover:
        return classify(self.state())

    def is_solved(self) -> bool:
        return PUZZLE.is_solved(self.state())

    def slots(self) -> int:
        """Number of insertion points: before, between and after each move."""
        return len(self.solution) + 1

    def required_insertion(self, slot: int) -> tuple[int, ...]:
        """The permutation an insertion at ``slot`` must realise.

        ``A = Q · X^-1 · Q^-1`` with ``Q = W[slot:]`` and ``X`` the leftover,
        so every slot asks for a conjugate of the same cycle.
        """
        sol = self.solution
        suffix = to_str(sol[slot:])
        q = perm_of(suffix)
        x = perm_of(to_str(cancel(parse(self.scramble) + sol)))
        return compose(compose(q, perm_inverse(x)), perm_inverse(q))
