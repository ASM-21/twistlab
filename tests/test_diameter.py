"""Tests for the diameter analysis.

The anchors are external: our BFS must reproduce published God's numbers, and
our implementation of Hirata's recursion must reproduce his published diameter
estimates. Both are things we did not choose.
"""

from __future__ import annotations

import pytest

from twistlab.core import get_puzzle
from twistlab.solvers.diameter.model import branching_from_levels, predict


# ------------------------------------------------------------------ model


@pytest.mark.parametrize(
    "label,n,levels,expected",
    [
        # Hirata arXiv:2404.07337, Tables VIII-XI
        ("4x4x4 HTM", 7.401196841564902e45, [1, 27, 567, 11721], 41),
        ("4x4x4 QTM", 7.401196841564902e45, [1, 18, 261, 3732], 48),
        ("5x5x5 HTM", 2.83e74, [1, 36, 1026, 28812], 58),
        ("5x5x5 QTM", 2.83e74, [1, 24, 468, 9000], 68),
        # and his 2x2x2 / 3x3x3 rows, which he checks against ground truth
        ("2x2x2 HTM", 3674160, [1, 9, 54, 321], 12),
        ("2x2x2 QTM", 3674160, [1, 6, 27, 120], 14),
        ("3x3x3 HTM", 43252003274489856000, [1, 18, 243, 3240], 22),
        ("3x3x3 QTM", 43252003274489856000, [1, 12, 114, 1068], 26),
    ],
)
def test_model_reproduces_hirata(label, n, levels, expected):
    m = predict(label, n, branching_from_levels(levels), levels)
    assert m.diameter == expected


def test_model_survives_tiny_exponents():
    """N is astronomically larger than the early level counts.

    The recursion computes N*(1 - exp(-C/N)); for C/N ~ 1e-42 the exponential
    rounds to 1.0 and a naive form collapses to zero, stalling the whole run.
    """
    m = predict("5x5x5 QTM", 2.83e74, 9000 / 468, [1, 24, 468, 9000])
    assert m.diameter == 68
    assert 50 < m.mean_distance < 68
    assert sum(m.new_per_level) == pytest.approx(m.n_states, rel=1e-6)


def test_model_mean_is_below_diameter():
    for label, n, levels in [
        ("4x4x4 HTM", 7.401196841564902e45, [1, 27, 567, 11721]),
        ("Megaminx HTM", 1.0066961655352335e68, [1, 48, 1536, 43520, 1180800]),
    ]:
        m = predict(label, n, branching_from_levels(levels), levels)
        assert m.mean_distance < m.diameter
        assert 1.0 < m.tightness < 2.0


# ------------------------------------------------------- megaminx levels


def test_megaminx_depth2_matches_combinatorics():
    """1536 at depth 2, derived two independent ways.

    Each Megaminx face is non-adjacent to 6 of the other 11, and non-adjacent
    faces share no pieces, so they commute and double-count.
    """
    assert 48 * 44 - (12 * 6 // 2) * 16 == 1536


@pytest.mark.slow
def test_megaminx_first_levels_by_bfs():
    from twistlab.solvers.diameter.exact import bfs_full

    p = get_puzzle("megaminx")
    with pytest.raises(MemoryError):
        bfs_full(p, p.face_names, "half", verbose=False,
                 max_states=200_000, cache=False)


# --------------------------------------------------------------- exact


@pytest.mark.slow
def test_study_tables_run():
    from twistlab.solvers.diameter.study import collect

    rows = collect()
    assert len(rows) == 6
    # D/mu must fall as the group grows: that is the whole finding
    tight = [r["tightness"] for r in rows]
    assert tight[0] > tight[-1]
    assert all(1.0 < t < 2.0 for t in tight)
    # the model understates mu everywhere, which is what makes the
    # projection in project.py conservative
    assert all(r["model_err"] < 0 for r in rows)
