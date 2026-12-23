"""D/mu above ten million states: what moves it when the group grows.

    python -m twistlab.solvers.diameter.large

Finding 1 measured D/mu on eleven groups of at most 3,674,160 states and
found a tendency to fall with size, but not a law. LITERATURE.md listed the
open gap: exact D/mu between 10^7 and 10^19 states, where the trend matters
most. This module closes the bottom of that gap with three complete BFS runs
on groups of 75 to 88 million states, using the coordinate engine in
``coord.py`` (the sticker BFS in ``exact.py`` does not scale this far).

| group | states | why it was chosen |
|---|---|---|
| Pyraminx with tips | 75,582,720 | 81x the tipless Pyraminx, a Cartesian product |
| 3x3x3 corners HTM | 88,179,840 | 24x the 2x2x2, a cover of it |
| 3x3x3 corners QTM | 88,179,840 | the same cover in the quarter-turn metric |

The two structures were chosen because each makes a group much larger in a
way that should not, by itself, change how concentrated distances are:

* **Product.** Tip turns commute with everything and act only on their own
  tip, so (relative to its axial) each tip is an independent 3-cycle of
  states at distance 0 or 1. The tipped graph is the Cartesian product of the
  tipless graph with four triangles, and distances add. The full distance
  distribution is then predicted exactly: the tipless distribution convolved
  four times with [1, 2]. ``product_check`` compares the BFS against that
  prediction count by count.
* **Cover.** On the 3x3x3 corners all six faces turn and no corner is held
  fixed. Forgetting the whole-cube orientation maps it onto the 2x2x2 (DBL
  fixed, generators U, R, F) with every generator going to a generator, so no
  state is closer to solved than its image. That gives two inequalities the
  BFS must satisfy, D(corners) >= D(2x2x2) and mean(corners) >=
  mean(2x2x2), with means taken over all states. ``cover_check`` tests them
  and measures how far the distribution actually moves.

Data: none downloaded. Everything is computed from the geometry-derived
puzzles in ``twistlab.core``. No published diameter for the 3x3x3 corners
group was located while writing this (network access was restricted), so its
external anchors are the group order 8! * 3^7 and the cover inequalities, not
a published God's number.
"""

from __future__ import annotations

import json
import math
import numpy as np

from twistlab.core import get_puzzle
from twistlab.core.pieces import decompose, piece_kinds
from twistlab.paths import results_dir

from .coord import bfs_counts, build_space, summarize
from .exact import _load_cache, _save_cache

OUT = results_dir() / "dmu_large.json"

# label, puzzle, bases, metric, slot kind (None = every piece), published order
LARGE = [
    ("Pyraminx with tips", "pyraminx", ["U", "L", "R", "B", "u", "l", "r", "b"],
     "half", None, 75_582_720),
    ("3x3x3 corners HTM", "3x3", list("URFDLB"), "half", 3,
     math.factorial(8) * 3 ** 7),
    ("3x3x3 corners QTM", "3x3", list("URFDLB"), "quarter", 3,
     math.factorial(8) * 3 ** 7),
]

# the smaller graph each large one is built from, for the structural checks
BASES = {
    "Pyraminx": ("pyraminx", ["U", "L", "R", "B"], "half", None),
    "2x2x2 HTM": ("2x2", ["U", "R", "F"], "half", None),
    "2x2x2 QTM": ("2x2", ["U", "R", "F"], "quarter", None),
}


def coord_counts(puzzle: str, bases: list[str], metric: str,
                 kind: int | None, cache: bool = True) -> list[int]:
    """Per-depth counts from the coordinate BFS, cached like ``bfs_full``."""
    key = f"coord|{puzzle}|{','.join(bases)}|{metric}|{kind}"
    if cache:
        c = _load_cache()
        if key in c:
            return c[key]["counts"]
    p = get_puzzle(puzzle)
    slots = piece_kinds(decompose(p))[kind] if kind else None
    space, names = build_space(p, bases, metric, slots=slots)
    counts = bfs_counts(space)
    if cache:
        c = _load_cache()
        c[key] = {"generators": len(names), "counts": counts}
        _save_cache(c)
    return counts


def mean_all(counts: list[int]) -> float:
    """Mean distance over every state, solved included (additive on products)."""
    return sum(d * c for d, c in enumerate(counts)) / sum(counts)


def product_prediction(base: list[int], factors: int) -> list[int]:
    """Distance distribution of base x K3^factors (each triangle: [1, 2])."""
    out = np.array(base, dtype=object)
    for _ in range(factors):
        out = np.convolve(out, np.array([1, 2], dtype=object))
    return [int(x) for x in out]


def product_check(tipped: list[int], tipless: list[int]) -> dict:
    pred = product_prediction(tipless, 4)
    return {"exact_match": pred == tipped,
            "D_tipless": len(tipless) - 1, "D_tipped": len(tipped) - 1,
            "mean_all_tipless": round(mean_all(tipless), 4),
            "mean_all_tipped": round(mean_all(tipped), 4),
            "mean_all_added": round(mean_all(tipped) - mean_all(tipless), 4)}


def cover_check(cover: list[int], base: list[int]) -> dict:
    """Inequalities a cover must satisfy, and how far it moves the distribution."""
    nc, nb = sum(cover), sum(base)
    pc = np.array(cover, dtype=float) / nc
    pb = np.zeros(len(pc))
    pb[:len(base)] = np.array(base, dtype=float) / nb
    ratios = [c / b for c, b in zip(cover, base) if b]
    return {"index": nc // nb, "index_exact": nc % nb == 0,
            "D_cover": len(cover) - 1, "D_base": len(base) - 1,
            "D_inequality_holds": len(cover) >= len(base),
            "mean_all_cover": round(mean_all(cover), 4),
            "mean_all_base": round(mean_all(base), 4),
            "mean_inequality_holds": mean_all(cover) >= mean_all(base),
            "mean_shift": round(mean_all(cover) - mean_all(base), 4),
            "total_variation": round(0.5 * float(np.abs(pc - pb).sum()), 4),
            "deep_ratio_min": round(min(ratios[len(ratios) // 2:]), 2),
            "deep_ratio_max": round(max(ratios[len(ratios) // 2:]), 2)}


def large_rows(cache: bool = True) -> list[dict]:
    rows = []
    for label, puzzle, bases, metric, kind, published in LARGE:
        counts = coord_counts(puzzle, bases, metric, kind, cache)
        s = summarize(counts)
        rows.append({"label": label, "states": s["states"], "D": s["D"],
                     "mu": round(s["mu"], 4), "D_over_mu": round(s["D_over_mu"], 3),
                     "in_original_five": False, "provenance": "exact_bfs",
                     "order_matches_published": s["states"] == published,
                     "counts": counts})
    return rows


def build(cache: bool = True) -> dict:
    from .sweep import build as sweep_build

    rows = {r["label"]: r for r in large_rows(cache)}
    base = {k: coord_counts(*v, cache=cache) for k, v in BASES.items()}
    prod = product_check(rows["Pyraminx with tips"]["counts"], base["Pyraminx"])
    cov_h = cover_check(rows["3x3x3 corners HTM"]["counts"], base["2x2x2 HTM"])
    cov_q = cover_check(rows["3x3x3 corners QTM"]["counts"], base["2x2x2 QTM"])
    sweep = sweep_build()  # includes the large rows; trend with and without
    small = [r for r in sweep["rows"]
             if r["provenance"] == "exact_bfs" and r["label"] not in rows]
    from .sweep import spearman
    rho_small = spearman([math.log(r["states"]) for r in small],
                         [r["D_over_mu"] for r in small])

    def ratio(label):
        return next(r["D_over_mu"] for r in sweep["rows"] if r["label"] == label)

    return {
        "provenance": "exact_bfs",
        "rows": list(rows.values()),
        "product": prod,
        "cover_htm": cov_h,
        "cover_qtm": cov_q,
        "ratio_pyraminx": ratio("Pyraminx"),
        "ratio_pyraminx_tips": rows["Pyraminx with tips"]["D_over_mu"],
        "ratio_2x2_htm": ratio("2x2x2 HTM"),
        "ratio_2x2_qtm": ratio("2x2x2 QTM"),
        "ratio_corners_htm": rows["3x3x3 corners HTM"]["D_over_mu"],
        "ratio_corners_qtm": rows["3x3x3 corners QTM"]["D_over_mu"],
        "spearman_before": round(rho_small, 2),
        "spearman_after": sweep["spearman_logN_vs_ratio"],
        "groups_before": len(small),
        "groups_after": sweep["exact_groups"],
    }


def main() -> None:
    res = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    for r in res["rows"]:
        print(f"  {r['label']:22s} N={r['states']:>12,}  D={r['D']:>2}  "
              f"mu={r['mu']:.4f}  D/mu={r['D_over_mu']:.3f}")
    p, h = res["product"], res["cover_htm"]
    print(f"\nproduct prediction exact: {p['exact_match']}")
    print(f"cover: index {h['index']}, D {h['D_cover']} vs {h['D_base']}, "
          f"mean shift {h['mean_shift']}, TV {h['total_variation']}")
    print(f"Spearman log N vs D/mu: {res['spearman_before']} on "
          f"{res['groups_before']} groups -> {res['spearman_after']} on "
          f"{res['groups_after']}")


if __name__ == "__main__":
    main()
