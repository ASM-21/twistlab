"""Guard the prose the way the tests guard the code.

    python scripts/check_claims.py        # exit 1 on any violation

Five checks, each of which has a test that injects the failure it catches
(tests/test_claims_guard.py):

1. DRIFT. Every figure the README and FINDINGS.md quote is rendered here from
   results/*.json and must appear verbatim. Change a number in results and
   the prose fails; change it in prose and it fails.
2. CAVEATS. Required scope statements must still be present.
3. OVERCLAIMS. Banned phrases may appear only inside "> " quotations, which is
   how superseded or retracted wording is shown.
4. PROVENANCE. Figures on the findings page must come from exact,
   deterministic or published results; no modeled figure may appear there, and
   every results file must declare its provenance.
5. STRUCTURE. Finding 6 asserts that its structural cross-checks passed (the
   product prediction, the cover inequalities, the published group orders);
   if a rebuild of results/dmu_large.json says otherwise, the prose is stale.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXACT = {"exact_bfs", "exact_search", "exact_group_theory", "deterministic",
         "artifact_hash", "published_bound"}
BANNED = ["falls monotonically", "first published", "first-ever", "novel",
          "groundbreaking", "proves that", "definitively", "we discovered"]
CAVEATS = {
    "FINDINGS.md": ["not a function of size", "is a lower bound",
                    "all six axis assignments", "measured demonstration",
                    "file integrity, not", "The claim is not falsified",
                    "not a sample of competition scrambles",
                    "size is not sufficient",
                    "not an estimate of D/mu on large puzzles in general",
                    "not checked against a published value"],
    "README.md": ["never run on real WCA data", "not citable",
                  "rescoped in place", "retracted"],
    "MODELED.md": ["Not citable as findings about the world", "Substitution",
                   "Model notice"],
}


def load(root: pathlib.Path) -> dict:
    return {p.stem: json.loads(p.read_text())
            for p in (root / "results").glob("*.json")}


def expected(r: dict) -> dict[str, list[str]]:
    d, e, dec, vt, ob, m = (r["dmu"], r["eo"], r["decomposition"], r["vt"],
                            r["obtm54"], r["modeled"])
    L = r["dmu_large"]
    ch, cq, pr = L["cover_htm"], L["cover_qtm"], L["product"]
    large = [f"| {x['label']} | {x['states']:,} | {x['D']} | {x['mu']:.3f} | "
             f"{x['D_over_mu']:.3f} |" for x in L["rows"]]
    rows = {x["label"]: x for x in d["rows"]}
    aa, fa, it = e["all_axes"], e["fixed_axis"], ob["integrity"]
    py, c2 = dec["rows"]
    shared = [f"{d['overshoot_min_pct']} to {d['overshoot_max_pct']} percent"]
    return {
        "FINDINGS.md": shared + [
            f"Across {d['exact_groups']} exactly enumerable groups",
            f"{d['exact_min']:.3f} and {d['exact_max']:.3f}",
            f"{d['spearman_logN_vs_ratio']:.2f} between log size",
            f"rises {d['increases_when_sorted_by_size']} times",
            f"{rows['2x2x2 HTM']['D_over_mu']:.3f} or {rows['2x2x2 QTM']['D_over_mu']:.3f}",
            f"{d['cube3_D_over_mu_lower_bound']:.3f} is a lower bound",
            f"{aa['k']}/{aa['n']} scrambles ({aa['pct']}%, 95% CI {aa['ci_lo']} to {aa['ci_hi']}%)",
            f"{aa['mean_gap']:.2f} moves on average and at most {aa['max_gap']}",
            f"({fa['k']}/{fa['n']}, {fa['pct']}%, 95% CI {fa['ci_lo']} to {fa['ci_hi']}%)",
            f"| {py['pad']:.2f} moves |", f"+{py['structural']} |", f"+{c2['structural']} |",
            f"{vt['H']:,}", f"{vt['masked_states']:,} enumerable states",
            f"{ob['outer_order']:,}",
            f"{it['present']} of {it['total']} present, {it['matching']} matching, "
            f"{it['mismatched']} mismatched",
        ] + large + [
            f"from {L['ratio_2x2_htm']:.3f} to {L['ratio_corners_htm']:.3f} in the half-turn",
            f"from {L['ratio_2x2_qtm']:.3f} to {L['ratio_corners_qtm']:.3f} in the quarter-turn",
            f"rises by {ch['mean_shift']} and {cq['mean_shift']} moves",
            f"total variation distance {ch['total_variation']} apart",
            f"{ch['index']} copies of each 2x2x2 state",
            f"rises by {pr['D_tipped'] - pr['D_tipless']} and the mean over all states by "
            f"{pr['mean_all_added']:.4f}",
            f"from {L['ratio_pyraminx']:.3f} to {L['ratio_pyraminx_tips']:.3f}, toward",
            f"from {L['spearman_before']:.2f} on {L['groups_before']} groups to "
            f"{L['spearman_after']:.2f} on {L['groups_after']} groups",
        ],
        "README.md": shared + [
            f"suboptimal in {aa['pct']}% of random scrambles (95% CI {aa['ci_lo']} to {aa['ci_hi']}%)",
            f"{d['exact_groups']} groups, up to {d['exact_max_states']:,} states",
            f"costs {py['structural']} to {c2['structural']} moves",
            f"a {ch['index']}-fold cover leaves it at {L['ratio_corners_htm']:.3f}, "
            f"an {L['rows'][0]['states'] // rows['Pyraminx']['states']}-fold product raises it to {L['ratio_pyraminx_tips']:.3f}",
        ],
        "MODELED.md": [
            f"{m['wca_bias_clean_pct']:+.1f}%", f"{m['wca_bias_best_of_5_pct']:+.1f}%",
            f"{m['wca_naive_pct']:+.1f}% to {m['wca_corrected_pct']:+.1f}%",
            f"{m['ergo_optimal_faster']} of the\n{m['ergo_candidates']}".replace("\n", " "),
        ],
        "CITATION.cff": shared + [f"suboptimal in {aa['pct']}% of random scrambles"],
        "pyproject.toml": [f"{d['overshoot_min_pct']}-{d['overshoot_max_pct']}%",
                           f"{aa['pct']}% of random scrambles"],
    }


def modeled_strings(r: dict) -> list[str]:
    m = r["modeled"]
    return [f"{m['wca_bias_best_of_5_pct']:+.1f}%", f"{m['wca_naive_pct']:+.1f}%",
            f"{m['wca_corrected_pct']:+.1f}%"]


def unquoted(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(">"))


def flat(text: str) -> str:
    return " ".join(text.split())


def check(root: pathlib.Path = ROOT) -> list[str]:
    errs: list[str] = []
    r = load(root)
    for name, data in r.items():
        if "provenance" not in data:
            errs.append(f"PROVENANCE results/{name}.json has no provenance field")
    for name in ("dmu", "eo", "decomposition", "vt", "obtm54", "dmu_large"):
        if r.get(name, {}).get("provenance") not in EXACT:
            errs.append(f"PROVENANCE results/{name}.json is not exact but is "
                        f"quoted in FINDINGS.md")
    if r.get("modeled", {}).get("provenance") in EXACT:
        errs.append("PROVENANCE results/modeled.json claims exact provenance")

    for fname, needles in expected(r).items():
        text = flat((root / fname).read_text())
        for n in needles:
            if flat(n) not in text:
                errs.append(f"DRIFT {fname}: expected '{n}' (from results/)")
    for fname, needles in CAVEATS.items():
        text = flat((root / fname).read_text())
        for n in needles:
            if n not in text:
                errs.append(f"CAVEAT {fname}: required text missing: '{n}'")
    for fname in ("README.md", "FINDINGS.md", "MODELED.md", "LITERATURE.md"):
        body = unquoted((root / fname).read_text()).lower()
        for b in BANNED:
            if b in body:
                errs.append(f"OVERCLAIM {fname}: '{b}' outside a quotation")
    L = r.get("dmu_large", {})
    lines = [l.strip() for l in (root / "FINDINGS.md").read_text().splitlines()]
    for row in L.get("rows", []):
        want = (f"| {row['label']} | {row['states']:,} | {row['D']} | "
                f"{row['mu']:.3f} | {row['D_over_mu']:.3f} |")
        for l in lines:
            if l.startswith(f"| {row['label']} |") and not l.startswith(want):
                errs.append(f"DRIFT FINDINGS.md: table row '{l[:60]}' does not "
                            f"match results/dmu_large.json")
    checks = {"product prediction": L.get("product", {}).get("exact_match")}
    for key in ("cover_htm", "cover_qtm"):
        c = L.get(key, {})
        checks[f"{key} D inequality"] = c.get("D_inequality_holds")
        checks[f"{key} mean inequality"] = c.get("mean_inequality_holds")
    for row in L.get("rows", []):
        checks[f"{row['label']} published order"] = row.get("order_matches_published")
    for what, ok in checks.items():
        if ok is not True:
            errs.append(f"STRUCTURE results/dmu_large.json: {what} did not pass, "
                        f"but FINDINGS.md finding 6 says it did")
    findings = flat(unquoted((root / "FINDINGS.md").read_text()))
    for s in modeled_strings(r):
        if s in findings:
            errs.append(f"PROVENANCE FINDINGS.md quotes modeled figure '{s}'")
    return errs


if __name__ == "__main__":
    problems = check()
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s)" if problems else "claims check passed")
    sys.exit(1 if problems else 0)
