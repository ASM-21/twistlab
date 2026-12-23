"""Does the shortest-EO result survive letting the solver pick the axis?

    python -m twistlab.fmc.axes            # extend results/eo_axes.jsonl
    python -m twistlab.fmc.axes --summary  # print the statistics

``search.py`` fixes one axis assignment (EO on F/B, DR on U/D). Real fewest-
moves solvers try EO on all three axes and DR on either remaining one, so the
fixed-axis number is an analyst choice. This re-runs every scramble under all
six assignments by relabelling faces with a proper cube rotation, which maps
clockwise turns to clockwise turns.

Scrambles are 50-move random sequences from a fixed seed, so rows are
reproducible and the file can be extended in resumable chunks.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import time

from twistlab.paths import results_dir

from .dr import PIECES, dr_lower_phase, dr_phase, eo_coord, eo_phase
from .search import greedy_optimum, joint_optimum

SEED = 20260903
OUT = results_dir() / "eo_axes.jsonl"
_X = {"F": "U", "U": "B", "B": "D", "D": "F", "R": "R", "L": "L"}
_Y = {"R": "F", "F": "L", "L": "B", "B": "R", "U": "U", "D": "D"}
_AXIS = {"U": "UD", "D": "UD", "R": "RL", "L": "RL", "F": "FB", "B": "FB"}


def orientations() -> dict:
    """One face relabelling per (EO axis, DR axis) pair: exactly six."""
    ident = {f: f for f in "URFDLB"}
    rots, frontier = [ident], [ident]
    while frontier:
        nxt = []
        for r in frontier:
            for g in (_X, _Y):
                c = {k: g[r[k]] for k in r}
                if c not in rots:
                    rots.append(c)
                    nxt.append(c)
        frontier = nxt
    assert len(rots) == 24, "the cube has 24 rotations"
    out = {}
    for r in rots:
        inv = {v: k for k, v in r.items()}
        out.setdefault(f"{_AXIS[inv['F']]}/{_AXIS[inv['U']]}", r)
    assert len(out) == 6
    return out


def read_scrambles(path) -> list[list[str]]:
    """One scramble per line, in standard notation. Blank lines are skipped."""
    out = []
    for line in pathlib.Path(path).read_text().splitlines():
        toks = line.split("//")[0].split()
        if toks:
            out.append(toks)
    return out


def scrambles(n: int = 200):
    rng = random.Random(SEED)
    for _ in range(n):
        seq, last = [], None
        while len(seq) < 50:
            f = rng.choice("URFDLB")
            if f == last:
                continue
            seq.append(f + rng.choice(["", "2", "'"]))
            last = f
        yield seq


def extend(budget_s: float = 230, out: pathlib.Path = OUT, limit: int = 200,
           source: list | None = None) -> int:
    eo, dr, low = eo_phase(), dr_phase(), dr_lower_phase()
    orient = orientations()
    out.parent.mkdir(parents=True, exist_ok=True)
    done = sum(1 for _ in open(out)) if out.exists() else 0
    t0 = time.time()
    for i, seq in enumerate(source if source is not None else scrambles(limit)):
        if i < done:
            continue
        if time.time() - t0 > budget_s:
            break
        rows = {}
        for key, r in orient.items():
            st = PIECES.solved
            for m in seq:
                st = PIECES.do(r[m[0]] + m[1:], st)
            j, _ = joint_optimum(st, eo, dr, low)
            rows[key] = {"eo": int(eo.dist[eo_coord(st)]),
                         "greedy": greedy_optimum(st, eo, dr), "joint": j}
        with open(out, "a") as fh:
            fh.write(json.dumps({"i": i, "scramble": " ".join(seq),
                                 "orient": rows}) + "\n")
    return sum(1 for _ in open(out))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def summarize(path: pathlib.Path = OUT) -> dict:
    rows = [json.loads(line) for line in open(path)]
    n = len(rows)
    fixed = [r["orient"]["FB/UD"]["greedy"] - r["orient"]["FB/UD"]["joint"]
             for r in rows]
    best = []
    for r in rows:
        o = r["orient"]
        m = min(v["eo"] for v in o.values())
        g = min(v["greedy"] for v in o.values() if v["eo"] == m)
        best.append(g - min(v["joint"] for v in o.values()))

    def block(gaps):
        k = sum(g > 0 for g in gaps)
        lo, hi = wilson(k, n)
        return {"k": k, "n": n, "pct": round(100 * k / n),
                "ci_lo": round(100 * lo), "ci_hi": round(100 * hi),
                "gap_ge2": sum(g >= 2 for g in gaps),
                "mean_gap": round(sum(gaps) / n, 2), "max_gap": max(gaps)}

    return {"provenance": "exact_search", "n": n, "seed": SEED,
            "fixed_axis": block(fixed), "all_axes": block(best)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--budget", type=float, default=230)
    ap.add_argument("--scrambles", help="test on your own scrambles, one per line")
    ap.add_argument("--out", help="results file (default results/eo_axes.jsonl)")
    a = ap.parse_args()
    out = pathlib.Path(a.out) if a.out else OUT
    if a.scrambles and not a.out:
        out = pathlib.Path("eo_axes_mine.jsonl")
    if not a.summary:
        src = read_scrambles(a.scrambles) if a.scrambles else None
        print("rows:", extend(a.budget, out, source=src))
    print(json.dumps(summarize(out), indent=1))


if __name__ == "__main__":
    main()
