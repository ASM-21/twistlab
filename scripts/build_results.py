"""Rebuild every results file that the prose quotes.

    python scripts/build_results.py            # all sections
    python scripts/build_results.py obtm vt    # named sections only

Each file carries a top-level "provenance" field. FINDINGS.md may only quote
results whose provenance is exact or published; scripts/check_claims.py
enforces that. Modeled figures live in results/modeled.json and are quoted
only from MODELED.md.

The EO sweep is the one slow result (~15 minutes); it is extended in resumable
chunks with `python -m twistlab.fmc.axes` and summarised here.
"""

from __future__ import annotations

import json
import math
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RES = ROOT / "results"
EXACT = {"exact_bfs", "exact_search", "exact_group_theory", "deterministic",
         "artifact_hash", "published_bound"}


def put(name: str, data: dict) -> None:
    RES.mkdir(exist_ok=True)
    (RES / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"  wrote results/{name}.json  [{data['provenance']}]")


def dmu():
    from twistlab.solvers.diameter.sweep import build
    put("dmu", build())


def dmu_large():
    """Finding 6: three groups of 75-88 million states and their cross-checks."""
    from twistlab.solvers.diameter.large import build
    put("dmu_large", build())


def eo():
    from twistlab.fmc.axes import summarize
    put("eo", summarize())


def decomposition():
    """Structural excess vs Hoeffding pad on the two enumerable test puzzles.

    Deterministic given exact mu: pad = C * sqrt(ln(1/delta) / (2 s)).
    """
    rows = {r["label"]: r for r in json.loads((RES / "dmu.json").read_text())["rows"]}
    s, delta, out = 200_000, 1e-6, []
    for label, C in (("Pyraminx", 21.0), ("2x2x2 HTM", 22.0)):
        r = rows[label]
        pad = C * math.sqrt(math.log(1 / delta) / (2 * s))
        ceiling = math.floor(2 * r["mu"])
        bound = math.floor(2 * (r["mu"] + pad))
        out.append({"label": label, "D": r["D"], "mu": r["mu"], "C": C,
                    "pad": round(pad, 2), "ceiling": ceiling, "bound": bound,
                    "structural": ceiling - r["D"], "sampling": bound - ceiling})
    put("decomposition", {"provenance": "deterministic", "samples": s,
                          "delta": delta, "rows": out})


def vt():
    from twistlab.core import get_puzzle, puzzle_order
    from twistlab.solvers.demigod_bound.vertex_transitivity import (
        MaskedPuzzle, colour_stabilizer_is_normal, vertex_transitivity_report)
    g = puzzle_order(get_puzzle("4x4"), ["U", "R", "F", "D", "L", "B",
                                         "2U", "2R", "2F", "2D", "2L", "2B"])
    n = (math.factorial(7) * 3**7 // 3) * math.factorial(24) * (
        math.factorial(24) // math.factorial(4) ** 6)
    h = math.factorial(4) ** 6 // 2
    p = get_puzzle("2x2")
    mask = (0, 1, 2, 0, 1, 2)
    rep = vertex_transitivity_report(MaskedPuzzle(p, mask, ("U", "R", "F")), samples=8)
    normal, _ = colour_stabilizer_is_normal(p, mask, ("U", "R", "F"))
    put("vt", {"provenance": "exact_group_theory",
               "G_equals_24_N_H": g == 24 * n * h, "H": h,
               "masked_states": rep["n_states"],
               "masked_eccentricities": sorted(set(rep["eccentricity"].values())),
               "masked_vertex_transitive": rep["vertex_transitive"],
               "stabilizer_normal": normal})


def obtm():
    from twistlab.audit.obtm54 import (CUBE3_ORDER, SUPERCUBE_CENTRES,
                                       outer_subgroup_order, verify_certificates)
    order = outer_subgroup_order()
    prev = RES / "obtm54.json"
    old = json.loads(prev.read_text()) if prev.exists() else {}
    v = verify_certificates(os.environ.get("TWISTLAB_OBTM_UPSTREAM", ""))
    integ = ({"present": len(v["ok"]) + len(v["mismatched"]),
              "matching": len(v["ok"]), "mismatched": len(v["mismatched"]),
              "missing": len(v["missing"]),
              "total": len(v["ok"]) + len(v["mismatched"]) + len(v["missing"]),
              "layers_match": v["layers_match_published"]}
             if v["available"] else old.get("integrity"))
    put("obtm54", {"provenance": "exact_group_theory",
                   "outer_order": order,
                   "lift_exact": order == CUBE3_ORDER * SUPERCUBE_CENTRES,
                   "integrity": integ,
                   "integrity_provenance": "artifact_hash"})


def modeled():
    """Everything simulated or uncalibrated. Quoted only from MODELED.md."""
    from twistlab.analytics.validate import run, run_corrected
    from twistlab.ergonomics.robustness import sweep
    rows = run(n_people=300, seed=0)
    naive, corrected = run_corrected(n_people=300, seed=0)
    erg = sweep(n=400, spread=0.5, seed=0)
    put("modeled", {
        "provenance": "simulated_and_model_uncalibrated",
        "wca_bias_best_of_5_pct": round(100 * rows[1]["rate_bias"], 1),
        "wca_bias_clean_pct": round(100 * rows[0]["rate_bias"], 1),
        "wca_naive_pct": round(100 * naive, 1),
        "wca_corrected_pct": round(100 * corrected, 1),
        "ergo_candidates": len(erg),
        "ergo_taught_faster": sum(r["verdict"] == "taught faster" for r in erg),
        "ergo_undecided": sum(r["verdict"] == "UNDECIDED" for r in erg),
        "ergo_optimal_faster": sum(r["verdict"] == "optimal faster" for r in erg),
    })


SECTIONS = {"dmu": dmu, "dmu_large": dmu_large, "eo": eo, "decomposition": decomposition, "vt": vt,
            "obtm": obtm, "modeled": modeled}

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(SECTIONS)):
        SECTIONS[name]()
