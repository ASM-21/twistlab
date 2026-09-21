"""Tests for the demigod estimator and the vertex-transitivity check.

This module came from a parallel work session and had no tests. The two claims
worth pinning are that the Hoeffding bound is sound (it must never fall below
the truth on a puzzle where the truth is known) and that the vertex-transitivity
check actually detects the failure it was written to detect -- that check is the
reason project #1 was dropped, so a false positive there would have been costly.
"""

from __future__ import annotations

import pytest

from twistlab.core import get_puzzle
from twistlab.solvers.demigod_bound.estimator import (bound_from_lengths, exact_mean,
                                             hoeffding_mean_bound)
from twistlab.solvers.demigod_bound.vertex_transitivity import (
    MaskedPuzzle, colour_stabilizer_is_normal, vertex_transitivity_report)


def test_hoeffding_pad_shrinks_with_more_samples():
    a = hoeffding_mean_bound(10.0, s=1_000, C=100.0, delta=1e-6)
    b = hoeffding_mean_bound(10.0, s=100_000, C=100.0, delta=1e-6)
    assert a > b > 10.0


def test_bound_is_sound_on_a_known_puzzle():
    """Pyraminx: true diameter 11, true mean 7.7955.

    The returned bound must not fall below 11, or the method is unsound.
    """
    lengths = [7] * 500 + [8] * 500
    b = bound_from_lengths(lengths, C=21.0)
    assert b.mean_solve_length == pytest.approx(7.5, abs=0.01)
    assert b.diameter_upper >= 11


def test_exact_mean_excludes_the_solved_state():
    # one solved state, three at distance 2 -> mean over non-solved is 2.0
    assert exact_mean({0: 1, 2: 3}) == pytest.approx(2.0)


@pytest.mark.slow
def test_masked_puzzle_is_not_vertex_transitive():
    """The finding that killed project #1.

    Merging opposite face colours on a 2x2x2 manufactures the same defect the
    4x4x4 has (indistinguishable pieces). The resulting graph must come back
    NOT vertex-transitive, or the demigod inequality would have applied after
    all.
    """
    puz = get_puzzle("2x2")
    mask = (0, 1, 2, 0, 1, 2)          # U/D -> 0, R/L -> 1, F/B -> 2
    mp = MaskedPuzzle(puz, mask, ("U", "R", "F"))
    rep = vertex_transitivity_report(mp, samples=6)

    assert not rep["vertex_transitive"]
    assert rep["distinct_profiles"] > 1
    assert len(set(rep["eccentricity"].values())) > 1

    ok, _ = colour_stabilizer_is_normal(puz, mask, ("U", "R", "F"))
    assert not ok, "colour stabilizer must be non-normal for the finding to hold"
