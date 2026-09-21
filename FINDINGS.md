# Findings

Seven results, each stated with what was measured, what it means, and what
bounds it. Full method and code in the linked module READMEs.

---

## 1. The demigod diameter bound gets looser exactly where you need it

Merino & Subercaseaux (FUN 2026, arXiv:2501.00144) bound a vertex-transitive
graph's diameter by `D < 2μ`, where `μ` is the mean distance from the
identity, and apply it to the 3x3x3 to get 36. They validate on that one
puzzle. Nobody had measured how loose the factor-of-2 step actually is.

Complete BFS on every puzzle group small enough to enumerate gives *exact* `D`
and *exact* `μ`, so the slack is measured rather than assumed. The BFS
reproduces four published God's numbers from scratch, which is the check that
the means are trustworthy.

| puzzle | states | D | μ | D/μ | 2μ | excess |
|---|---|---|---|---|---|---|
| 3x3x3 square-turn | 663,552 | 15 | 10.134 | 1.480 | 20 | +5 |
| Pyraminx | 933,120 | 11 | 7.795 | 1.411 | 15 | +4 |
| Skewb | 3,149,280 | 11 | 8.364 | 1.315 | 16 | +5 |
| 2x2x2 HTM | 3,674,160 | 11 | 8.756 | 1.256 | 17 | +6 |
| 2x2x2 QTM | 3,674,160 | 14 | 10.666 | 1.313 | 21 | +7 |
| 3x3x3 HTM | 4.33e19 | 20 | 18.319 | 1.092 | 36 | +16 |

**`D/μ` falls monotonically toward 1 as the group grows.** The distance
distribution concentrates near the diameter, so `μ → D` and the bound
approaches its own worst case, the full factor of 2, precisely on the puzzles
whose diameters are unknown. It is tightest where we already know the answer.

Projected with Hirata's coupon-collector recursion (validated here against
every exact mean, which he does not do), a flawless 4x4x4 run returns 72 HTM
against constructive bounds of 67-82 already published.

→ [`twistlab/solvers/diameter/`](twistlab/solvers/diameter/README.md)

---

## 2. On the 4x4x4, the bound's hypothesis may not hold at all

`D < 2μ` requires vertex-transitivity, which the paper gets from "every Cayley
graph is vertex-transitive". That needs every piece distinguishable. The
4x4x4's four same-coloured centres per face are interchangeable, so visible
states are cosets of the colour-preserving subgroup `H` and the graph is a
Schreier coset graph, which inherits vertex-transitivity only if `H` is normal.

From the group computation: `|G| = 24·N·(4!)⁶/2`, matching Hirata's
`N = 7.401e45` exactly, so `|H| = (4!)⁶/2` is an index-2 subgroup of `(S4)⁶`
that still contains 3-cycles. Conjugating a 3-cycle of three U centres by a
move sending one of them to another face lands outside `H`. **`H` is not
normal.**

That removes the proof, not necessarily the property, so the failure mode was
tested directly on a 2x2x2 with opposite face colours merged, which
manufactures the same defect in 25,515 enumerable states: 9 distinct distance
profiles, eccentricities of both 8 and 9. **Provably not vertex-transitive.**

The bound survived numerically there, but only because the solved state is an
outlier further from everything than a typical vertex, which biases the
estimate conservatively. That is luck, not a theorem.

→ [`twistlab/solvers/demigod_bound/`](twistlab/solvers/demigod_bound/README.md)

---

## 3. The error is in the solver, not the sampling

The published method spends its effort on sampling quality and the
concentration inequality. Running the full pipeline on enumerable puzzles with
an exact distance table as the "solver" pins solver error to zero, isolating
everything else:

| puzzle | D | bound | structural | sampling |
|---|---|---|---|---|
| Pyraminx | 11 | 15 | +4 | +0 |
| 2x2x2 HTM | 11 | 17 | +6 | +0 |

At 200k samples the Hoeffding pad is 0.12 moves. **Sampling contributes
nothing.** Holding it fixed and degrading the solver instead shows the real
exchange rate: every move of average solver overshoot costs exactly two moves
of bound. The best published 4x4x4 solver averages 65 where `μ` is ~41, so it
gives back ~48 moves before the factor-of-2 step even applies.

→ [`twistlab/solvers/diameter/`](twistlab/solvers/diameter/README.md)

---

## 4. A WCA `single` masks improvement rather than exaggerating it

Learning-curve analyses fit a curve to a competitor's results over time and
report the rate. None checks whether the fit would recover a rate that was
known. Simulating careers from known parameters and fitting them back:

| data | rate bias |
|---|---|
| clean | -0.2% |
| + best-of-5 | -12.3% |
| + endogenous attendance | -11.8% |
| + cutoffs | -12.2% |

A recorded `single` is the minimum of five attempts, so it sits below the
competitor's mean by a factor set by their consistency. Beginners are erratic
and get flattered a lot; experts are consistent and barely benefit. Early times
are pulled down harder, the observed curve flattens, and **fitted learning
rates come out ~12% low** — the opposite direction from what selection effects
would suggest. Attendance and cutoffs add nothing measurable.

The correction uses data the export already has: single and average come from
the *same* five attempts, so their ratio reads spread directly. That brings
recovery to **+1.1%**. Assuming instead that consistency improves linearly over
a career, the obvious first try, is *worse than no correction* at -37%.

This bites two common hypotheses directly. "Did this competitor's improvement
rate step up when they learned full OLL?" asks about the biased quantity, and
learning an algorithm set improves consistency as much as speed, so the
artefact moves in step with the hypothesis. "Do methods differ in variance
controlling for mean?" is worse, since consistency is the thing distorting the
singles.

**Bound:** validated by parameter recovery in simulation. Never run on the real
WCA export, which was unreachable during development.

→ [`twistlab/analytics/`](twistlab/analytics/README.md)

---

## 5. Move count is not execution time

Meet-in-the-middle search proved nine taught PLL algorithms beatable on move
count, one by eight moves. Under a grip cost model where execution time is the
cheapest legal fingering (DP over move index and grip), with every parameter
perturbed ±50% across 400 samples:

**None of the nine survives as a robust execution-time win.** Two are robustly
*slower* than the taught algorithm; seven are undecided at the model's
precision. The case saving the most moves (Na, eight) is a coin flip. The case
saving the fewest (Rb, one) is the most robustly worse.

Move count and predicted time are close to uncorrelated across these rows.
Whatever the community optimised these algorithms for over two decades, it was
not move count.

**Bound:** the model is uncalibrated. Its seven parameters are plausible
seconds, not fitted ones, so no single predicted time means anything and only
verdicts stable under ±50% perturbation are reported.

→ [`twistlab/ergonomics/`](twistlab/ergonomics/README.md)

---

## 6. An independent audit of the 4x4x4 OBTM <= 54 claim

A July 2026 result (`AnanasClassic/4x4x4-obtm-54-research`) improves the 4x4x4
OBTM upper bound from 55 to 54 by composing three terms: a new 18 for phases
1+2, Chen's 16 for phase 3, and the 20-move 3x3x3 HTM theorem. The author is
careful about provenance — they label it "claim level D", state that the
7.04e12-state phase-3 enumeration was not rerun locally, and explicitly invite
scrutiny of the phase boundaries, parity handling, and metric composition.

The 18 needs their SAT certificates and a 4.21 GB proof payload; the 16 has no
local certificate anywhere, the author included. What twistlab *can* check
independently is the composition step, because its 4x4x4 is derived from cube
geometry rather than from the pinned upstream solver. Two codebases sharing no
lineage is what makes the check worth anything.

The premise under test is the sentence carrying the 20: *"Every such face turn
is one outer block turn of the 4x4x4, so the theorem lifts without metric
loss."* That is falsifiable, and it holds:

```
|<U,R,F,D,L,B>| on 4x4x4   88,580,102,706,155,225,088,000
|3x3x3| x 2048             88,580,102,706,155,225,088,000
```

The 2048 is `4^6/2`, the supercube centre-orientation group, invisible on a
real 4x4x4 because a face's four centres share a colour. Modulo that, the
outer-turn subgroup *is* the 3x3x3 group, so the theorem lifts with no metric
surcharge. Outer turns also leave reduction intact (0/300 broken centres,
0/300 unpaired wings).

**The useful part is what follows from the order being exactly that, and not
twice it.** A 4x4x4 parity state — a single flipped edge, or two swapped edges
— is not a 3x3x3 state, so if outer turns could reach one the order would
double. They cannot, so the outer-turn subgroup contains no parity states.
That cuts both ways: the 20-move term is sound *provided* phase 3 hands over a
parity-free state, and worthless if it ever does not. **The entire composition
therefore rests on the phase-3 exit domain, which is precisely the term with
no retained local certificate.**

A second, cheaper check ran alongside: re-hashing the claim's retained
artifacts against the SHA-256 manifest in its own composition certificate.
**Three of eight present, all matching, zero mismatches**; the other five are
the multi-gigabyte artifacts held in the `proof-artifacts-v1` release rather
than in git history, exactly as the repo documents. The retained phase-2 depth
histogram also matches the published one
(`6, 18, 270, 3654, 45646, 632858, 9044007`, summing to 9,726,459). That
validates file integrity, not mathematics — but it would catch a silent
substitution or a truncated artifact, and it came back clean.

Verdict: the claim is not falsified, the composition premise this codebase can
reach is sound, the retained artifacts are intact, and the one place to point
further effort is a phase-3 exit-domain certificate.

→ [`twistlab/audit/`](twistlab/audit/obtm54.py)

---

## 7. Optimising edge orientation on its own is almost always wrong

Domino Reduction is how modern low-move solutions are found, including the
16-move world record. It runs EO (orient all edges) then DR (orient corners
and place the E-slice edges). The natural move is to take the shortest EO and
proceed. Exact tables for both phases — 2,048 and 1,082,565 coordinates, EO
depth 7 matching Thistlethwaite's published G0→G1 maximum — make the cost of
that choice measurable rather than anecdotal:

| | |
|---|---|
| a shortest EO is suboptimal in | **34/40 states (85%)** |
| mean cost of taking it | **1.57 moves** |
| worst case | **4 moves** |
| mean greedy total | 11.18 |
| mean joint optimum | 9.60 |

In an event whose record is 16 and whose good results sit near 20, over a move
of average loss is a real slice of the margin, and it is spent before the
solve proper begins. This is the search-space fact behind the community advice
to generate many EOs rather than the best one.

**A correction to how this was computed.** An earlier version enumerated every
EO route within `eo* + 2` and capped itself at 200,000 routes. Deep states hit
that cap, so the reported joint optimum was a minimum over a truncated sample
and could be too high — a wrong number that looked fine, alongside a run that
never finished. It is now an exact IDA\* search whose heuristic is
`max(EO distance, DR distance under the full move set)`, both admissible
lower bounds. The corrected gaps came out *larger* than the truncated ones.

→ [`twistlab/fmc/`](twistlab/fmc/README.md)

---

## Retracted

An earlier version of this repo claimed its 660 HTM Megaminx diameter bound was
the first published for that puzzle. **It is not.** The published bound is 116
(Botz), with 194 older and 48 as the counting lower bound — all on
speedsolving.com rather than arXiv, which is why the first literature pass
missed them. 660 is 5.7x worse.

What survives is narrower and worth stating precisely: 116 comes from a
purpose-built multi-stage solver with hand-designed phases, while 660 comes
from a generic stabilizer-chain algorithm applied to a puzzle definition
derived from dodecahedron geometry, with no Megaminx-specific reasoning
anywhere. The same code gives 45 for the Pyraminx unmodified. That measures the
cost of generality, not the Megaminx.

→ [`twistlab/solvers/minkwitz/`](twistlab/solvers/minkwitz/README.md)
