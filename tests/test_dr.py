"""Tests for Domino Reduction.

This module shipped once as an untested draft that never completed a run. The
checks here pin the two things that matter: the coordinates are well defined
(a coordinate whose move table depends on which representative you picked is
silently wrong everywhere it is used), and the joint search is exact.
"""

from __future__ import annotations

import random

import pytest

from twistlab.fmc.dr import (ALL_MOVES, DR_KEEPING, EO_KEEPING, PIECES,
                             dr_coord, dr_lower_phase, dr_phase, eo_coord,
                             eo_phase, verify_tables)
from twistlab.fmc.search import (analyse, greedy_optimum, joint_optimum,
                                 random_state)


@pytest.fixture(scope="module")
def phases():
    return eo_phase(), dr_phase(), dr_lower_phase()


def test_eo_depth_matches_thistlethwaite(phases):
    """G0 -> G1 is at most 7 moves, a published value we did not choose."""
    eo, _, _ = phases
    assert eo.dist.max() == 7
    assert eo.size == 2048


def test_dr_coordinate_size(phases):
    _, dr, _ = phases
    assert dr.size == 2187 * 495 == 1_082_565


def test_dr_keeping_is_the_domino_group():
    assert set(DR_KEEPING) == {"U", "U2", "U'", "D", "D2", "D'",
                               "L2", "R2", "F2", "B2"}


def test_coordinates_are_well_defined(phases):
    """A move's effect on a coordinate must not depend on the representative.

    verify_tables raises on any disagreement and returns the number of checks
    it managed to perform, so a healthy result is a large number, not zero.
    """
    eo, dr, _ = phases
    assert verify_tables(eo, eo_coord, trials=800) > 20
    assert verify_tables(dr, dr_coord, trials=1500) > 20


def test_lower_bound_is_admissible(phases):
    """The full-move-set DR table must never exceed the EO-keeping one.

    If it did, IDA* would prune real solutions and report a too-large joint
    optimum -- silently, since the output would still look plausible.
    """
    _, dr, low = phases
    assert (low.dist <= dr.dist).all()


def test_joint_solutions_reach_the_dr_state(phases):
    eo, dr, low = phases
    goal = dr_coord(PIECES.solved)
    rng = random.Random(1)
    for _ in range(6):
        st = random_state(rng)
        n, seq = joint_optimum(st, eo, dr, low)
        assert n is not None and len(seq) == n
        cur = st
        for m in seq:
            cur = PIECES.do(m, cur)
        assert eo_coord(cur) == 0 and dr_coord(cur) == goal


def test_joint_never_worse_than_greedy(phases):
    """Greedy is one strategy available to the joint search, so it bounds it."""
    eo, dr, low = phases
    rng = random.Random(2)
    for _ in range(6):
        st = random_state(rng)
        g = greedy_optimum(st, eo, dr)
        j, _ = joint_optimum(st, eo, dr, low)
        assert j <= g


def test_solved_state_needs_no_moves(phases):
    eo, dr, low = phases
    n, seq = joint_optimum(PIECES.solved, eo, dr, low)
    assert n == 0 and seq == []


@pytest.mark.slow
def test_shortest_eo_is_usually_suboptimal(phases):
    """The finding: optimising EO alone loses moves most of the time.

    Regression against the earlier brute-force version, which capped itself at
    200,000 routes and so under-reported this gap on deep states.
    """
    eo, dr, _ = phases
    rng = random.Random(0)
    gaps = []
    for _ in range(12):
        r = analyse(random_state(rng), eo=eo, dr=dr)
        if r:
            gaps.append(r["gap"])
    assert sum(g > 0 for g in gaps) > len(gaps) // 2
    assert max(gaps) >= 2
