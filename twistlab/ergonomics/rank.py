"""Re-rank the algorithm database by predicted time instead of move count.

    python -m ergonomics.rank

``algdb/`` found five taught PLL algorithms that are beatable on move count,
one of them by eight moves. Whether any of those replacements is worth
learning is a different question, and this answers it.

Note that a time comparison is legitimate across move-set restrictions where a
move-count comparison is not. ``algdb`` had to hold a 3-gen optimum against
3-gen algorithms only, since a 13-move RUF algorithm and a 17-move algorithm
using D are not commensurable in move count. Predicted seconds are
commensurable, so the comparison the ergonomic model enables is strictly wider
than the one move counting allows.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from twistlab.algdb.reference import Identifier, survey

from .model import DEFAULT, Params, execute

DB = Path(__file__).resolve().parents[1] / "algdb" / "algs.sqlite"


def load_optima(db: Path = DB) -> dict:
    """(family, index) -> shortest proven-optimal algorithm across move sets."""
    if not db.exists():
        return {}
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    out: dict[tuple[str, int], dict] = {}
    for r in con.execute(
            "SELECT family, idx, moveset, length, alg FROM algs "
            "WHERE alg IS NOT NULL AND optimal = 1"):
        key = (r["family"], r["idx"])
        if key not in out or r["length"] < out[key]["length"]:
            out[key] = dict(r)
    con.close()
    return out


def rank(p: Params = DEFAULT) -> list[dict]:
    optima = load_optima()
    rows = []
    for ref in survey(Identifier()):
        if ref.case_index is None:
            continue
        opt = optima.get((ref.family, ref.case_index))
        if opt is None:
            continue
        try:
            e_ref = execute(ref.alg, p)
            e_opt = execute(opt["alg"], p)
        except ValueError:
            continue
        rows.append({
            "name": ref.name,
            "case": f"{ref.family}{ref.case_index:02d}",
            "taught": ref.alg,
            "taught_moves": e_ref.n_moves,
            "taught_sec": e_ref.seconds,
            "optimal": opt["alg"],
            "opt_moves": e_opt.n_moves,
            "opt_sec": e_opt.seconds,
            "moveset": opt["moveset"],
        })
    return rows


def main() -> None:
    rows = rank()
    if not rows:
        print("no algdb database found; run `python -m algdb.build` first")
        return

    shorter = [r for r in rows if r["opt_moves"] < r["taught_moves"]]
    print("Cases where the optimal algorithm is SHORTER than the taught one")
    print("-- but is it faster?")
    print()
    print(f"{'alg':10s} {'case':7s} {'taught':>14s} {'optimal':>14s}  verdict")
    print("-" * 66)
    traps = 0
    for r in sorted(shorter, key=lambda x: x["taught_moves"] - x["opt_moves"],
                    reverse=True):
        t = f"{r['taught_moves']}m {r['taught_sec']:.2f}s"
        o = f"{r['opt_moves']}m {r['opt_sec']:.2f}s"
        if r["opt_sec"] > r["taught_sec"]:
            traps += 1
            verdict = (f"TRAP: {r['taught_moves'] - r['opt_moves']} moves "
                       f"shorter, {r['opt_sec'] - r['taught_sec']:+.2f}s slower")
        else:
            verdict = (f"genuine win, {r['opt_sec'] - r['taught_sec']:+.2f}s")
        print(f"{r['name']:10s} {r['case']:7s} {t:>14s} {o:>14s}  {verdict}")

    print()
    print(f"{traps} of {len(shorter)} move-count improvements are predicted to "
          f"execute SLOWER.")
    print()
    print("This is the gap the module exists for. Move count and execution")
    print("time disagree because a shorter algorithm can spend its moves on")
    print("faces that need a regrip, and a regrip costs more than the moves it")
    print("saves.")

    print()
    print()
    print("Predicted turns per second, all surveyed algorithms")
    print()
    ranked = sorted(rows, key=lambda r: -r["taught_moves"] / r["taught_sec"])
    print(f"{'alg':10s} {'moves':>6s} {'sec':>6s} {'tps':>6s}")
    print("-" * 32)
    for r in ranked[:6]:
        print(f"{r['name']:10s} {r['taught_moves']:>6d} "
              f"{r['taught_sec']:>6.2f} "
              f"{r['taught_moves'] / r['taught_sec']:>6.1f}")
    print(f"{'...':10s}")
    for r in ranked[-4:]:
        print(f"{r['name']:10s} {r['taught_moves']:>6d} "
              f"{r['taught_sec']:>6.2f} "
              f"{r['taught_moves'] / r['taught_sec']:>6.1f}")
    print()
    print("The spread here is the sanity check available without calibration:")
    print("the algorithms the model rates fastest should be the ones the")
    print("community actually considers ergonomic.")


if __name__ == "__main__":
    main()
