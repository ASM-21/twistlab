"""Tests for the coordinate BFS and the finding-6 structural checks.

The fast tests anchor the engine on groups whose answers are already pinned by
finding 1 and by published God's numbers. The slow tests rerun the three
large groups (about a minute each, ~300 MB of depth array) and recheck the
structural claims end to end.
"""

from __future__ import annotations

import json
import math
import pathlib

import pytest

from twistlab.core import get_puzzle
from twistlab.core.pieces import decompose, piece_kinds
from twistlab.solvers.diameter.coord import (_lehmer_rank, bfs_counts,
                                             build_space, summarize)
from twistlab.solvers.diameter.large import (cover_check, mean_all,
                                             product_check, product_prediction)

ROOT = pathlib.Path(__file__).resolve().parents[1]
DMU = {r["label"]: r for r in json.loads((ROOT / "results" / "dmu.json").read_text())["rows"]}


def _run(puzzle, bases, metric, kind=None):
    p = get_puzzle(puzzle)
    slots = piece_kinds(decompose(p))[kind] if kind else None
    space, _ = build_space(p, bases, metric, slots=slots)
    return bfs_counts(space)


def test_lehmer_rank_is_a_bijection():
    import itertools
    import numpy as np
    perms = np.array(list(itertools.permutations(range(5))))
    assert sorted(_lehmer_rank(perms).tolist()) == list(range(120))
    assert _lehmer_rank(perms).tolist() == list(range(120))  # lexicographic


@pytest.mark.parametrize("label,puzzle,bases,metric", [
    ("2x2x2 <U,R> HTM", "2x2", ["U", "R"], "half"),
    ("2x2x2 <U,R> QTM", "2x2", ["U", "R"], "quarter"),
    ("2x2x2 HTM", "2x2", ["U", "R", "F"], "half"),
    ("2x2x2 QTM", "2x2", ["U", "R", "F"], "quarter"),
    ("Pyraminx", "pyraminx", ["U", "L", "R", "B"], "half"),
    ("Pyraminx <U,L,R>", "pyraminx", ["U", "L", "R"], "half"),
])
def test_engine_reproduces_finding1_rows(label, puzzle, bases, metric):
    """Six rows computed by the independent sticker BFS, matched exactly."""
    s = summarize(_run(puzzle, bases, metric))
    row = DMU[label]
    assert (s["states"], s["D"]) == (row["states"], row["D"])
    assert round(s["mu"], 4) == row["mu"]


def test_published_anchors():
    """2x2x2 God's numbers 11 (HTM) and 14 (QTM), order 3,674,160."""
    assert summarize(_run("2x2", ["U", "R", "F"], "half"))["D"] == 11
    assert summarize(_run("2x2", ["U", "R", "F"], "quarter"))["D"] == 14


def test_corner_subgroup_of_3x3_is_the_2x2():
    """Restricting the 3x3x3 to its corners under <U,R,F> gives the 2x2x2."""
    c = _run("3x3", ["U", "R", "F"], "half", kind=3)
    assert c == _run("2x2", ["U", "R", "F"], "half")


def test_one_tip_product_matches_convolution():
    """A small instance of the product check that runs in the fast suite."""
    one = _run("pyraminx", ["U", "L", "R", "B", "u"], "half")
    base = _run("pyraminx", ["U", "L", "R", "B"], "half")
    pred = base
    import numpy as np
    pred = [int(x) for x in np.convolve(np.array(base, dtype=object),
                                        np.array([1, 2], dtype=object))]
    assert one == pred
    assert sum(one) == 3 * sum(base)


def test_product_prediction_is_additive():
    base = [1, 4, 3]
    pred = product_prediction(base, 2)
    assert sum(pred) == sum(base) * 9
    assert mean_all(pred) == pytest.approx(mean_all(base) + 2 * 2 / 3)


def test_checks_reject_wrong_inputs():
    """The structural checks must be able to fail."""
    base = [1, 8, 48, 288]
    assert not product_check(product_prediction(base, 4)[:-1] + [0], base)["exact_match"]
    shallow = cover_check([1, 30, 9], [1, 9, 30])
    assert shallow["mean_inequality_holds"] is False


def test_untracked_slot_is_rejected():
    p = get_puzzle("3x3")
    corners = piece_kinds(decompose(p))[3]
    with pytest.raises(ValueError):
        build_space(p, ["U", "R"], "half", slots=corners[:4])


def test_results_file_records_passing_checks():
    d = json.loads((ROOT / "results" / "dmu_large.json").read_text())
    assert d["product"]["exact_match"]
    assert all(r["order_matches_published"] for r in d["rows"])
    for k in ("cover_htm", "cover_qtm"):
        assert d[k]["D_inequality_holds"] and d[k]["mean_inequality_holds"]
        assert d[k]["index"] == 24 and d[k]["index_exact"]


# ------------------------------------------------------------------- slow


@pytest.mark.slow
def test_large_groups_end_to_end():
    from twistlab.solvers.diameter.large import build
    fresh = build(cache=False)
    stored = json.loads((ROOT / "results" / "dmu_large.json").read_text())
    for a, b in zip(fresh["rows"], stored["rows"]):
        assert a["counts"] == b["counts"]
    assert fresh["rows"][1]["states"] == math.factorial(8) * 3 ** 7
    assert fresh["product"]["exact_match"]
