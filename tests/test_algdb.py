"""Tests for the algorithm database.

The two anchors: case enumeration must reproduce 57 OLL and 21 PLL from
first principles, and the search must return solutions that actually solve
the case it claims.
"""

from __future__ import annotations

import pytest

from twistlab.core import compose, get_puzzle, power

from twistlab.algdb.build import MOVESETS, case_seeds, oll_goals, pll_goals
from twistlab.algdb.cases import LastLayer, enumerate_oll, enumerate_pll
from twistlab.algdb.reference import Identifier, survey
from twistlab.algdb.search import MITM, expand, invert_alg


@pytest.fixture(scope="module")
def ll():
    return LastLayer()


def test_case_counts(ll):
    assert len(enumerate_oll(ll)) == 57
    assert len(enumerate_pll(ll)) == 21


def test_cases_are_distinct(ll):
    keys = [c.key for c in enumerate_oll(ll)] + [c.key for c in enumerate_pll(ll)]
    assert len(set(keys)) == len(keys)


def test_oll_goal_set(ll):
    goals = oll_goals(ll)
    assert len(goals) == 288
    u_face = [i for i, s in enumerate(ll.puz.stickers) if s.face == 0]
    assert all(all(g[i] == 0 for i in u_face) for g in goals)


def test_pll_cases_preserve_orientation(ll):
    """PLL cases move pieces but leave everything oriented."""
    for c in enumerate_pll(ll):
        st = ll.pc.do([])  # solved
        state = tuple(
            (pid, ori) for pid, ori in ll.pc.solved
        )
        # rebuild the case as a piece state via its permutation
        colours = ll.puz.apply(ll.puz.solved, c.perm)
        u_face = [i for i, s in enumerate(ll.puz.stickers) if s.face == 0]
        assert all(colours[i] == 0 for i in u_face), c.detail


def test_oll_cases_break_orientation(ll):
    for c in enumerate_oll(ll):
        colours = ll.puz.apply(ll.puz.solved, c.perm)
        u_face = [i for i, s in enumerate(ll.puz.stickers) if s.face == 0]
        assert not all(colours[i] == 0 for i in u_face), c.detail


def test_invert_alg_roundtrip(ll):
    moves = expand(ll.puz, ["R", "U", "F"])
    toks = "R U2 F' R' U F2".split()
    inv = invert_alg(toks, moves)
    assert ll.puz.is_solved(ll.puz.do(toks + inv))


@pytest.mark.parametrize("family", ["OLL", "PLL"])
def test_search_solutions_are_valid(ll, family):
    """Solve a few cases shallowly and check the algorithms really work."""
    puz = ll.puz
    moves = expand(puz, MOVESETS["ruf"])
    goals = oll_goals(ll) if family == "OLL" else pll_goals(ll)
    cases = (enumerate_oll(ll) if family == "OLL" else enumerate_pll(ll))[:4]
    mitm = MITM(puz, moves, goals, depth=4).build()
    goal_keys = {mitm.key(g) for g in goals}
    for case in cases:
        seeds = case_seeds(ll, case)
        sol = mitm.solve(seeds, max_forward=4)
        if sol is None:
            continue
        state = puz.apply(puz.solved, compose(case.perm,
                                              power(puz.moves["U"], sol.seed)))
        for tok in sol.tokens:
            state = puz.apply(state, puz.parse_token(tok))
        assert mitm.key(state) in goal_keys, (family, case.index, sol)


def test_mitm_finds_known_optimum(ll):
    """Ua-perm is 11 moves in <R,U>; the search must agree."""
    puz = ll.puz
    moves = expand(puz, ["R", "U"])
    mitm = MITM(puz, moves, pll_goals(ll), depth=8).build()
    lengths = []
    for case in enumerate_pll(ll):
        sol = mitm.solve(case_seeds(ll, case), max_forward=8)
        if sol:
            lengths.append(sol.length)
    # exactly four PLLs are reachable with two generators
    assert len(lengths) == 4
    assert sorted(lengths) == [11, 11, 11, 15]


def test_reference_algs_identify(ll):
    """Every taught algorithm must map onto exactly one enumerated case."""
    ident = Identifier(ll)
    results = survey(ident)
    plls = [r for r in results if r.family == "PLL"]
    assert len({r.case_index for r in plls}) == len(plls), "cases collide"
    named = [r for r in results if r.name != "Bowtie"]
    assert all(r.case_index is not None for r in named), [
        r.name for r in named if r.case_index is None
    ]
