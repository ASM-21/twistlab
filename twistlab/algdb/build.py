"""Run optimal algorithm search over every last-layer case and store results.

    python -m algdb.build --moveset htm --out algdb/algs.sqlite

Move sets:
  htm   R U F D L B          (quarter and half turns, no rotations)
  ruf   R U F                 the common 3-gen restriction
  ru    R U                   2-gen (only some PLLs are reachable)
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from itertools import permutations

from twistlab.core import compose, get_puzzle, power

from .cases import Case, LastLayer, enumerate_oll, enumerate_pll, _parity
from .search import MITM, expand

MOVESETS: dict[str, list[str]] = {
    "htm": ["R", "U", "F", "D", "L", "B"],
    "ruf": ["R", "U", "F"],
    "ru": ["R", "U"],
}


def pll_goals(ll: LastLayer) -> list[tuple[int, ...]]:
    """Fully solved, up to AUF."""
    u = ll.puz.moves["U"]
    return [ll.puz.apply(ll.puz.solved, power(u, k)) for k in range(4)]


def oll_goals(ll: LastLayer) -> list[tuple[int, ...]]:
    """Every state with the last layer oriented and F2L intact.

    OLL only has to orient; where the LL pieces end up is PLL's problem. That
    makes the goal set the 288 legal LL permutations rather than 4 states.
    """
    zero = (0, 0, 0, 0)
    out = []
    for cp in permutations(range(4)):
        for ep in permutations(range(4)):
            if _parity(cp) != _parity(ep):
                continue
            st = ll.build(cp, zero, ep, zero)
            out.append(ll.pc.to_stickers(st))
    assert len(out) == 288
    # sanity: an oriented last layer means a solid U face
    u_face = [i for i, s in enumerate(ll.puz.stickers) if s.face == 0]
    for st in out:
        assert all(st[i] == 0 for i in u_face), "orientation convention is off"
    return out


def case_seeds(ll: LastLayer, case: Case) -> list[tuple[int, ...]]:
    """The case as it can appear, i.e. under each pre-AUF."""
    u = ll.puz.moves["U"]
    return [
        ll.puz.apply(ll.puz.solved, compose(case.perm, power(u, j)))
        for j in range(4)
    ]


def run(moveset: str, depth: int, max_forward: int, families=("OLL", "PLL"),
        verbose: bool = True, max_states: int = 3_000_000) -> list[dict]:
    ll = LastLayer()
    puz = ll.puz
    bases = MOVESETS[moveset]
    moves = expand(puz, bases)
    rows: list[dict] = []

    for family in families:
        cases = enumerate_oll(ll) if family == "OLL" else enumerate_pll(ll)
        goals = oll_goals(ll) if family == "OLL" else pll_goals(ll)
        if verbose:
            print(f"\n== {family} under {moveset} "
                  f"({len(cases)} cases, {len(goals)} goal states) ==")
        mitm = MITM(puz, moves, goals, depth=depth,
                    max_states=max_states).build(verbose=verbose)
        if verbose:
            print(f"backward table: {len(mitm.table):,} states "
                  f"in {mitm.build_seconds:.1f}s "
                  f"(complete to depth {mitm.depth}; "
                  f"coverage <= {mitm.depth + max_forward})")

        t0 = time.time()
        for case in cases:
            seeds = case_seeds(ll, case)
            sol = mitm.solve(seeds, max_forward=max_forward)
            coverage = mitm.depth + max_forward
            # a hit found via partially-expanded plies is a valid algorithm
            # but is only *proven* shortest when it fits inside the bound
            proven = bool(sol and sol.length <= coverage)
            row = {
                "family": family,
                "index": case.index,
                "moveset": moveset,
                "detail": case.detail,
                "length": sol.length if sol else None,
                "alg": str(sol) if sol else None,
                "verified": bool(sol and mitm.verify(sol.tokens, seeds[sol.seed])),
                "coverage": coverage,
                "optimal": int(proven),
            }
            rows.append(row)
            if verbose:
                if sol:
                    flag = "" if row["verified"] else "  !! VERIFY FAILED"
                    if not proven:
                        flag += f"  (valid, not proven optimal; bound {coverage})"
                    print(f"  {family}{case.index:02d}  {sol.length:>2}  {sol}{flag}")
                else:
                    print(f"  {family}{case.index:02d}   >  no solution "
                          f"<= {mitm.depth + max_forward}")
        if verbose:
            print(f"  {len(cases)} cases in {time.time() - t0:.1f}s")
    return rows


def store(rows: list[dict], path: str) -> None:
    con = sqlite3.connect(path)
    con.execute("""
        CREATE TABLE IF NOT EXISTS algs (
            family TEXT, idx INTEGER, moveset TEXT, detail TEXT,
            length INTEGER, alg TEXT, verified INTEGER, coverage INTEGER,
            optimal INTEGER,
            PRIMARY KEY (family, idx, moveset)
        )""")
    con.executemany(
        "INSERT OR REPLACE INTO algs VALUES (:family,:index,:moveset,:detail,"
        ":length,:alg,:verified,:coverage,:optimal)",
        rows,
    )
    con.commit()
    con.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--moveset", default="htm", choices=sorted(MOVESETS))
    ap.add_argument("--depth", type=int, default=5, help="backward table depth")
    ap.add_argument("--forward", type=int, default=5, help="max forward depth")
    ap.add_argument("--family", default="both", choices=["OLL", "PLL", "both"])
    ap.add_argument("--out", default="algdb/algs.sqlite")
    ap.add_argument("--json", default=None)
    ap.add_argument("--max-states", type=int, default=3_000_000)
    args = ap.parse_args()

    fams = ("OLL", "PLL") if args.family == "both" else (args.family,)
    rows = run(args.moveset, args.depth, args.forward, fams,
               max_states=args.max_states)
    store(rows, args.out)
    if args.json:
        with open(args.json, "w") as fh:
            json.dump(rows, fh, indent=1)

    solved = [r for r in rows if r["length"] is not None]
    proven = [r for r in solved if r["optimal"]]
    print(f"\n{len(proven)}/{len(rows)} cases proven optimal under "
          f"{args.moveset} ({len(solved) - len(proven)} more solved but not "
          f"proven); all verified: {all(r['verified'] for r in solved)}")
    if solved:
        hist: dict[int, int] = {}
        for r in proven:
            hist[r["length"]] = hist.get(r["length"], 0) + 1
        print("length histogram:", dict(sorted(hist.items())))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
