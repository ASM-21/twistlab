"""Exact D/mu across every puzzle group small enough to enumerate.

    python -m twistlab.solvers.diameter.sweep

Added after an adversarial re-run of finding #1, which originally claimed D/mu
that D/mu falls monotonically with group size, on five groups. Six more
exactly enumerable groups break that: D/mu is not a function of group size.
The groups here are the original five plus subgroups chosen to vary size and
branching independently, plus three groups of 75 to 88 million states that
need the coordinate BFS in ``coord.py`` (see ``large.py``).
"""

from __future__ import annotations

import json
import math
import pathlib

import twistlab.core.puzzle as cp
from twistlab.core import get_puzzle

from .exact import bfs_full

OUT = pathlib.Path(__file__).resolve().parents[3] / "results" / "dmu.json"


def _sub(base, gens, label):
    p = get_puzzle(base)
    mv = {g: p.parse(g) for g in gens}
    return cp.PermutationPuzzle(label, p.stickers, mv, p.face_names), list(mv)


def _whole(name, bases):
    return lambda: (get_puzzle(name), bases)


GROUPS = [
    ("Pyraminx", _whole("pyraminx", ["U", "L", "R", "B"]), "half", True),
    ("Skewb", _whole("skewb", ["U", "R", "L", "B"]), "half", True),
    ("2x2x2 HTM", _whole("2x2", ["U", "R", "F"]), "half", True),
    ("2x2x2 QTM", _whole("2x2", ["U", "R", "F"]), "quarter", True),
    ("3x3x3 square-turn", lambda: _sub("3x3", [f + "2" for f in "URFDLB"],
                                       "3x3 square"), "half", True),
    ("2x2x2 <U,R> HTM", lambda: _sub("2x2", ["U", "R"], "2x2 UR"), "half", False),
    ("2x2x2 <U,R> QTM", lambda: _sub("2x2", ["U", "R"], "2x2 UR"), "quarter", False),
    ("3x3x3 <U2,R2,F2>", lambda: _sub("3x3", ["U2", "R2", "F2"], "3x3 U2R2F2"), "half", False),
    ("3x3x3 <U2,R2,F2,D2>", lambda: _sub("3x3", ["U2", "R2", "F2", "D2"], "3x3 U2R2F2D2"), "half", False),
    ("Pyraminx <U,L,R>", _whole("pyraminx", ["U", "L", "R"]), "half", False),
    ("3x3x3 <U,R2>", lambda: _sub("3x3", ["U", "R2"], "3x3 UR2"), "half", False),
]

# 3x3x3 HTM is not enumerable. D = 20 is Rokicki et al.; mu is the mean solver
# length from Merino & Subercaseaux, an upper bound on the true mean, so D/mu
# for this row is a lower bound.
CUBE3 = {"label": "3x3x3 HTM", "states": 43252003274489856000, "D": 20,
         "mu": 18.3189, "in_original_five": True,
         "provenance": "published_bound"}


def spearman(xs, ys) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(order):
            r[i] = pos + 1.0
        return r
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    return 1 - 6 * sum((a - b) ** 2 for a, b in zip(rx, ry)) / (n * (n * n - 1))


def build() -> dict:
    rows = []
    for label, mk, metric, orig in GROUPS:
        puz, bases = mk()
        r = bfs_full(puz, bases, metric, verbose=False)
        rows.append({"label": label, "states": r.total, "D": r.diameter,
                     "mu": round(r.mean_distance, 4),
                     "D_over_mu": round(r.tightness, 3),
                     "in_original_five": orig, "provenance": "exact_bfs"})
    from .large import large_rows
    rows += [{k: v for k, v in r.items()
              if k not in ("counts", "order_matches_published")}
             for r in large_rows()]
    exact = sorted(rows, key=lambda r: r["states"])
    c3 = dict(CUBE3, D_over_mu=round(CUBE3["D"] / CUBE3["mu"], 3))
    ratios = [r["D_over_mu"] for r in exact]
    inversions = sum(1 for a, b in zip(ratios, ratios[1:]) if b > a)
    return {
        "rows": exact + [c3],
        "exact_groups": len(exact),
        "exact_min": min(ratios), "exact_max": max(ratios),
        "exact_max_states": max(r["states"] for r in exact),
        "overshoot_min_pct": round(100 * (2 / max(ratios) - 1)),
        "overshoot_max_pct": round(100 * (2 / min(ratios) - 1)),
        "increases_when_sorted_by_size": inversions,
        "spearman_logN_vs_ratio": round(
            spearman([math.log(r["states"]) for r in exact], ratios), 2),
        "cube3_D_over_mu_lower_bound": c3["D_over_mu"],
        "provenance": "exact_bfs",
    }


def main() -> None:
    res = build()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    for r in res["rows"]:
        print(f"  {r['label']:22s} N={r['states']:>12.4g}  D={r['D']:>2}  "
              f"D/mu={r['D_over_mu']:.3f}")
    print(f"\n{res['exact_groups']} exact groups: D/mu {res['exact_min']}-"
          f"{res['exact_max']}, {res['increases_when_sorted_by_size']} "
          f"increases when sorted by size, Spearman {res['spearman_logN_vs_ratio']}")


if __name__ == "__main__":
    main()
