"""Colour-masked puzzles, and whether their state graphs are vertex-transitive.

Why this exists
---------------
The "demigod number" method (Merino & Subercaseaux, FUN 2026) bounds a graph's
diameter by twice its mean distance. That inequality holds for *vertex-
transitive* graphs, and their Lemma 9 supplies vertex-transitivity via "every
Cayley graph is vertex-transitive".

That step is only available when the puzzle's state graph *is* a Cayley graph,
which requires every piece to be distinguishable. It holds for the 3x3x3. It
does not obviously hold for the 4x4x4, whose four same-coloured centres per
face are interchangeable: there, states are cosets of the colour-preserving
subgroup H, and the graph is a Schreier coset graph. Right multiplication
gives graph automorphisms only when H is normal.

This module builds small puzzles that have the same defect (by merging face
colours until pieces become interchangeable) and tests vertex-transitivity
directly, so the question is settled by computation rather than by assumption.

The test used is a necessary condition: in a vertex-transitive graph every
vertex has an identical distance profile (the count of vertices at each
distance). One differing profile disproves vertex-transitivity outright.
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence

from twistlab.core import PermutationPuzzle, compose, inverse
from twistlab.core.puzzle import Perm


@dataclass
class MaskedPuzzle:
    """A puzzle whose visible state merges some face colours together.

    ``mask[f]`` is the visible colour shown by face ``f``. Merging colours
    makes distinct pieces look identical, which is exactly the situation the
    4x4x4 centres create.
    """

    puz: PermutationPuzzle
    mask: tuple[int, ...]
    move_names: tuple[str, ...]

    @property
    def solved(self) -> tuple[int, ...]:
        return tuple(self.mask[s.face] for s in self.puz.stickers)

    def state_of(self, full: Sequence[int]) -> tuple[int, ...]:
        return tuple(self.mask[c] for c in full)

    def moves(self) -> list[Perm]:
        return [self.puz.moves[m] for m in self.move_names]

    def all_turns(self) -> list[Perm]:
        """Every non-identity power of each base move."""
        from twistlab.core import order, power

        out = []
        for m in self.move_names:
            p = self.puz.moves[m]
            for k in range(1, order(p)):
                out.append(power(p, k))
        return out


def apply_perm(state: Sequence[int], perm: Perm) -> tuple[int, ...]:
    out = [0] * len(state)
    for i, d in enumerate(perm):
        out[d] = state[i]
    return tuple(out)


def bfs_profile(start: tuple[int, ...], turns: Sequence[Perm]) -> Counter:
    """Distance profile: how many states sit at each distance from ``start``."""
    dist = {start: 0}
    frontier = [start]
    d = 0
    prof = Counter({0: 1})
    while frontier:
        d += 1
        nxt = []
        for s in frontier:
            for p in turns:
                t = apply_perm(s, p)
                if t not in dist:
                    dist[t] = d
                    nxt.append(t)
        if nxt:
            prof[d] = len(nxt)
        frontier = nxt
    return prof


def random_state(
    mp: MaskedPuzzle, rng: random.Random, walk: int = 60
) -> tuple[int, ...]:
    turns = mp.all_turns()
    s = mp.solved
    for _ in range(walk):
        s = apply_perm(s, rng.choice(turns))
    return s


def vertex_transitivity_report(
    mp: MaskedPuzzle, samples: int = 12, seed: int = 0
) -> dict:
    """Compare distance profiles from the solved state and random states.

    Returns the profiles and a verdict. Differing profiles are a proof of
    non-vertex-transitivity; identical profiles are evidence for it, not a
    proof.
    """
    rng = random.Random(seed)
    turns = mp.all_turns()
    base = bfs_profile(mp.solved, turns)
    n_states = sum(base.values())

    profiles = [("solved", base)]
    for i in range(samples):
        s = random_state(mp, rng)
        profiles.append((f"random{i}", bfs_profile(s, turns)))

    distinct = {tuple(sorted(p.items())) for _, p in profiles}
    return {
        "n_states": n_states,
        "eccentricity": {name: max(p) for name, p in profiles},
        "distinct_profiles": len(distinct),
        "vertex_transitive": len(distinct) == 1,
        "profiles": profiles,
    }


# --------------------------------------------------------------------------
# is the colour-preserving subgroup normal?
# --------------------------------------------------------------------------


def colour_stabilizer_is_normal(
    puz: PermutationPuzzle,
    mask: Sequence[int],
    move_names: Sequence[str],
    trials: int = 400,
    seed: int = 0,
) -> tuple[bool, str | None]:
    """Test whether H = {g : g preserves the visible colouring} is normal.

    Searches for a witness g, h with h in H but g h g^-1 not in H. If H is not
    normal, right multiplication does not descend to the coset graph, so
    vertex-transitivity cannot be inherited from the Cayley graph.
    """
    from twistlab.core import order, power

    rng = random.Random(seed)
    solved = tuple(mask[s.face] for s in puz.stickers)
    turns = []
    for m in move_names:
        p = puz.moves[m]
        for k in range(1, order(p)):
            turns.append(power(p, k))

    def in_H(g: Perm) -> bool:
        return apply_perm(solved, g) == solved

    # collect a few non-trivial elements of H by random search
    ident = tuple(range(puz.n_stickers))
    found: list[Perm] = []
    g = ident
    for _ in range(200_000):
        g = compose(g, rng.choice(turns))
        if g != ident and in_H(g):
            found.append(g)
            if len(found) >= 8:
                break
    if not found:
        return True, "no non-trivial colour-preserving element found"

    for _ in range(trials):
        x = ident
        for _ in range(rng.randint(1, 12)):
            x = compose(x, rng.choice(turns))
        h = rng.choice(found)
        conj = compose(compose(inverse(x), h), x)
        if not in_H(conj):
            return False, "found g, h with h in H but g h g^-1 outside H"
    return True, None
