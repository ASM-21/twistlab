"""Tests for the FMC assistant.

The two things that must be exactly right are cancellation (which decides how
slots are ranked) and the insertion algebra (which decides whether the result
solves at all). Both are checked against the cube itself rather than against
expected strings.
"""

from __future__ import annotations

import random

import pytest

from twistlab.core import get_puzzle
from twistlab.fmc.algs import load
from twistlab.fmc.bench import random_moves, random_skeleton
from twistlab.fmc.insert import find, verify
from twistlab.fmc.moves import cancel, cancellation, invert, length, parse, splice, to_str
from twistlab.fmc.skeleton import PUZZLE, Skeleton, classify, is_pure_cycle

C = get_puzzle("3x3")


def perm(s: str):
    return C.parse(s) if s.strip() else tuple(range(C.n_stickers))


# ------------------------------------------------------------ cancellation


@pytest.mark.parametrize("seq,expected", [
    ("R R'", ""),
    ("R R", "R2"),
    ("R R R", "R'"),
    ("R L R'", "L"),            # cancels across a commuting face
    ("F B2 F2", "F' B2"),       # merges across a commuting face
    ("U D U' D'", ""),
    ("R L2 R2 L2 R'", "R2"),
])
def test_cancel_examples(seq, expected):
    assert to_str(cancel(seq)) == expected


def test_cancel_never_changes_the_permutation():
    rng = random.Random(0)
    for _ in range(300):
        seq = random_moves(rng, rng.randint(1, 18))
        assert perm(to_str(seq)) == perm(to_str(cancel(seq)))


def test_cancel_is_idempotent():
    rng = random.Random(1)
    for _ in range(100):
        seq = cancel(random_moves(rng, 14))
        assert cancel(seq) == seq


def test_invert_roundtrips():
    rng = random.Random(2)
    for _ in range(100):
        seq = random_moves(rng, 10)
        assert not cancel(seq + invert(seq))


def test_cancellation_count_matches_lengths():
    a, b, c = "R U", "U' R", "R' U"
    assert cancellation(a, b, c) == (
        length(a) + length(b) + length(c) - len(splice(a, b, c)))


# ------------------------------------------------------ skeleton algebra


def test_niss_solution_is_normal_plus_inverted_inverse():
    """W = N + invert(I) must actually solve, which pins the convention."""
    rng = random.Random(3)
    for _ in range(30):
        scramble = to_str(random_moves(rng, 12))
        full = invert(parse(scramble))
        cut = rng.randint(0, len(full))
        normal = to_str(full[:cut])
        inverse_side = to_str(invert(full[cut:]))
        skel = Skeleton(scramble, normal, inverse_side)
        assert skel.is_solved(), (scramble, normal, inverse_side)


def test_generated_skeleton_leaves_exactly_the_intended_cycle():
    rng = random.Random(4)
    table = load()
    for _ in range(30):
        skel, _ = random_skeleton(rng, 12, table)
        lo = skel.leftover()
        assert not lo.solved
        assert (lo.n_corners == 3 and lo.n_edges == 0) or \
               (lo.n_edges == 3 and lo.n_corners == 0)


def test_required_insertion_is_conjugate_at_every_slot():
    """Every slot demands a different conjugate of the same cycle.

    If this collapsed to one permutation, searching slots would be pointless.
    """
    rng = random.Random(5)
    skel, _ = random_skeleton(rng, 12, load())
    needs = {skel.required_insertion(i) for i in range(skel.slots())}
    assert len(needs) > 1


# --------------------------------------------------------------- database


def test_database_entries_realise_their_key():
    table = load()
    rng = random.Random(6)
    for key in rng.sample(list(table), 200):
        assert perm(to_str(table[key])) == key


def test_database_entries_are_pure_three_cycles():
    table = load()
    rng = random.Random(7)
    for key in rng.sample(list(table), 100):
        state = C.apply(C.solved, key)
        assert is_pure_cycle(state, "corner") or is_pure_cycle(state, "edge")


def test_corner_coverage_is_complete():
    """All 1008 corner 3-cycles must be reachable, or slots go unusable."""
    table = load()
    corner = sum(1 for k in table
                 if is_pure_cycle(C.apply(C.solved, k), "corner"))
    assert corner == 1008


# ------------------------------------------------------------- insertions


def test_every_reported_insertion_actually_solves():
    rng = random.Random(8)
    table = load()
    for _ in range(15):
        skel, _ = random_skeleton(rng, 12, table)
        for ins in find(skel, table)[:5]:
            assert verify(skel, ins)


def test_insertions_are_ranked_by_final_length_not_algorithm_length():
    """The ranking must be on the spliced result; that is the whole point."""
    rng = random.Random(9)
    table = load()
    for _ in range(20):
        skel, _ = random_skeleton(rng, 16, table)
        found = find(skel, table)
        if len(found) < 2:
            continue
        lens = [i.final_length for i in found]
        assert lens == sorted(lens)


def test_searching_slots_beats_the_last_slot():
    """If the best slot were always the trivial one, none of this would earn
    its keep. Check the finder finds something better at least sometimes."""
    rng = random.Random(10)
    table = load()
    wins = 0
    for _ in range(40):
        skel, _ = random_skeleton(rng, 16, table)
        found = find(skel, table)
        if len(found) < 2:
            continue
        if found[0].final_length < found[-1].final_length:
            wins += 1
    assert wins > 20


@pytest.mark.slow
def test_benchmark_gap_grows_with_skeleton_length():
    from twistlab.fmc.bench import run

    short = run(trials=60, skeleton_len=10, seed=1)
    long = run(trials=60, skeleton_len=22, seed=1)
    assert short["failures"] == 0 and long["failures"] == 0
    assert long["gap"] > short["gap"]


# ------------------------------------------------------------ block solving


def test_block_coordinate_space_is_exactly_the_combinatorial_size():
    """253,440 = 24 corner placements x 24 x 22 x 20 edge placements.

    Getting this exact number is the check that the coordinate is a genuine
    quotient. The first version used facelet colours, which is only a lossy
    projection -- moves are not well defined on it -- and BFS "exhausted" at
    76,996, well short of the truth, while returning solutions that did not
    solve the block.
    """
    from twistlab.fmc.blocks import get_graph

    g = get_graph()
    assert len(g.dist) == 24 * 24 * 22 * 20 == 253_440
    assert max(g.dist) == 8


def test_block_solutions_actually_solve_the_block():
    import random as _r

    from twistlab.fmc.blocks import START, coord_after, get_graph, solve_block

    g = get_graph()
    rng = _r.Random(0)
    for _ in range(20):
        scr = to_str(random_moves(rng, 20))
        sols = solve_block(scr, g, want=30)
        assert sols
        for sol in sols:
            assert coord_after(cancel(parse(scr) + sol)) == START


def test_block_solver_returns_all_optimal_solutions_at_one_length():
    """The skeleton search needs every optimal block solve, not one, because
    which block solve you take determines what the rest has to deal with."""
    import random as _r

    from twistlab.fmc.blocks import get_graph, solve_block

    g = get_graph()
    rng = _r.Random(3)
    for _ in range(10):
        sols = solve_block(to_str(random_moves(rng, 20)), g, want=500)
        assert len({len(s) for s in sols}) == 1


# ------------------------------------------------------- OBTM 54 audit


def test_outer_turn_subgroup_is_the_3x3x3_group_times_supercube_centres():
    """The premise carrying the 20-move term in the 4x4x4 OBTM <= 54 claim.

    |<U,R,F,D,L,B>| on a 4x4x4 must be exactly |3x3x3| x 2048. The 2048 is
    4^6/2, the supercube centre-orientation group, invisible on a real 4x4x4
    because a face's four centres share a colour.

    Exactly this and not twice it also means the subgroup contains no 4x4x4
    parity state, since a parity state is not a 3x3x3 state and would double
    the order.
    """
    from twistlab.audit.obtm54 import (CUBE3_ORDER, SUPERCUBE_CENTRES,
                                       outer_subgroup_order)

    assert outer_subgroup_order() == CUBE3_ORDER * SUPERCUBE_CENTRES


def test_outer_turns_preserve_reduction():
    """A 3x3x3 solution applied to a reduced 4x4x4 must not break reduction."""
    from twistlab.audit.obtm54 import reduction_preserved

    bad_centres, bad_wings = reduction_preserved(trials=60, seed=3)
    assert bad_centres == 0 and bad_wings == 0


def test_obtm54_arithmetic():
    from twistlab.audit.obtm54 import CLAIM, PRIOR_PUBLISHED_BOUND

    assert CLAIM["local_reduction"] + CLAIM["phase3"] + CLAIM["embedded_3x3"] \
        == CLAIM["sum"] == 54
    assert CLAIM["sum"] < PRIOR_PUBLISHED_BOUND


def test_certificate_verifier_is_honest_when_upstream_is_absent():
    """Nothing from the audited repo is vendored, so the verifier must say so
    rather than silently reporting a vacuous pass."""
    from twistlab.audit.obtm54 import verify_certificates

    r = verify_certificates("/nonexistent-path")
    assert r["available"] is False
    assert "hint" in r


def test_published_phase2_layers_are_recorded():
    """Pinned so a future edit cannot quietly change what we claim to check."""
    from twistlab.audit.obtm54 import PHASE2_LAYERS

    assert PHASE2_LAYERS == [6, 18, 270, 3654, 45646, 632858, 9044007]
    assert sum(PHASE2_LAYERS) == 9_726_459


def test_axis_relabellings_cover_all_six_assignments():
    from twistlab.fmc.axes import orientations
    o = orientations()
    assert sorted(o) == sorted(f"{a}/{b}" for a in ("UD", "RL", "FB")
                               for b in ("UD", "RL", "FB") if a != b)


def test_analytics_refuses_single_subject_sources():
    """A single-subject source passes field checks and returns a degenerate
    interval; the population fit must refuse instead."""
    import pytest
    from twistlab.analytics.curves import InsufficientUnits, require_independent_units
    one_person = {"2012WEYE01": list(range(5000))}
    with pytest.raises(InsufficientUnits):
        require_independent_units(one_person)
    many = {f"p{i}": list(range(10)) for i in range(40)}
    assert len(require_independent_units(many)) == 40


def test_modeled_modules_declare_provenance():
    from twistlab.analytics import simulate
    from twistlab.ergonomics import model
    assert simulate.PROVENANCE == "simulated"
    assert model.PROVENANCE == "model_uncalibrated"
