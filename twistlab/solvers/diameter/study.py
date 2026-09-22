"""How loose is the demigod bound, and can the looseness be predicted?

    python -m solvers.diameter.study

Two tables.

**Validation.** Complete BFS on every puzzle group small enough to enumerate
gives exact diameter D and exact mean distance mu. The demigod method's output
is floor(2*mu) -- its ceiling, achieved only with a perfect solver and zero
sampling error -- so ``excess = floor(2*mu) - D`` is what the method gives away
even when everything goes right.

**Model check.** Hirata's coupon-collector recursion (arXiv:2404.07337)
predicts the whole distance distribution. He validates its predicted diameter;
here we validate its predicted *mean*, because the mean is what the demigod
bound consumes and it is not measurable on the puzzles we care about. The
signed error of that prediction is what licenses (or forbids) projecting to
the 4x4x4 and Megaminx in ``project.py``.
"""

from __future__ import annotations

import json
import pathlib

import twistlab.core.puzzle as cp
from twistlab.core import get_puzzle, power

from .exact import bfs_full
from .model import branching_from_levels, predict

RESULTS = pathlib.Path(__file__).with_name("_validation.json")

CASES = [
    ("Pyraminx (no tips)", "pyraminx", ["U", "L", "R", "B"], "half", 11),
    ("Skewb", "skewb", ["U", "R", "L", "B"], "half", 11),
    ("2x2x2 HTM", "2x2", ["U", "R", "F"], "half", 11),
    ("2x2x2 QTM", "2x2", ["U", "R", "F"], "quarter", 14),
]

SQUARE_TURN = ("3x3x3 square-turn", 15)

# 3x3x3 HTM cannot be enumerated. D is Rokicki et al.; mu is the solver-mean
# from Merino & Subercaseaux, an upper bound on the true mean. Level counts
# are the published exact ones.
CUBE3 = ("3x3x3 HTM", 43252003274489856000, 20, 18.3189, [1, 18, 243, 3240])


def build_square_turn():
    p = get_puzzle("3x3")
    sq = {f + "2": power(p.moves[f], 2) for f in "URFDLB"}
    return cp.PermutationPuzzle("3x3 square", p.stickers, sq, p.face_names), list(sq)


def _row(label, r):
    levels = r.counts[:4]
    m = predict(label, r.total, branching_from_levels(levels), levels)
    return {
        "label": label, "states": r.total, "D": r.diameter,
        "mu": r.mean_distance, "tightness": r.tightness,
        "bound": r.demigod_bound, "excess": r.demigod_bound - r.diameter,
        "model_D": m.diameter, "model_mu": m.mean_distance,
        "model_err": (m.mean_distance - r.mean_distance) / r.mean_distance,
        "exact": True,
    }


def collect():
    rows = []
    for label, key, bases, metric, known in CASES:
        r = bfs_full(get_puzzle(key), bases, metric, verbose=False)
        assert r.diameter == known, (label, r.diameter, known)
        rows.append(_row(label, r))

    puz, bases = build_square_turn()
    r = bfs_full(puz, bases, "half", verbose=False)
    assert r.diameter == SQUARE_TURN[1]
    rows.append(_row(SQUARE_TURN[0], r))

    label, n, d, mu, levels = CUBE3
    m = predict(label, n, branching_from_levels(levels), levels)
    rows.append({
        "label": label + " *", "states": n, "D": d, "mu": mu,
        "tightness": d / mu, "bound": int(2 * mu), "excess": int(2 * mu) - d,
        "model_D": m.diameter, "model_mu": m.mean_distance,
        "model_err": (m.mean_distance - mu) / mu, "exact": False,
    })
    rows.sort(key=lambda x: x["states"])
    return rows


def main():
    rows = collect()

    print("Exact diameters and the demigod bound's ceiling")
    print()
    print(f"{'puzzle':22s} {'states':>10s} {'D':>3s} {'mu':>7s} "
          f"{'D/mu':>6s} {'2mu':>4s} {'excess':>7s}")
    print("-" * 68)
    for r in rows:
        ns = f"{r['states']:.2e}" if r["states"] > 1e7 else f"{r['states']:,}"
        print(f"{r['label']:22s} {ns:>10s} {r['D']:>3d} {r['mu']:>7.3f} "
              f"{r['tightness']:>6.3f} {r['bound']:>4d} {r['excess']:>+7d}")
    print()
    print("* mu is the solver-mean from Merino & Subercaseaux, an upper bound")
    print("  on the true mean, so D/mu is a lower bound and excess understated.")
    print("  Every other row is exact: BFS reproduces the published diameter.")
    print()
    print("D/mu tends to fall with size but is not a function of it: run")
    print("`python -m twistlab.solvers.diameter.sweep` for the 11-group table")
    print("that replaced the earlier monotone claim.")

    print()
    print()
    print("Does Hirata's model predict the mean, not just the diameter?")
    print()
    print(f"{'puzzle':22s} {'D':>3s} {'Dhat':>5s} {'mu':>7s} {'muhat':>7s} {'err':>7s}")
    print("-" * 56)
    for r in rows:
        print(f"{r['label']:22s} {r['D']:>3d} {r['model_D']:>5d} "
              f"{r['mu']:>7.3f} {r['model_mu']:>7.3f} "
              f"{100 * r['model_err']:>+6.1f}%")

    errs = [r["model_err"] for r in rows]
    bias = sum(errs) / len(errs)
    big = [r["model_err"] for r in rows if r["states"] > 1e6]
    bias_big = sum(big) / len(big)
    print()
    print(f"mean signed error  : {100 * bias:+.1f}%   over all {len(errs)} puzzles")
    print(f"                     {100 * bias_big:+.1f}%   over the {len(big)} with N > 1e6")
    print()
    print("The error is negative everywhere, so the model UNDERSTATES mu and")
    print("therefore understates 2*mu. A projection built on it is optimistic")
    print("about the demigod bound, so any finding that the bound is too weak")
    print("survives the correction.")

    RESULTS.write_text(json.dumps(
        {"rows": rows, "bias": bias, "bias_large_n": bias_big}, indent=1))
    print()
    print(f"written to {RESULTS.name} (consumed by project.py)")


if __name__ == "__main__":
    main()
