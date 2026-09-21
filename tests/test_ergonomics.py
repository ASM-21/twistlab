"""Tests for the ergonomic cost model.

The model is uncalibrated, so no test asserts a predicted time. What is
testable is qualitative agreement with things the speedsolving community
already knows, plus the structural properties of the shortest-path
formulation.
"""

from __future__ import annotations

import pytest

from twistlab.ergonomics.model import DEFAULT, Params, cost, execute, parse

SEXY = "R U R' U'"
SUNE = "R U R' U R U2 R'"
TPERM = "R U R' U' R' F R2 U' R' U' R U R' F'"


def test_parse_handles_all_suffixes():
    assert parse("R U2 R' F") == [("R", 1), ("U", 2), ("R", 3), ("F", 1)]


def test_two_gen_algs_need_no_regrip():
    """<R,U> is the ergonomic ideal precisely because the grip never changes."""
    for alg in (SEXY, SUNE, "R U R2 U' R' U' R U R' U R"):
        assert execute(alg).regrips == 0


def test_d_moves_are_slower_than_u_moves():
    """R D R' D' is a known-awkward mirror of the sexy move."""
    assert cost("R D R' D'") > cost(SEXY)


def test_b_moves_cost_more_than_the_f_mirror():
    assert cost("R B R' B'") > cost("R F R' F'")


def test_b_face_forces_a_regrip():
    """No grip turns B cheaply, so the model must pay for access."""
    assert execute("R B R'").regrips >= 1
    assert execute("R F R'").regrips == 0


def test_half_turn_beats_two_quarter_turns():
    """Otherwise move-optimal algorithms full of half turns would be unfairly
    penalised, and the model has to be able to say they are fine."""
    assert cost("R2") < 2 * cost("R")


def test_alternating_hands_beats_repeating_one():
    """Same-hand consecutive moves pay a finger reset; alternating does not."""
    assert cost("R U R U") < cost("R F R F")


def test_cost_is_monotone_in_length():
    base = cost("R U R'")
    assert cost("R U R' U") > base


def test_sexy_move_is_among_the_fastest_per_move():
    """A model that does not rate the sexy move highly is simply wrong."""
    candidates = {
        SEXY: execute(SEXY),
        "R D R' D'": execute("R D R' D'"),
        "R B R' B'": execute("R B R' B'"),
        "F D F' D'": execute("F D F' D'"),
    }
    tps = {k: v.tps for k, v in candidates.items()}
    assert max(tps, key=tps.get) == SEXY


def test_known_fast_algs_outrank_known_slow_ones():
    fast = [SEXY, SUNE, "R U2 R' U' R U' R'"]
    slow = ["R' F R' B2 R F' R' B2 R2", "R B' R F2 R' B R F2 R2"]
    assert min(execute(a).tps for a in fast) > max(execute(a).tps for a in slow)


def test_tperm_is_plausibly_timed():
    """Not calibration, just a floor and ceiling no sane model should exit.

    Fast humans execute the T-perm in roughly one second; anything under half a
    second or over four means the parameters are nonsense.
    """
    assert 0.5 < cost(TPERM) < 4.0


def test_perturbing_parameters_does_not_break_ordering_of_extremes():
    """The clear cases must stay clear across the sweep in robustness.py."""
    import random

    from twistlab.ergonomics.robustness import sample_params

    rng = random.Random(0)
    for _ in range(50):
        p = sample_params(rng, 0.5)
        assert cost(SEXY, p) < cost("R D R' D'", p)


def test_impossible_parameters_do_not_crash():
    p = Params(regrip=1e6)
    e = execute("R B R' B'", p)
    assert e.seconds > cost("R B R' B'", DEFAULT)


@pytest.mark.slow
def test_no_move_count_win_is_a_robust_time_win():
    """The headline finding: algdb's shorter algorithms do not execute faster.

    Skipped when the algorithm database has not been built.
    """
    from twistlab.ergonomics.robustness import sweep

    rows = sweep(n=120, seed=1)
    if not rows:
        pytest.skip("algdb database not built")
    robust_wins = [r for r in rows if r["verdict"] == "optimal faster"]
    assert not robust_wins, robust_wins
