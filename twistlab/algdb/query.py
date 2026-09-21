"""Query the algorithm database and compare against taught algorithms.

    python -m algdb.query --moveset ruf
    python -m algdb.query --family PLL --compare
"""

from __future__ import annotations

import argparse
import sqlite3

from .reference import Identifier, survey


def load(path: str, family: str | None = None, moveset: str | None = None):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    q = "SELECT * FROM algs WHERE 1=1"
    args: list = []
    if family:
        q += " AND family = ?"
        args.append(family)
    if moveset:
        q += " AND moveset = ?"
        args.append(moveset)
    q += " ORDER BY family, moveset, idx"
    rows = [dict(r) for r in con.execute(q, args)]
    con.close()
    return rows


def show(rows) -> None:
    for r in rows:
        length = r["length"] if r["length"] is not None else f"> {r['coverage']}"
        alg = r["alg"] or ""
        mark = "" if r["length"] is None or r["verified"] else "  !! UNVERIFIED"
        if r["length"] is not None and not r["optimal"]:
            mark += f"  (not proven optimal; bound {r['coverage']})"
        print(f"{r['family']}{r['idx']:02d}  {r['moveset']:4s}  {str(length):>4}  {alg}{mark}")


def compare(path: str) -> None:
    """Flag taught algorithms that are longer than the proven optimum.

    Only compares within the same move-set restriction, since a 3-gen optimum
    and an algorithm using D or L are not commensurable.
    """
    ident = Identifier()
    refs = survey(ident)
    rows = {(r["family"], r["idx"], r["moveset"]): r for r in load(path)}

    print(f"{'alg':10s} {'case':7s} {'set':4s} {'taught':>6s} {'optimal':>7s}  verdict")
    print("-" * 64)
    unknown = []
    for ref in refs:
        if ref.case_index is None:
            unknown.append(ref)
            continue
        key = (ref.family, ref.case_index, ref.moveset)
        row = rows.get(key)
        if row is None or row["length"] is None or not row["optimal"]:
            opt = "?"
            verdict = "not searched to depth under this move set"
        else:
            opt = str(row["length"])
            gap = ref.length - row["length"]
            if gap > 0:
                verdict = f"SHORTER BY {gap}: {row['alg']}"
            elif gap == 0:
                verdict = "taught algorithm is optimal"
            else:
                verdict = "taught algorithm is shorter (check move set)"
        print(f"{ref.name:10s} {ref.family}{ref.case_index:02d}    "
              f"{ref.moveset or '-':4s} {ref.length:>6} {opt:>7}  {verdict}")
    for ref in unknown:
        print(f"{ref.name:10s} {'??':7s} {ref.moveset or '-':4s} {ref.length:>6} "
              f"{'-':>7}  UNIDENTIFIED: does not map to any OLL or PLL case")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="algdb/algs.sqlite")
    ap.add_argument("--family", default=None, choices=["OLL", "PLL"])
    ap.add_argument("--moveset", default=None)
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()
    if args.compare:
        compare(args.db)
    else:
        show(load(args.db, args.family, args.moveset))


if __name__ == "__main__":
    main()
