# solvers/diameter

Whether the "demigod number" method is worth running on the 4x4x4, answered
before building the 4x4 pipeline.

```
python -m twistlab.solvers.diameter.study     # exact BFS + model validation
python -m twistlab.solvers.diameter.project   # projection to 4x4x4, 5x5x5, Megaminx
python -m twistlab.solvers.diameter.pipeline  # full pipeline vs exact ground truth
python -m twistlab.solvers.diameter.budget    # what a Megaminx run would cost
```

BFS results are cached in `_bfs_cache.json`, so the first `study` run takes a
few minutes and later ones are instant. `project` consumes `_validation.json`
written by `study`, so the bias corrections it applies are measured rather
than assumed.

## The method

Merino & Subercaseaux (FUN 2026, arXiv:2501.00144) bound the diameter of a
vertex-transitive graph by `D < 2*mu`, where `mu` is the mean distance from
the identity, then estimate `mu` by sampling states, solving each with a
strong solver, and applying Hoeffding. On the 3x3x3 this returns 36.

Three corrections to how this was framed in the project brief, all of which
change what the work would involve:

**The bound is not rigorous.** The paper is explicit that its result has "an
intermediate epistemic status between a theorem and a heuristic." The claim
is `P(D >= 36) < 10^-10` under sampling assumptions, in the same family as a
probabilistic primality test. Worth stating accurately in any writeup.

**Random walks are the wrong sampler.** The brief calls for near-uniform
sampling via long random walks with mixing verified by autocorrelation. The
paper does not do this and does not need to: the Fundamental Theorem of
Cubology characterizes valid states by three parity/orientation constraints,
so you reassemble the cube uniformly at random and repair it with three fixed
operations, giving *exactly* uniform samples in one shot. On the 4x4x4 this is
easier still: wings are distinguishable and unorientable and there is no
parity divisor in the state count, so the sampler is a random corner
permutation with the usual twist constraint, a free `24!` wing permutation,
and a free center arrangement. Mixing analysis is work that buys nothing.

**The 4x4x4 does have upper bounds.** The brief says there is "no rigorous
upper bound at all." Constructive bounds from complete solving methods have
been reported for years, in the 67 to 82 range depending on metric (block
turns, single-layer turns, face turns). Any complete method yields one. The
counting lower bound is also metric-dependent; the commonly cited figure is
32 in a single-layer metric, not 31 to 33.

## What we measured

The paper validates on the 3x3x3 alone, so the looseness of the `D < 2*mu`
step on puzzle Cayley graphs is uncharacterized. `exact.py` runs a complete
BFS on every puzzle group small enough to enumerate and computes exact `D` and
exact `mu`, so the slack is measured rather than assumed.

| puzzle | states | D | mu | D/mu | 2mu | excess |
|---|---|---|---|---|---|---|
| 3x3x3 square-turn | 663,552 | 15 | 10.134 | 1.480 | 20 | +5 |
| Pyraminx (no tips) | 933,120 | 11 | 7.795 | 1.411 | 15 | +4 |
| Skewb | 3,149,280 | 11 | 8.364 | 1.315 | 16 | +5 |
| 2x2x2 HTM | 3,674,160 | 11 | 8.756 | 1.256 | 17 | +6 |
| 2x2x2 QTM | 3,674,160 | 14 | 10.666 | 1.313 | 21 | +7 |
| 3x3x3 HTM* | 4.33e19 | 20 | 18.319 | 1.092 | 36 | +16 |

Every diameter is reproduced from scratch and matches its published value
(Pyraminx 11, Skewb 11, 2x2x2 11/14, 3x3x3 square-turn 15), so `mu` is exact,
not sampled. \*3x3x3 `mu` is the paper's solver-mean, an upper bound on the
true mean, so its `D/mu` is a lower bound and its excess is understated.

`2mu` is what the method returns given a *perfect* solver and zero sampling
error. It is the method's ceiling, not a run quality issue.

## The finding

**Rescoped.** An earlier version of this section said D/mu falls monotonically
toward 1 as the group grows. On five groups that looked true. `sweep.py` adds
six more exactly enumerable groups chosen to vary size and branching
independently, and the claim failed: sorted by size, D/mu rises three times,
and the same 2x2x2 group gives 1.256 or 1.313 depending only on the metric.

What survives, stated in FINDINGS.md finding 1 and checked against
`results/dmu.json`: across 14 exact groups D/mu stays between 1.255 and 1.481,
so the demigod bound overshoots by 35 to 59 percent even with a perfect solver;
there is a tendency to fall with size (Spearman -0.61) but not a law; and the
only large group with a known diameter, the 3x3x3, sits at 1.092 or above.
(Those figures were 11 groups, 1.256 and -0.70 before finding 6 added the
three groups below.)

## Above ten million states (finding 6)

`coord.py` replaces sticker arrays with a dense integer index built from the
piece decomposition in `twistlab/core/pieces.py`, so a ~10^8-state group fits
in a one-byte depth array. `large.py` runs it on three groups chosen to grow
a smaller group in a known way:

```
python -m twistlab.solvers.diameter.large     # ~80 s cold, instant from cache
```

| group | states | D | D/mu | structure |
|---|---|---|---|---|
| Pyraminx with tips | 75,582,720 | 15 | 1.434 | tipless Pyraminx x four triangles |
| 3x3x3 corners HTM | 88,179,840 | 11 | 1.255 | 24-fold cover of the 2x2x2 HTM |
| 3x3x3 corners QTM | 88,179,840 | 14 | 1.312 | 24-fold cover of the 2x2x2 QTM |

The product's whole depth distribution is predicted exactly by convolution
and the BFS matches it; the cover satisfies the inequalities a quotient
forces (no state closer to solved than its image). The engine itself is
checked by reproducing six finding-1 rows count for count. What it shows: a
24-fold cover leaves D/mu unchanged to three decimals, and an 81-fold product
raises it. Size is not sufficient to tighten the bound.

The concentration argument below is still the reason to expect the bound to
be loose on large puzzles, but it is an argument, not a measured trend.

## Where the slack actually goes

`pipeline.py` runs the real pipeline -- uniform sampling, per-state solving,
Hoeffding, doubling -- on puzzles where the answer is known, with the solver
being a lookup in the complete distance table so it is optimal by
construction. That isolates the statistical layer.

```
Pyraminx    D=11   bound 15   structural +4   sampling +0
2x2x2 HTM   D=11   bound 17   structural +6   sampling +0
```

At 200,000 samples the Hoeffding term is 0.15 moves and vanishes entirely
after flooring. The chi-square of the sampled distance distribution against
the exact one is 8.1 on 9 dof, so the sampler is uniform. **Every move of
slack comes from the factor-of-2 step, none from sampling.** On the 4x4x4 the
structural term is about +31 and the solver term about +47, so the statistical
layer the brief was built around is the one part of this that was never the
problem.

### The sampler

`sampler.py` constructs uniform states directly from the parity and
orientation-sum constraints, in one shot, with no mixing argument. Beyond
being simpler than random walks it is safer: an unmixed walk stays biased
toward solved, which pulls the sample mean *down* and the bound with it, i.e.
the unsafe direction.

Each sampler is validated two ways. The spec's implied cardinality must equal
the puzzle's known order -- which needs no enumeration and so covers Megaminx
at 1.007e68 exactly -- and on enumerable puzzles every sampled state must be
reachable with the level distribution matching the exact one.

That first check earns its keep. A Pyraminx vertex turn rotates the tip along
with its axial, so with no tip moves in the generator set the two are locked:
3^4 free twists, not 3^8. Sampling them independently put **99% of samples
outside the group** (2959 of 3000) while still looking healthy on every
summary statistic. The membership test caught it immediately.

## What a Megaminx run would cost

`budget.py` prices the one target that survives. Sample complexity is
`C^2 ln(1/delta) / (2 eps^2)`, where `C` is an a-priori diameter bound:

| C | eps=0.5 | eps=1.0 | eps=2.0 |
|---|---|---|---|
| 100 | 460,518 | 115,130 | 28,783 |
| 200 | 1,842,069 | 460,518 | 115,130 |
| 300 | 4,144,654 | 1,036,164 | 259,041 |

A few million solves: hours on one machine even at the conservative end. The
sampling is not the hard part and never was. What gates the result:

1. **A solver averaging under ~50 moves.** The bound is `2 * (solver mean)`,
   so a solver averaging 150 -- roughly where reduction methods sit --
   certifies 300 against an estimated diameter of 53, i.e. nothing.
2. **A published `C` at all.** No a-priori diameter bound exists for the
   Megaminx, and without one there is no Hoeffding step. Deriving one from a
   complete method is a prerequisite and a publishable constant in itself.
3. **A two-stage analogue.** Merino & Subercaseaux swap `C=205` for `C=20` on
   states their solver handles quickly, which is what makes their sample count
   tractable. That needs the solver from (1) first.

Ordering: solver, then `C`, then sampling. The sampler is done and validated,
so it is off the critical path.

## Where the error actually comes from

The bound loses accuracy in three separate places, and they are worth keeping
apart because the brief invested in the cheapest one:

```
structural   floor(2*mu) - D     the factor-of-2 step
sampling     the Hoeffding pad   C * sqrt(ln(1/delta) / 2s)
solver       solver mean - mu    suboptimal solutions inflate the estimate
```

`pipeline.py` runs the real pipeline end to end on puzzles we can enumerate,
with the "solver" being a lookup in the complete distance table. That pins the
solver term to exactly zero, so whatever remains is sampling:

| puzzle | D | bound | structural | sampling |
|---|---|---|---|---|
| Pyraminx | 11 | 15 | +4 | +0 |
| 2x2x2 HTM | 11 | 17 | +6 | +0 |

At 200k samples the Hoeffding pad is 0.12 to 0.15 moves and the empirical
depth histogram is consistent with the exact one by chi-square. **Sampling
contributes nothing.** Holding it fixed and degrading the solver instead:

| solver | mean | bound | vs D=11 |
|---|---|---|---|
| optimal | 7.801 | 15 | +4 |
| +1 on 30% of states | 8.096 | 16 | +5 |
| +2 on 50% | 8.805 | 17 | +6 |
| +3 on 100% | 10.794 | 21 | +10 |

Every move of average solver overshoot costs exactly two moves of bound. That
is the entire arithmetic of the 4x4x4 failure: the best published solver
averages 65 where mu is ~41, handing back ~48 moves before the factor-of-2
step is even applied.

## Sampling

`sampler.py` constructs uniform states directly from the permutation-parity
and orientation-sum constraints, rather than walking randomly and arguing
about mixing. The direction of that choice matters: an unmixed walk stays
biased toward solved, which pulls the sample mean *down* and the bound with
it, which is the unsafe direction.

Each sampler is checked two ways. Support size must equal the group order from
Schreier-Sims, which is the only check available on the Megaminx and which it
passes exactly (30!·20!·2^29·3^19/4 = 1.007e68). And every sampled state must
lie in the fully enumerated reachable set.

The second check earned its keep. The Pyraminx tips rotate in lockstep with
their axials when no tip moves are in the generator set, so twisting them
independently gives 3^8 instead of 3^4 states. Support-size and distinct-count
checks both looked healthy; the membership test showed **99% of samples were
unreachable**.

## Recommendation

Do not build the 4x4x4 demigod pipeline as specified. It cannot beat what is
already known, and the gap is structural rather than a matter of more compute.

Three redirections that survive the analysis:

1. **The tightness study above is itself the contribution.** It answers a
   question the paper leaves open, and the table is already reproducible in
   about a minute. Natural extension: Pyraminx with tips (7.6e7) and the
   remaining 2x2x2 metrics, which would add points in the gap between 3e6 and
   4e19 and let the `D/mu` trend be fit rather than eyeballed.
2. **Megaminx is the honest target for a probabilistic estimate**, not the
   4x4x4. It is a genuine Cayley graph, its diameter is open, and no
   constructive bound is well established. `sampler.py`, `pipeline.py` and
   `budget.py` work that path out in full; see below.
3. **Attack `D < 2*mu` instead of the sampling.** The factor of 2 is what
   costs 16 moves on the 3x3x3 and would cost ~37 on the 4x4x4. Puzzle graphs
   are far more structured than generic vertex-transitive graphs, and a bound
   exploiting the concentration we measured, rather than only the triangle
   inequality, is where the remaining value sits.

## Note on project #3

The brief proposes implementing DeepCubeA/EfficientCube-style approximate
value iteration for the 4x4x4 as a novel artifact. That has been done and
superseded. CayleyPy reports >98% optimality on the 3x3x3 against DeepCubeA's
60.3% and EfficientCube's 69.6%, is the first ML solver to go beyond the
3x3x3, and beats the top Kaggle Santa 2023 entries on 3x3x3, 4x4x4 and 5x5x5.
Their pipeline trains a diffusion-distance estimator on random walks and runs
batched GPU beam search, which is a different and cheaper recipe than AVI plus
weighted A*. Reimplementing AVI would reproduce a beaten baseline; benchmarking
against or building on the released CayleyPy weights would not.

---

## Addendum: the hypothesis may not even hold on the 4x4x4

A parallel session left `twistlab/solvers/demigod_bound/` in the workspace, raising a
problem I had missed and which is sharper than the looseness argument above.

`D < 2*mu` requires the graph to be **vertex-transitive**. The paper gets that
free from "every Cayley graph is vertex-transitive" (their Lemma 3). That step
needs every piece to be distinguishable, which holds for the 3x3x3 and fails
for the 4x4x4, whose four same-coloured centres per face are interchangeable.
Visible states are then cosets of the colour-preserving subgroup `H`, and the
graph is a Schreier coset graph. Those inherit vertex-transitivity only when
`H` is normal.

**`H` is not normal on the 4x4x4.** Our own group computation pins it down:

```
|G|  = 24 * N * (4!)^6 / 2     (exact, verified against Hirata's N = 7.401e45)
|H|  = (4!)^6 / 2 = 95,551,488
```

so reachable centre permutations form an index-2 subgroup of `(S4)^6`, which
still contains 3-cycles. Take `h` a 3-cycle of three U centres, so `h` is in
`H`. Take `g` moving one of those three centre pieces to another face. Then
`g h g^-1` 3-cycles two U centres and one F centre, which does not preserve
the colouring, so it is outside `H`. Hence `H` is not normal, and the usual
justification for vertex-transitivity is unavailable on every NxNxN with
N >= 4.

That removes the proof, not necessarily the property. So we tested the failure
mode directly on a puzzle small enough to enumerate: the 2x2x2 with opposite
face colours merged, which manufactures the same defect (indistinguishable
pieces) in 25,515 visible states.

```
distinct distance profiles : 9        (1 if vertex-transitive)
eccentricities             : 8 and 9  (constant if vertex-transitive)
colour stabilizer normal   : no
```

**The visible-state graph is provably not vertex-transitive.** Both of the
method's load-bearing facts break: `D <= 2*mu`, and Lemma 4's claim that the
mean distance from a fixed vertex equals the mean over all pairs.

In this instance the bound survives numerically, but for an unnerving reason:

```
mu measured from solved (what the method samples) : 6.409
per-vertex mean over 40 random vertices           : 5.599 to 5.811
D                                                 : 9
2 * mu_solved                                     : 12.82
```

The solved state is an *outlier*, further from everything than a typical
vertex, so sampling distances-from-solved overestimates the true mean and the
bound comes out conservative. That is luck, not a theorem. Nothing here fixes
the direction of the error, and a puzzle whose solved state sits closer to
average than typical would push the estimate the unsafe way.

This strengthens the recommendation rather than changing it. Project #1 as
specified is not merely loose on the 4x4x4; its central inequality is applied
outside its hypothesis. Two clean ways forward, both already visible above:

* **Prefer puzzles that really are Cayley graphs.** Megaminx, Pyraminx and
  Skewb have fully distinguishable pieces, so the theorem applies verbatim.
  This is also what the paper itself suggests, and it is why Megaminx remains
  the right target for a probabilistic estimate.
* **If the 4x4x4 is wanted anyway, work in the supercube.** Making centres
  distinguishable restores the Cayley property and the theorem with it, at the
  cost of bounding a different (larger) puzzle whose diameter upper-bounds the
  ordinary 4x4x4. That is a defensible framing; silently applying the ordinary
  4x4x4 is not.


---

## The Megaminx path, costed

`sampler.py` draws uniform states directly rather than by random walk. The
brief's mixing analysis is not just unnecessary, it is the wrong risk to
manage: an unmixed walk stays biased toward solved, which pulls the sample
mean of solve lengths *down* and the bound with it. That is the unsafe
direction. Direct construction removes the failure mode instead of bounding
it.

Sampling is validated on the puzzles we can enumerate, two ways:

* **Membership.** Every sampled state must lie in the enumerated reachable
  set. This is what catches real bugs. The first version twisted Pyraminx
  tips independently of their axials, and since a vertex turn rotates tip and
  axial together, 2959 of 3000 draws were unreachable. Counting distinct
  draws had shown nothing wrong: 29,991 distinct out of 30,000, because bad
  states are still distinct states.
* **Uniformity.** Chi-square against the exact BFS level distribution, over
  six seeds. Mean chi-square lands at 7.1 and 6.8 against 7 degrees of
  freedom. A single seed would not do: seed 7 on the Pyraminx gives 20.2,
  which looks damning and is just the tail.

For the Megaminx the sampler's implied state count is checked against
`30! * 20! * 2^29 * 3^19 / 4` exactly, matching the group order we computed
independently in `twistlab/core/`.

### Where the slack actually goes

`pipeline.py` runs the real pipeline -- uniform sampling, per-state solving,
Hoeffding, doubling -- on puzzles we can enumerate, with the "solver" being a
lookup in the complete distance table. That makes solving optimal by
construction and isolates the statistical layer:

| puzzle | D | bound | structural | sampling |
|---|---|---|---|---|
| Pyraminx | 11 | 15 | +4 | +0 |
| 2x2x2 HTM | 11 | 17 | +6 | +0 |

At 200,000 samples the Hoeffding term is 0.15 moves. The factor-of-2 step
costs several. On the 4x4x4 the structural term is ~+31 and the solver term
~+47. **The statistical layer the brief worried about is the one part of this
that was never the problem.**

### Cost, and the prerequisite nobody has

Hoeffding needs `C`, an a-priori upper bound on any state's distance. The
paper uses `C = 205` for the 3x3x3, from worst-case analysis of a constructive
method. **No comparable figure is published for the Megaminx**, and sample
complexity scales as `C^2`:

| C | samples (eps=0.5) | bound | vs est. D | solver-hours at 10/s |
|---|---|---|---|---|
| 60 | 1.7e5 | 100.0 | 1.89x | 5 |
| 100 | 4.6e5 | 100.0 | 1.89x | 13 |
| 200 | 1.8e6 | 100.0 | 1.89x | 51 |
| 300 | 4.1e6 | 100.0 | 1.89x | 115 |

The bound barely moves with `C`; the cost moves quadratically. So all the
leverage sits in the prerequisite, and there is an awkwardness worth stating
plainly: **establishing `C` already produces an upper bound on the diameter.**
The demigod result is only worth having if it comes in below the constructive
bound you had to build in order to run it. At a projected `mu` of 49.5 the
demigod output is ~99, so if a worst-case-bounded Megaminx method lands under
99, the probabilistic step adds nothing at all.

That inverts the project. The valuable, buildable artifact is a
**worst-case-bounded Megaminx solving method**: it is a rigorous result where
the demigod output is only probabilistic, it is the prerequisite for the
demigod run, and it is what decides whether that run is worth doing. It is
also the thing that does not exist yet.
