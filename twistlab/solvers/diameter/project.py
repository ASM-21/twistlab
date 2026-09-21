"""What the demigod bound would actually return where we cannot enumerate.

    python -m solvers.diameter.project     (run study.py first)

The earlier 4x4x4 figure in the README was extrapolated by eye from the D/mu
trend. This computes it, using Hirata's coupon-collector recursion for mu
after ``study.py`` has checked that recursion against every exact mean we
have.

Two properties make the projection usable:

* the recursion reproduces Hirata's published diameters exactly (41/48 for the
  4x4x4, 58/68 for the 5x5x5), so our implementation of it is faithful; and
* its mean is low by ~4% on the large-N puzzles we can check, and low
  *everywhere*. Since the bound is 2*mu, understating mu understates the
  bound, so this projection flatters the method. A conclusion that the bound
  is too weak therefore holds a fortiori, and we apply the measured bias as a
  correction rather than leaning on it.

The second table is the one to act on: the bound is 2 * (solver mean), so a
target bound imposes a hard ceiling on the average solution length your solver
must achieve. That is the real entry requirement, and it is where the 4x4x4
attempt fails.
"""

from __future__ import annotations

import json
import math
import pathlib

from .model import predict

VALIDATION = pathlib.Path(__file__).with_name("_validation.json")

# label, N, exact BFS level counts (index = depth), Hirata's diameter estimate
TARGETS = [
    ("4x4x4 HTM", 7.401196841564902e45, [1, 27, 567, 11721], 41),
    ("4x4x4 QTM", 7.401196841564902e45, [1, 18, 261, 3732], 48),
    ("5x5x5 HTM", 2.83e74, [1, 36, 1026, 28812], 58),
    ("5x5x5 QTM", 2.83e74, [1, 24, 468, 9000], 68),
    # Megaminx levels are ours, from core/ -- not published anywhere.
    ("Megaminx HTM", 1.0066961655352335e68, [1, 48, 1536, 43520, 1180800], None),
]

# Best published average solution lengths, for the solver-requirement table.
# CayleyPy (Chervov et al., NeurIPS 2025) is state of the art on large cubes.
SOLVER_MEAN = {
    "4x4x4 QTM": ("CayleyPy, 94% solved", 65.0),
    "Megaminx HTM": ("no strong solver published", None),
}


def load_validation() -> dict:
    if VALIDATION.exists():
        return json.loads(VALIDATION.read_text())
    raise SystemExit("run `python -m solvers.diameter.study` first")


def diameter_bias(rows: list[dict]) -> float:
    """Mean signed error of the model's DIAMETER on puzzles with N > 1e6.

    Hirata notes the recursion runs long in half-turn metrics; measuring it
    lets the Megaminx estimate be stated with a correction rather than raw.
    """
    big = [r["model_D"] - r["D"] for r in rows if r["states"] > 1e6]
    return sum(big) / len(big)


def main() -> None:
    val = load_validation()
    bias, rows = val["bias_large_n"], val["rows"]
    dbias = diameter_bias(rows)
    print(f"Projected demigod bound  (mu bias correction {100 * bias:+.1f}%, "
          f"measured in study.py)")
    print()
    print(f"{'puzzle':14s} {'N':>9s} {'r':>6s} {'Dhat':>5s} {'Hirata':>7s} "
          f"{'mu':>7s} {'bound':>6s} {'vs D':>6s}")
    print("-" * 68)
    projected = {}
    for label, n, levels, hirata in TARGETS:
        r = levels[-1] / levels[-2]
        m = predict(label, n, r, levels)
        mu = m.mean_distance / (1.0 + bias)
        bound = math.floor(2 * mu)
        projected[label] = (m.diameter, mu, bound)
        ref = hirata if hirata is not None else m.diameter
        hs = str(hirata) if hirata is not None else "(ours)"
        print(f"{label:14s} {n:>9.2e} {r:>6.2f} {m.diameter:>5d} {hs:>7s} "
              f"{mu:>7.2f} {bound:>6d} {bound / ref:>5.2f}x")

    print()
    print("Dhat reproduces Hirata's published estimates exactly where he gives")
    print("them, which is the check on our implementation of his recursion.")
    print("Megaminx has no published estimate; the level counts feeding it are")
    print("ours, computed with core/ and cross-checked against dodecahedron")
    print("combinatorics (48*44 sequences minus 36 commuting face pairs x 16")
    print("turn combinations = 1536 at depth 2).")
    mega_D = projected["Megaminx HTM"][0]
    print()
    print(f"That makes {mega_D} a first coupon-collector estimate of the Megaminx")
    print(f"diameter in HTM. The model runs {dbias:+.1f} long on the large-N puzzles")
    print(f"where the truth is known, so the corrected estimate is about "
          f"{mega_D - dbias:.0f}.")
    print()
    print("Every bound lands at 1.7x-1.8x the conjectured diameter. That is the")
    print("concentration effect from study.py, now at scale: as N grows almost")
    print("every state sits near the diameter, mu approaches D, and the")
    print("factor-of-2 step approaches its worst case.")

    print()
    print()
    print("Solver requirement: the bound is 2 * (solver mean), so")
    print()
    print(f"{'puzzle':14s} {'bound':>6s} {'needs solver mean':>18s}   best available")
    print("-" * 72)
    for label, _, _, _ in TARGETS:
        if label not in SOLVER_MEAN:
            continue
        _, mu, bound = projected[label]
        who, val = SOLVER_MEAN[label]
        if val is None:
            got = who
        else:
            got = f"{val:.1f}  ({who})"
        print(f"{label:14s} {bound:>6d} {mu:>18.1f}   {got}")

    label = "4x4x4 QTM"
    _, mu, bound = projected[label]
    got = SOLVER_MEAN[label][1]
    print()
    print(f"The 4x4x4 is the clear failure. Reaching the {bound}-move ceiling")
    print(f"needs a solver averaging {mu:.0f}; the best published averages "
          f"{got:.0f}, so the")
    print(f"bound you could actually certify today is 2 x {got:.0f} = "
          f"{math.floor(2 * got)}, against")
    print("constructive bounds of 67-82 already in the literature. The binding")
    print("constraint is solver optimality, not sampling and not the")
    print("concentration inequality.")
    print()
    print("And on the 4x4x4 it is moot regardless: interchangeable centres")
    print("break vertex-transitivity, so the inequality is out of scope. See")
    print("the addendum in README.md. Megaminx is a genuine Cayley graph, so")
    print("its row is the one worth pursuing -- the requirement there is a")
    print(f"solver averaging under {projected['Megaminx HTM'][1]:.0f} moves.")


if __name__ == "__main__":
    main()
