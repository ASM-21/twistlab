"""Which conclusions survive the fact that the model is not calibrated?

    python -m ergonomics.robustness

The parameters in ``model.py`` are plausible seconds, not fitted ones, because
published per-algorithm timings are not reachable from this sandbox. So no
single predicted time here means anything.

Comparative claims can still be salvaged, but only the ones that do not depend
on the parameter values. This samples the parameter space and reports, for each
head-to-head, the fraction of samples in which the shorter algorithm is also
the faster one. A verdict near 0 or 1 is a property of the algorithms; a
verdict near 0.5 is a property of the guesses, and gets reported as undecided.

The distinction matters for the headline case. The 13-move Na-perm beats the
taught 21-move version by 0.12s at default parameters, which sounds like a
result until you notice 0.12s is smaller than the effect of nudging the regrip
cost. Move count said "8 moves better" and the default parameters said "barely
better"; the sweep says which of those to believe.
"""

from __future__ import annotations

import random
from dataclasses import fields

from .model import DEFAULT, Params, execute
from .rank import rank


def sample_params(rng: random.Random, spread: float = 0.5) -> Params:
    """Perturb every parameter multiplicatively, independently."""
    kw = {}
    for f in fields(Params):
        base = getattr(DEFAULT, f.name)
        kw[f.name] = base * rng.uniform(1.0 - spread, 1.0 + spread)
    return Params(**kw)


def sweep(n: int = 400, spread: float = 0.5, seed: int = 0) -> list[dict]:
    rows = rank(DEFAULT)
    pairs = [(r["name"], r["case"], r["taught"], r["optimal"],
              r["taught_moves"], r["opt_moves"]) for r in rows
             if r["opt_moves"] < r["taught_moves"]]
    if not pairs:
        return []

    rng = random.Random(seed)
    wins = {name: 0 for name, *_ in pairs}
    margins = {name: [] for name, *_ in pairs}
    for _ in range(n):
        p = sample_params(rng, spread)
        for name, _case, taught, optimal, _tm, _om in pairs:
            ta = execute(taught, p).seconds
            oa = execute(optimal, p).seconds
            margins[name].append(oa - ta)
            if oa < ta:
                wins[name] += 1

    out = []
    for name, case, taught, optimal, tm, om in pairs:
        frac = wins[name] / n
        m = margins[name]
        out.append({
            "name": name, "case": case, "moves_saved": tm - om,
            "frac_faster": frac,
            "median_margin": sorted(m)[len(m) // 2],
            "verdict": ("optimal faster" if frac > 0.9 else
                        "taught faster" if frac < 0.1 else "UNDECIDED"),
        })
    return out


def main() -> None:
    print("Do the move-count wins survive an uncalibrated cost model?")
    print("(400 parameter samples, every parameter perturbed +/-50%)")
    print()
    print(f"{'alg':10s} {'case':7s} {'saved':>6s} {'faster':>8s} "
          f"{'margin':>9s}  verdict")
    print("-" * 60)
    rows = sweep()
    if not rows:
        print("no algdb database found; run `python -m algdb.build` first")
        return
    for r in sorted(rows, key=lambda x: -x["moves_saved"]):
        print(f"{r['name']:10s} {r['case']:7s} {r['moves_saved']:>6d} "
              f"{100 * r['frac_faster']:>7.0f}% "
              f"{r['median_margin']:>+8.2f}s  {r['verdict']}")

    decided = [r for r in rows if r["verdict"] != "UNDECIDED"]
    faster = [r for r in decided if r["verdict"] == "optimal faster"]
    print()
    print(f"{len(decided)}/{len(rows)} verdicts are robust to the parameters; "
          f"{len(faster)} favour the shorter algorithm.")
    print()
    print("Read the 'saved' column against the verdict. Move count and")
    print("predicted time are close to uncorrelated here: the case that saves")
    print("the most moves is not the case with the most robust time win.")
    print()
    print("What this licenses: the ranking, not the numbers. Rows marked")
    print("UNDECIDED need real timing data to resolve, and that is the single")
    print("thing this module is missing -- the model structure is done and its")
    print("parameters are seven scalars that a few hundred timed executions")
    print("would pin down.")


if __name__ == "__main__":
    main()
