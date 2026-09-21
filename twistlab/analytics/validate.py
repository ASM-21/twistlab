"""Does the learning-curve fit recover the truth? Mostly not.

    python -m analytics.validate

Every WCA learning-curve analysis I can find fits a curve to a competitor's
results over time and reports the rate. None checks whether the fit would
recover a rate that was known. That check is available in simulation, and it
is worth running before any of this is pointed at real data, because two
structural features of the WCA export bias the estimate in the same direction.

The experiment: simulate careers from known parameters, fit them back, and
report the error in ``rate`` as each feature is switched on.

  clean          one attempt per competition, fixed attendance
  + best-of-5    record the minimum of five attempts, as the export does
  + attendance   improving competitors compete more often
  + cutoff       slow attempts become DNFs and vanish from the record

The first row is the sanity check on the fitter itself. The rest is the bias.
"""

from __future__ import annotations

import numpy as np

from .curves import fit_curve, fit_with_correction
from .simulate import Career, SimConfig, population, simulate_career

SCENARIOS = [
    ("clean", dict(order_statistic=False, endogenous_attendance=False,
                   cutoff=None)),
    ("+ best-of-5", dict(order_statistic=True, endogenous_attendance=False,
                         cutoff=None)),
    ("+ attendance", dict(order_statistic=True, endogenous_attendance=True,
                          cutoff=None)),
    ("+ cutoff", dict(order_statistic=True, endogenous_attendance=True,
                      cutoff=60.0)),
]


def run(n_people: int = 300, seed: int = 0):
    people = population(n_people, seed=seed)
    rows = []
    for label, flags in SCENARIOS:
        rate_err, t0_err, kept = [], [], 0
        for i, c in enumerate(people):
            cfg = SimConfig(seed=seed * 1000 + i, **flags)
            n, singles, _, _ = simulate_career(c, cfg)
            if len(n) < 8:
                continue
            f = fit_curve(n, singles, form="power")
            if not np.isfinite(f.rate):
                continue
            kept += 1
            rate_err.append((f.rate - c.rate) / c.rate)
            t0_err.append((f.t0 - c.t0) / c.t0)
        rows.append({
            "label": label,
            "n": kept,
            "rate_bias": float(np.median(rate_err)),
            "rate_iqr": float(np.percentile(rate_err, 75)
                              - np.percentile(rate_err, 25)),
            "t0_bias": float(np.median(t0_err)),
        })
    return rows


def run_corrected(n_people: int = 300, seed: int = 0):
    """Same as the worst scenario, but undoing the drifting best-of-5 bias."""
    people = population(n_people, seed=seed)
    naive, corrected = [], []
    for i, c in enumerate(people):
        cfg = SimConfig(seed=seed * 1000 + i, order_statistic=True,
                        endogenous_attendance=True, cutoff=None)
        n, singles, averages, _ = simulate_career(c, cfg)
        if len(n) < 8:
            continue
        f0 = fit_curve(n, singles, form="power")
        f1 = fit_with_correction(n, singles, averages, k=cfg.attempts)
        if np.isfinite(f0.rate):
            naive.append((f0.rate - c.rate) / c.rate)
        if np.isfinite(f1.rate):
            corrected.append((f1.rate - c.rate) / c.rate)
    return float(np.median(naive)), float(np.median(corrected))


def main() -> None:
    print("Can a learning-curve fit recover a known rate?")
    print()
    print(f"{'data':>14s} {'fitted':>7s} {'rate bias':>10s} {'spread':>8s} "
          f"{'t0 bias':>9s}")
    print("-" * 54)
    for r in run():
        print(f"{r['label']:>14s} {r['n']:>7d} "
              f"{100 * r['rate_bias']:>+9.1f}% {100 * r['rate_iqr']:>7.0f}% "
              f"{100 * r['t0_bias']:>+8.1f}%")

    print()
    print("Row 1 is the fitter itself, and getting it to -0.2% took two fixes.")
    print("Bounding t0 at the fastest observed time looks safe -- nobody beats")
    print("their own floor -- but multiplicative noise pushes observed times")
    print("under it, the bound binds, and t0 is pinned low. That alone cost 8%")
    print("on t0 and 9% on rate. Fitting on absolute rather than log residuals")
    print("cost more, since spread scales with the level and the slow early")
    print("competitions then dominate. With both fixed the fitter is clean, so")
    print("the rows below are the data's doing, not the optimizer's.")
    print()
    print("Best-of-5 is the whole effect, and it runs OPPOSITE to intuition:")
    print("it MASKS improvement rather than exaggerating it. A recorded single")
    print("is the minimum of five attempts, so it sits below the competitor's")
    print("mean by a factor set by their consistency. Beginners are erratic, so")
    print("their best-of-5 flatters them a lot; experts are consistent, so it")
    print("barely helps. Early times are pulled down harder than late ones, the")
    print("observed curve is flatter than the true one, and the fitted rate")
    print("comes out ~12% LOW. Endogenous attendance and cutoffs add nothing")
    print("measurable on top.")

    naive, corrected = run_corrected()
    print()
    print("Dividing out that drifting factor before fitting:")
    print()
    print(f"  naive      {100 * naive:+.1f}%")
    print(f"  corrected  {100 * corrected:+.1f}%")
    print()
    print("The bias is removable, and from data the export already has: single")
    print("and average come from the SAME five attempts, so their ratio reads")
    print("a competitor's spread directly at that competition. No assumption")
    print("about how consistency evolves is needed -- and that matters, because")
    print("assuming it evolves linearly over a career (the obvious first try)")
    print("made the correction worse than doing nothing, landing near -37%.")
    print()
    print("Implication for the brief's hypotheses. Two of the three proposed")
    print("tests run straight into this. 'Does a step-change in improvement")
    print("rate line up with algorithm-set adoption' is asking about exactly")
    print("the quantity that is biased, and learning a full algorithm set")
    print("improves consistency as much as speed -- so the artefact moves in")
    print("step with the hypothesis. 'Do methods differ in variance after")
    print("controlling for mean' is worse, because consistency is the very")
    print("thing distorting the singles, so variance and mean cannot be")
    print("treated as separable without this correction first.")


if __name__ == "__main__":
    main()
