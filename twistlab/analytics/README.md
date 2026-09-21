# analytics

Learning-curve estimation for WCA result histories, and a reason to distrust
the obvious version of it.

```
python -m twistlab.analytics.validate
```

## The data situation, first

The WCA export is the intended input. The current release is
`WCA_export_v2_205_20260724T000021Z` (24 July 2026, 351MB TSV / 363MB SQL),
served from `worldcubeassociation.org`, which is not reachable from this
sandbox. So nothing here has been run against real results, and the numbers
below are recovery statistics from simulation, not findings about cubers.

Two things worth knowing before pointing this at the real export:

**The schema changed under v2.** `results.value1`..`value5` are gone, replaced
by a separate `result_attempts` table; table names moved to snake_case;
`persons.id` became `persons.wca_id`; `competitions.wcaDelegate` became
`competitions.delegates`. Most existing WCA analysis code, including the
community repos, targets v1 and will break or silently mis-read. Per-attempt
data is what the correction below needs, so this matters here specifically.

**There is no method label.** The brief already flags this and it is worth
restating: the export records times, not whether someone solves CFOP or Roux.
Any method comparison is inferring the independent variable from the dependent
one.

## The finding

Every WCA learning-curve analysis I can find fits a curve to results over time
and reports the rate. None checks whether the fit would recover a rate that
was known. That check is only available in simulation, so `simulate.py`
generates careers from known parameters and `validate.py` fits them back.

| data | fitted | rate bias | spread | t0 bias |
|---|---|---|---|---|
| clean | 300 | -0.2% | 48% | -1.3% |
| + best-of-5 | 300 | -12.3% | 35% | -12.7% |
| + attendance | 300 | -11.8% | 31% | -12.7% |
| + cutoff | 300 | -12.2% | 31% | -12.7% |

**Best-of-5 is the entire effect, and it runs opposite to intuition: it masks
improvement rather than exaggerating it.** A recorded single is the minimum of
five attempts, so it sits below the competitor's mean by a factor set by their
consistency. Beginners are erratic, so their best-of-5 flatters them a lot;
experts are consistent, so it barely helps. Early times are pulled down harder
than late ones, the observed curve is flatter than the true one, and the
fitted rate comes out about 12% low. The asymptote `t0` is understated by a
similar margin. Endogenous attendance and cutoffs add nothing measurable on
top, which was itself a surprise: selection effects were the thing I expected
to dominate.

## The correction

Single and average come from the *same* five attempts, so their ratio measures
a competitor's spread directly at that competition. Inverting that ratio gives
consistency per competition, which gives the best-of-5 discount, which divides
out:

```
naive      -11.8%
corrected   +1.1%
```

The first version of this correction assumed consistency improves linearly
over a career. That is wrong — consistency tracks the power-law decay, so a
linear assumption over-corrects mid-career — and it made things worse than
doing nothing, landing near -37%. Inferring spread per competition from the
data needs no assumption about how it evolves. This is the reason the v2
`result_attempts` change matters: the correction depends on per-competition
single and average both being present.

## Getting the fitter honest

The clean-data row is -0.2% only after two fixes, both of which looked right:

**Do not cap `t0` at the fastest observed time.** Nobody is slower than their
own floor, so bounding `t0 <= min(y)` seems free. It is not: multiplicative
noise pushes observed times below the true floor, the bound binds, and `t0` is
pinned low. Cost, measured: 8% on `t0`, 9% on `rate`.

**Fit log residuals, not absolute ones.** Solve-time spread scales with the
level, so absolute least squares lets the slow early competitions dominate.
This is not log-linearizing the model, which stays nonlinear because of the
floor.

Both have regression tests. Without them the pipeline reports a confident
number that is wrong by more than the effect it is looking for.

## What this means for the brief's hypotheses

Two of the three proposed tests run straight into this.

*Does a step-change in improvement rate line up with algorithm-set adoption?*
asks about precisely the biased quantity, and learning a full algorithm set
improves consistency as much as speed — so the artefact moves in step with the
hypothesis and will manufacture the step being looked for.

*Do methods differ in variance after controlling for mean time?* is worse:
consistency is the very thing distorting the singles, so variance and mean
cannot be treated as separable without correcting first.

*Is there a plateau near the world-record boundary?* is the safest of the
three, since it concerns `t0` rather than `rate` — but `t0` is understated by
13% naive, so the plateau will appear lower than it is.

## Status

The estimator is validated; the pipeline has never seen real data. The next
step is a v2 loader (TSV zip → per-competitor series of competition date,
single, average) and a rerun of `validate.py` against a held-out slice of real
histories to check the residual structure matches the simulator's assumptions,
particularly lognormality of attempt times, which is assumed here and is
testable directly from `result_attempts`.
