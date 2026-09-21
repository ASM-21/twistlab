"""Exact uniform sampling of puzzle states.

The demigod pipeline needs states drawn uniformly from the reachable set. The
brief proposed long random walks with a mixing check; that is both harder and
worse. Every puzzle here has its reachable set characterized by permutation
parity and orientation-sum constraints, so a uniform state can be *constructed*
in one shot with no mixing argument at all.

The direction of the error matters. An unmixed random walk stays biased toward
the solved state, which pulls the sample mean of solve lengths *down*, which
pulls the bound down. That is the unsafe direction: it would make the bound
look tighter than it is. Direct construction removes the failure mode instead
of bounding it.

Each sampler is validated in ``tests/test_sampler.py`` two ways on puzzles we
can enumerate: every sampled state must lie in the enumerated reachable set,
and the empirical distribution over BFS levels must match the exact one.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from twistlab.core import PermutationPuzzle, get_puzzle
from twistlab.core.pieces import Pieces, decompose


def random_permutation(n: int, rng: random.Random, even_only: bool) -> list[int]:
    p = list(range(n))
    rng.shuffle(p)
    if even_only and _parity(p):
        p[0], p[1] = p[1], p[0]
    return p


def _parity(p: list[int]) -> int:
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


def random_orientations(n: int, mod: int, rng: random.Random,
                        sum_zero: bool) -> list[int]:
    o = [rng.randrange(mod) for _ in range(n)]
    if sum_zero:
        o[-1] = (-sum(o[:-1])) % mod
    return o


@dataclass
class PuzzleSpec:
    """How to build a uniform state for one puzzle.

    ``groups`` maps a label to (slot list, orientation modulus, even-only
    permutation, orientation-sum-zero). Slots not mentioned stay solved.
    """

    puzzle: str
    groups: dict
    locked: list = None  # (slot, source_slot): orientation copies source

    def __post_init__(self):
        if self.locked is None:
            self.locked = []


def _slots_by_size(pc: Pieces, size: int) -> list[int]:
    return [i for i, g in enumerate(pc.slots) if len(g) == size]


def megaminx_spec(pc: Pieces) -> PuzzleSpec:
    """30 edges, 20 corners, 12 fixed centres.

    |G| = 30! * 20! * 2^29 * 3^19 / 4, which our own group-order computation
    confirms. The /4 is the two parity constraints: corner and edge
    permutations are each even.
    """
    return PuzzleSpec(
        "megaminx",
        {
            "corners": (_slots_by_size(pc, 3), 3, True, True),
            "edges": (_slots_by_size(pc, 2), 2, True, True),
        },
    )


def pyraminx_spec(pc: Pieces, moved_slots: set[int]) -> PuzzleSpec:
    """Ignoring tips: 4 axials twist in place, 6 edges permute evenly.

    933,120 = 3^4 * (6!/2) * 2^5.

    The subtlety is the tips. A vertex-layer turn rotates the tip along with
    its axial, so with no tip moves in the generator set the two are locked
    together: 3^4 free twists, not 3^8. Sampling them independently produces
    states that are not reachable at all -- 99% of them, as the membership
    test in tests/test_sampler.py shows if the lock is removed.
    """
    anchors = {i: pc.puz.stickers[pc.slots[i][0]].anchor
               for i in _slots_by_size(pc, 3)}
    axials = [i for i, a in anchors.items() if a[0] == "axial" and i in moved_slots]
    tips = {a[1]: i for i, a in anchors.items() if a[0] == "tip"}
    locked = [(tips[anchors[i][1]], i) for i in axials if anchors[i][1] in tips]
    edges = [i for i in _slots_by_size(pc, 2) if i in moved_slots]
    return PuzzleSpec(
        "pyraminx",
        {
            "axials": (axials, 3, None, False),   # None = no permutation
            "edges": (edges, 2, True, True),
        },
        locked=locked,
    )


def cube2_spec(pc: Pieces, moved_slots: set[int]) -> PuzzleSpec:
    """2x2x2 with one corner held fixed: 7 corners, 3^6 twists.

    3,674,160 = 7! * 3^6.  All permutations of the seven mobile corners are
    reachable, so no parity constraint.
    """
    corners = [i for i in _slots_by_size(pc, 3) if i in moved_slots]
    return PuzzleSpec("2x2", {"corners": (corners, 3, False, True)})


def moved_slots(pc: Pieces, bases: list[str]) -> set[int]:
    """Slots actually affected by the chosen generators.

    A slot counts as affected if a move changes its occupant OR twists the
    piece in place. The Pyraminx axials are the reason for the second half:
    they never change position, so a position-only test drops them and the
    sampler silently loses a factor of 3^4.
    """
    out: set[int] = set()
    for b in bases:
        for src, (dst, shift) in enumerate(pc.moves[b]):
            if dst != src or shift:
                out.add(src)
                out.add(dst)
    return out


def sample_state(pc: Pieces, spec: PuzzleSpec, rng: random.Random):
    """Draw one uniform piece-level state."""
    state = list(pc.solved)
    for _, (slots, mod, even, sum_zero) in spec.groups.items():
        if not slots:
            continue
        n = len(slots)
        if even is None:
            perm = list(range(n))
        else:
            perm = random_permutation(n, rng, even_only=even)
        ori = random_orientations(n, mod, rng, sum_zero=sum_zero)
        for k, slot in enumerate(slots):
            state[slot] = (slots[perm[k]], ori[k])
    for slot, src in spec.locked:
        pid, _ = state[slot]
        state[slot] = (pid, state[src][1] % len(pc.slots[slot]))
    return tuple(state)


def spec_state_count(pc: Pieces, spec: PuzzleSpec) -> int:
    """State count implied by a spec.

    Checking this against the puzzle's known order validates a sampler
    without enumerating anything, which is the only option for the Megaminx
    at 1.007e68 states. A spec that is off by a parity or orientation
    constraint shows up here as a factor of 2, 3 or 4.
    """
    total = 1
    for _, (slots, mod, even, sum_zero) in spec.groups.items():
        n = len(slots)
        if not n:
            continue
        if even is not None:
            perms = math.factorial(n)
            if even:
                perms //= 2
            total *= perms
        total *= mod ** (n - 1) if sum_zero else mod ** n
    return total


def sampler_for(name: str, bases: list[str]):
    """Return (pieces, spec, sample_fn) for a supported puzzle."""
    puz = get_puzzle(name)
    pc = decompose(puz)
    ms = moved_slots(pc, bases)
    if name == "megaminx":
        spec = megaminx_spec(pc)
    elif name == "pyraminx":
        spec = pyraminx_spec(pc, ms)
    elif name == "2x2":
        spec = cube2_spec(pc, ms)
    else:
        raise KeyError(f"no uniform sampler defined for {name!r}")

    def draw(rng: random.Random):
        return pc.to_stickers(sample_state(pc, spec, rng))

    return pc, spec, draw


def spec_state_count(pc: Pieces, spec: PuzzleSpec) -> int:
    """Number of distinct states the spec can generate.

    Compared against the group order from Schreier-Sims, this is the check
    that a constraint has not been dropped or invented. It is also the only
    validation available on the Megaminx, where the state set cannot be
    enumerated: the spec yields 30!*20!*2^29*3^19/4, matching |G| exactly.
    """
    import math as _math

    total = 1
    for _, (slots, mod, even, sum_zero) in spec.groups.items():
        n = len(slots)
        if even is not None:
            total *= _math.factorial(n) // (2 if even else 1)
        total *= mod ** (n - 1) if sum_zero else mod**n
    return total
