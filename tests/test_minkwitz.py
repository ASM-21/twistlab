"""Tests for the Minkwitz stabilizer-chain solver.

The load-bearing checks are that the chain is genuinely complete (transversal
sizes multiply to |G|, verified independently by Schreier-Sims), that every
solution actually solves, and that the proven bound never dips below a known
true diameter.
"""

from __future__ import annotations

import pathlib
import random

import pytest

from twistlab.core import get_puzzle, puzzle_order
from twistlab.solvers.minkwitz.run import build

CASES = [
    ("pyraminx", ["U", "L", "R", "B"], 11),
    ("2x2", ["U", "R", "F"], 11),
]


@pytest.fixture(scope="module")
def pyraminx_chain():
    return build("pyraminx", ["U", "L", "R", "B"], rounds=20, verbose=False)


def test_chain_is_complete(pyraminx_chain):
    """Transversal sizes must multiply to the true group order."""
    expected = puzzle_order(get_puzzle("pyraminx"), ["U", "L", "R", "B"])
    assert pyraminx_chain.order() == expected
    assert pyraminx_chain.is_complete(expected)


def test_every_solution_actually_solves(pyraminx_chain):
    c = pyraminx_chain
    puz = c.puz
    rng = random.Random(3)
    for _ in range(150):
        st, seq = puz.random_walk(30, rng, ["U", "L", "R", "B"])
        w = c.solve_perm(puz.parse(seq))
        assert w is not None
        assert puz.is_solved(puz.apply(st, puz.parse(c.tokens(w))))


def test_bound_is_sound(pyraminx_chain):
    """A proven upper bound must not fall below the true diameter of 11."""
    assert pyraminx_chain.worst_case() >= 11


def test_no_solution_exceeds_the_proven_bound(pyraminx_chain):
    c = pyraminx_chain
    puz = c.puz
    rng = random.Random(5)
    bound = c.worst_case()
    for _ in range(200):
        _, seq = puz.random_walk(30, rng, ["U", "L", "R", "B"])
        w = c.solve_perm(puz.parse(seq))
        assert len(w) <= bound, (len(w), bound)


def test_word_length_cap_is_enforced_during_sifting():
    """Regression: the cap was checked only on entry, so sifted words grew
    without limit (tens of thousands of generators) and blew up memory."""
    c = build("pyraminx", ["U", "L", "R", "B"], rounds=6, store_cap=40,
              verbose=False)
    longest = max(len(w) for lvl in c.nu for _, w in lvl.values())
    assert longest <= 40


@pytest.mark.slow
@pytest.mark.parametrize("name,bases,true_d", CASES)
def test_complete_and_sound_across_puzzles(name, bases, true_d):
    c = build(name, bases, rounds=20, verbose=False)
    assert c.is_complete(puzzle_order(get_puzzle(name), bases))
    assert c.worst_case() >= true_d


@pytest.mark.slow
def test_megaminx_chain_completes():
    """The headline result: a complete chain, hence a valid diameter bound."""
    puz = get_puzzle("megaminx")
    c = build("megaminx", list(puz.face_names), rounds=25, verbose=False)
    assert c.is_complete(puzzle_order(puz, puz.face_names))
    assert c.worst_case() > 0
    rng = random.Random(0)
    for _ in range(20):
        st, seq = puz.random_walk(60, rng, puz.face_names)
        w = c.solve_perm(puz.parse(seq))
        assert w is not None
        assert puz.is_solved(puz.apply(st, puz.parse(c.tokens(w))))


# ------------------------------------------------- shipped Megaminx result


CHECKPOINT = pathlib.Path(__file__).resolve().parents[1] / (
    "twistlab/solvers/minkwitz/megaminx_chain.json")


@pytest.mark.skipif(not CHECKPOINT.exists(), reason="checkpoint not shipped")
def test_shipped_megaminx_bound_is_valid():
    """The published 660 must be reproducible from the shipped chain.

    load_chain recomputes every permutation from its stored word and checks it
    lands on the coset it claims, so this also verifies the file itself.
    """
    from twistlab.solvers.minkwitz.chain import build_generators, load_chain

    puz = get_puzzle("megaminx")
    gens = build_generators(puz, list(puz.face_names))
    c = load_chain(str(CHECKPOINT), puz, gens)
    assert c.order() == puzzle_order(puz, list(puz.face_names))
    assert c.worst_case() <= 660

    rng = random.Random(11)
    for _ in range(25):
        st, seq = puz.random_walk(80, rng, puz.face_names)
        w = c.solve_perm(puz.parse(seq))
        assert w is not None
        assert puz.is_solved(puz.apply(st, puz.parse(c.tokens(w))))
        assert len(w) <= c.worst_case()


def test_simplify_preserves_the_permutation():
    """Regression: word simplification must not change what the word does."""
    from twistlab.solvers.minkwitz.chain import (build_generators, commute_table,
                                        merge_index, simplify, word_perm)

    puz = get_puzzle("megaminx")
    gens = build_generators(puz, list(puz.face_names))
    midx, comm = merge_index(gens), commute_table(gens)
    rng = random.Random(4)
    for _ in range(25):
        w = tuple(rng.randrange(len(gens)) for _ in range(120))
        target = word_perm(w, gens, puz.n_stickers)
        for simplified in (simplify(w, gens, midx),
                           simplify(w, gens, midx, comm)):
            assert word_perm(simplified, gens, puz.n_stickers) == target
            assert len(simplified) <= len(w)


def test_commuting_simplify_beats_adjacent_only():
    """Sliding past commuting faces should find reductions adjacency misses."""
    from twistlab.solvers.minkwitz.chain import (build_generators, commute_table,
                                        merge_index, simplify)

    puz = get_puzzle("megaminx")
    gens = build_generators(puz, list(puz.face_names))
    midx, comm = merge_index(gens), commute_table(gens)
    rng = random.Random(6)
    total_adj = total_comm = 0
    for _ in range(20):
        w = tuple(rng.randrange(len(gens)) for _ in range(200))
        total_adj += len(simplify(w, gens, midx))
        total_comm += len(simplify(w, gens, midx, comm))
    assert total_comm < total_adj
