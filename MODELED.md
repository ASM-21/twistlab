# Modeled results

**Not citable as findings about the world.** Everything on this page comes
from simulated data or an uncalibrated model, and every results file behind it
carries a provenance field saying so (`results/modeled.json`). The build
refuses to let these figures appear in [FINDINGS.md](FINDINGS.md). They are
kept because each one says something checkable about a *method*, and because
each has a concrete path to becoming a real finding.

---

## M1. A best-of-five single biases fitted learning rates, in simulation

**Substitution.** Real WCA results were unreachable (see the blocker in the
README), so `twistlab/analytics/simulate.py` generates careers from known
parameters and fits them back. Nothing here is observed data.

| generated data | fitted learning-rate bias |
|---|---|
| one attempt per competition | -0.2% |
| best of five attempts, as the WCA records a single | -12.3% |

Under the model, a recorded single is the minimum of five attempts, so it sits
below a competitor's mean by an amount set by their consistency. If beginners
are more erratic than experts, early singles are flattered more than late
ones and the fitted rate comes out low. Correcting with the single-to-average
ratio, which comes from the same five attempts, moves the bias from
-11.8% to +1.1%.

**What this does not show.** Whether real cubers' consistency changes over a
career the way the model assumes. That premise is the whole mechanism and it
is untested. **What would make it real:** the per-competition WCA export, and
a check that attempt times are roughly lognormal, which the export's
per-attempt table can test directly.

---

## M2. An uncalibrated grip model finds no robust execution-time win among shorter algorithms

**Model notice.** `twistlab/ergonomics/model.py` has seven timing parameters
set to plausible values, not fitted ones. The grip-state dynamic program is a
reimplementation of prior community work (see LITERATURE.md), not a new
method.

`twistlab/algdb/` proves 9 taught PLL algorithms beatable on move count. With
every model parameter perturbed by up to 50% across 400 samples, 0 of the
9 shorter algorithms is a robust execution-time win: 2 are robustly slower
than the taught algorithm and 7 are undecided.

**What would make it real:** a few hundred timed executions to fit the seven
parameters, or scoring the same pairs with trangium's Movecount Coefficient
Calculator, the community's standard, and comparing verdicts.

---

## M3. Projections to puzzles too large to enumerate

`twistlab/solvers/diameter/project.py` projects the demigod bound to the
4x4x4, 5x5x5 and Megaminx using Hirata's coupon-collector recursion, after
checking that recursion's predicted means against every exact mean available.
The projections are model outputs and are not quoted here; run the script to
see them with their stated bias correction.
