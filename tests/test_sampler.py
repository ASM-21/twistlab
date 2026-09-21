"""Tests for uniform state sampling.

Two independent checks per puzzle:

* **Support size.** The number of states the spec can generate must equal the
  group order computed by Schreier-Sims. This catches a missing or spurious
  constraint immediately, and it is the only check available on the Megaminx.
* **Membership.** Every sampled state must be reachable, tested against the
  fully enumerated state set. This is the check that caught the Pyraminx tip
  bug, where 99% of samples were unreachable while the distinct-count and
  support-size checks both looked fine.
"""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

from twistlab.core import get_puzzle, inverse, order, power, puzzle_order
from twistlab.solvers.diameter.sampler import sampler_for


def spec_support(spec) -> int:
    total = 1
    for _, (slots, mod, even, sum_zero) in spec.groups.items():
        n = len(slots)
        if even is not None:
            total *= math.factorial(n) // (2 if even else 1)
        total *= mod ** (n - 1) if sum_zero else mod**n
    return total


_REACHABLE: dict = {}


def reachable_set(puz, bases, metric="half"):
    key = (puz.name, tuple(bases), metric)
    if key in _REACHABLE:
        return _REACHABLE[key]
    out = _reachable_set(puz, bases, metric)
    _REACHABLE[key] = out
    return out


def _reachable_set(puz, bases, metric="half"):
    gens = [power(puz.moves[b], k) for b in bases
            for k in range(1, order(puz.moves[b]))]
    srcs = [np.asarray(inverse(g), dtype=np.intp) for g in gens]
    S = puz.n_stickers
    vd = np.dtype((np.void, S))
    start = np.asarray(puz.solved, dtype=np.uint8).reshape(1, S)
    vis = np.ascontiguousarray(start).view(vd).ravel()
    vis.sort()
    frontier = start
    while len(frontier):
        nxt = np.ascontiguousarray(
            np.concatenate([frontier[:, s] for s in srcs], axis=0))
        k = nxt.view(vd).ravel()
        k, idx = np.unique(k, return_index=True)
        fresh = ~np.isin(k, vis, assume_unique=True)
        k = k[fresh]
        if not len(k):
            break
        frontier = nxt[idx[fresh]]
        vis = np.sort(np.concatenate([vis, k]))
    return vis, vd


@pytest.mark.parametrize(
    "name,bases",
    [("pyraminx", ["U", "L", "R", "B"]), ("2x2", ["U", "R", "F"])],
)
def test_support_matches_group_order(name, bases):
    _, spec, _ = sampler_for(name, bases)
    assert spec_support(spec) == puzzle_order(get_puzzle(name), bases)


def test_megaminx_support_matches_group_order():
    """The only check available where the state set cannot be enumerated."""
    puz = get_puzzle("megaminx")
    _, spec, _ = sampler_for("megaminx", puz.face_names)
    assert spec_support(spec) == puzzle_order(puz, puz.face_names)


@pytest.mark.slow
@pytest.mark.parametrize(
    "name,bases",
    [("pyraminx", ["U", "L", "R", "B"]), ("2x2", ["U", "R", "F"])],
)
def test_every_sample_is_reachable(name, bases):
    puz = get_puzzle(name)
    vis, vd = reachable_set(puz, bases)
    _, _, draw = sampler_for(name, bases)
    rng = random.Random(0)
    S = puz.n_stickers
    n = 2000
    batch = np.asarray([draw(rng) for _ in range(n)], dtype=np.uint8)
    keys = np.ascontiguousarray(batch).view(vd).ravel()
    hits = np.isin(keys, vis)
    assert hits.all(), f"{n - int(hits.sum())}/{n} sampled states unreachable"


@pytest.mark.slow
def test_sampling_is_uniform_over_bfs_levels():
    """Chi-square the empirical depth histogram against the exact one."""
    from twistlab.solvers.diameter.exact import bfs_full, distance_table, lookup

    puz = get_puzzle("pyraminx")
    bases = ["U", "L", "R", "B"]
    exact = bfs_full(puz, bases, "half", verbose=False)
    keys, dists = distance_table(puz, bases, "half")
    _, _, draw = sampler_for("pyraminx", bases)
    rng = random.Random(0)

    n = 30_000
    lens = lookup(keys, dists, [draw(rng) for _ in range(n)], puz.n_stickers)
    obs = [0] * (exact.diameter + 1)
    for d in lens:
        obs[int(d)] += 1
    total = exact.total
    chi = 0.0
    dof = 0
    for d, c in enumerate(exact.counts):
        expected = n * c / total
        if expected < 5:
            continue
        chi += (obs[d] - expected) ** 2 / expected
        dof += 1
    # generous critical value; a non-uniform sampler blows past this
    assert chi < 3 * dof, (chi, dof)


@pytest.mark.slow
def test_pipeline_recovers_exact_mean():
    """Uniform sampling + exact solver must reproduce the true mean."""
    from twistlab.solvers.diameter.exact import bfs_full, distance_table, lookup

    puz = get_puzzle("pyraminx")
    bases = ["U", "L", "R", "B"]
    exact = bfs_full(puz, bases, "half", verbose=False)
    keys, dists = distance_table(puz, bases, "half")
    _, _, draw = sampler_for("pyraminx", bases)
    rng = random.Random(0)

    n = 100_000
    states = [draw(rng) for _ in range(n)]
    lens = lookup(keys, dists, states, puz.n_stickers)  # raises if unreachable
    assert abs(float(lens.mean()) - exact.mean_distance) < 0.02


def test_lookup_rejects_unreachable_states():
    """The batch lookup must fail loudly, not silently return a wrong depth."""
    from twistlab.solvers.diameter.exact import distance_table, lookup

    puz = get_puzzle("pyraminx")
    keys, dists = distance_table(puz, ["U", "L", "R", "B"], "half")
    # recolour one sticker: the colour census is now wrong, so no sequence of
    # moves can produce it. (Swapping two stickers would not do -- if they
    # share a colour the array is unchanged.)
    bogus = list(puz.solved)
    bogus[0] = (bogus[0] + 1) % len(puz.face_names)
    with pytest.raises(KeyError):
        lookup(keys, dists, [tuple(bogus)], puz.n_stickers)
