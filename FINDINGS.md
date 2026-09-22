# Findings

Five results, each computed exactly rather than estimated, each stated with
the conditions it holds under. Every figure below is checked against the files
in `results/` by `scripts/check_claims.py`, which fails the build if the prose
drifts from the numbers, if a required caveat is deleted, or if a simulated or
uncalibrated figure appears on this page. Those live in
[MODELED.md](MODELED.md) and are not citable as findings about the world.

What the literature already had, and what these results add to it, is in
[LITERATURE.md](LITERATURE.md). The short version: most of these are measured
demonstrations of things that were suspected or known in practice, not
discoveries, and each section says which.

---

## 1. The demigod diameter bound overshoots every exactly enumerable group by 35 to 59 percent, and the overshoot is not a function of size

Merino and Subercaseaux (FUN 2026, arXiv:2501.00144) bound a vertex-transitive
graph's diameter `D` by `2 mu`, where `mu` is the mean distance from the
identity, and apply it to the 3x3x3 to get 36 against a true 20. They
validate on that one puzzle. Complete breadth-first search gives exact `D` and
exact `mu` for every group small enough to enumerate, so the slack in the
factor of two can be measured instead of assumed.

| group | states | D | mu | D/mu | in the original five |
|---|---|---|---|---|---|
| 3x3x3 <U2,R2,F2> | 2,592 | 14 | 9.454 | 1.481 | added |
| 3x3x3 <U,R2> | 14,400 | 20 | 14.570 | 1.373 | added |
| 2x2x2 <U,R> HTM | 29,160 | 14 | 9.795 | 1.429 | added |
| 2x2x2 <U,R> QTM | 29,160 | 17 | 12.005 | 1.416 | added |
| 3x3x3 <U2,R2,F2,D2> | 165,888 | 16 | 11.635 | 1.375 | added |
| Pyraminx <U,L,R> | 311,040 | 12 | 8.924 | 1.345 | added |
| 3x3x3 square-turn | 663,552 | 15 | 10.134 | 1.480 | yes |
| Pyraminx | 933,120 | 11 | 7.795 | 1.411 | yes |
| Skewb | 3,149,280 | 11 | 8.364 | 1.315 | yes |
| 2x2x2 HTM | 3,674,160 | 11 | 8.756 | 1.256 | yes |
| 2x2x2 QTM | 3,674,160 | 14 | 10.666 | 1.313 | yes |
| 3x3x3 HTM | 4.33e19 | 20 | 18.319 | 1.092 | yes |

Across 11 exactly enumerable groups, D/mu lies between
1.256 and 1.481, so `2 mu` overshoots the true diameter by
35 to 59 percent even with a perfect solver and no sampling
error. Every BFS reproduces its published diameter where one exists.

**Scope.** Groups up to 3,674,160 states. The 3x3x3 HTM row is not
enumerated: its `mu` is the paper's mean solver length, an upper bound on the
true mean, so its D/mu of 1.092 is a lower bound.

**Rescoped after an adversarial re-run.** An earlier version of this finding
read, on five groups:

> D/mu falls monotonically toward 1 as the group grows.

Six more groups were added specifically to vary size and branching
independently, and that claim failed. D/mu does tend to fall with size
(Spearman correlation of -0.70 between log size and D/mu) but it is not a
function of size: sorted by size it rises 3 times, and the same 2x2x2
group gives 1.256 or 1.313 depending only on the turn metric. The
superseded wording is in the repository history.

**Relation to the literature.** Exact distance distributions for several of
these puzzles are individually published, and concentration of the distance
distribution on large groups has been reported directly. What is added here is
the collected comparison of exact D/mu against the bound, across groups that
vary size and branching separately. This is a measured demonstration, not a
discovery.

-> [`twistlab/solvers/diameter/`](twistlab/solvers/diameter/README.md), rerun with `twistlab dmu`

---

## 2. On the 4x4x4, the bound's vertex-transitivity hypothesis fails

`D < 2 mu` needs vertex-transitivity, which the paper gets from every Cayley
graph being vertex-transitive. That needs distinguishable pieces. The
4x4x4's four same-coloured centres per face are interchangeable, so visible
states are cosets of the colour-preserving subgroup `H` and the graph is a
Schreier coset graph, which is vertex-transitive only if `H` is normal.

From the group computation, `|G| = 24 N (4!)^6 / 2` exactly, matching Hirata's
`N`, so `|H|` = 95,551,488: an index-2 subgroup of `(S4)^6` that still contains
3-cycles. Conjugating a 3-cycle of three U centres by a move that sends one of
them to another face leaves `H`, so `H` is not normal.

That removes the proof, not necessarily the property, so the failure was
tested on a 2x2x2 with opposite face colours merged, which has the same defect
in 25,515 enumerable states. Vertices there have eccentricities 8 and
9, which proves the graph is not vertex-transitive.

**Scope.** Every NxNxN with N >= 4 has interchangeable centres, so the
argument applies to all of them. The demigod bound is not shown to be wrong
there, only unjustified.

-> [`twistlab/solvers/demigod_bound/`](twistlab/solvers/demigod_bound/README.md)

---

## 3. On enumerable groups, the bound's error is structural, not statistical

The method spends its effort on sampling quality and the concentration
inequality. On the two test puzzles, with exact `mu`, `s` = 200,000 samples and
`delta` = 1e-06:

| puzzle | D | floor(2 mu) | structural excess | Hoeffding pad | sampling cost |
|---|---|---|---|---|---|
| Pyraminx | 11 | 15 | +4 | 0.12 moves | +0 |
| 2x2x2 HTM | 11 | 17 | +6 | 0.13 moves | +0 |

The factor of two costs 4 and 6 moves; the sampling costs nothing.
Because the bound is `2` times the solver's mean, every move of average solver
overshoot costs exactly two moves of bound, so solver quality, not
statistics, is what decides whether the method is useful on a new puzzle.

**Scope.** Deterministic given exact `mu`. On unenumerable puzzles `mu` is not
available and this decomposition cannot be computed; the qualitative point
rests on the identity above.

---

## 4. The 4x4x4 OBTM <= 54 composition step holds under an independent implementation

Vladislav Kuznetsov's July 2026 result (MIT licensed,
`AnanasClassic/4x4x4-obtm-54-research`) improves the 4x4x4 OBTM upper bound
from 55 to 54 as `18 + 16 + 20`, labels it claim level D rather than E, and
invites scrutiny of the metric composition. The composition rests on one
sentence: every 3x3x3 face turn is one outer block turn of the 4x4x4.

twistlab's 4x4x4 is derived from cube geometry and shares no code with the
claim, so it can test that sentence independently. The subgroup generated by
the six outer single-layer turns has order
88,580,102,706,155,225,088,000, exactly `|3x3x3| x 2048`, where
2048 is the supercube centre-orientation group, invisible on a real 4x4x4. The
20-move theorem therefore lifts with no metric surcharge.

Because the order is exactly that and not twice it, the outer-turn subgroup
contains no 4x4x4 parity state. The 20-move term is sound provided phase 3
hands over a parity-free state, so the whole composition rests on the phase-3
exit domain, the one term with no retained local certificate.

Re-hashing the claim's retained artifacts against the SHA-256 manifest in its
own composition certificate: 3 of 8 present, 3 matching, 0 mismatched,
5 held in the upstream release rather than in git. The retained phase-2
depth histogram matches the published one. That is file integrity, not
mathematics.

**Scope.** Audits the composition and artifact integrity only. The 18 and the
16 are not reproduced. The claim is not falsified.

-> [`twistlab/audit/`](twistlab/audit/README.md), rerun with `twistlab audit-obtm54`

---

## 5. Taking the shortest edge orientation is suboptimal in about three quarters of random scrambles, even when the solver picks the axis

Domino Reduction, the method behind the 16-move world record, first orients
edges (EO) and then reaches the domino state (DR). Exact tables for both
phases, and an exact IDA* search for the best total, measure what taking the
shortest EO costs.

With all six axis assignments available, as a real solver would search them,
the shortest EO is suboptimal in 34/44 scrambles (77%, 95% CI 63 to 87%),
costing 1.23 moves on average and at most 3. Two or more moves are lost in
16/44.

**Rescoped after an adversarial re-run.** The original version fixed a single
axis assignment. That fixed-axis figure replicates on a fresh
sample (40/44, 91%, 95% CI 79 to 96%), but fixing the axis is an analyst
choice that no solver makes, and letting the solver choose lowers the effect
to the figure above. The headline number is the all-axis one.

**Scope.** 44 scrambles, generated as 50-move random sequences from a fixed
seed. WCA fewest-moves scrambles are random-state, so this is the relevant
distribution, but it is not a sample of competition scrambles. "Suboptimal"
means at least one move worse than the best total to the domino state.

**Relation to the literature.** Strong fewest-moves solvers already generate
many EOs rather than taking the shortest, and forum discussion argues for
several 4-move EOs over one 2-move EO. This result quantifies that practice
under exact optimality. It is a measured demonstration, not a discovery.

-> [`twistlab/fmc/`](twistlab/fmc/README.md), test it on your own scrambles with
`twistlab eo --scrambles yours.txt`

---

## Retracted

> An earlier version of this repository claimed its 660 HTM Megaminx diameter
> bound was the first published for that puzzle.

That was wrong. The published Megaminx upper bound is 116 (Botz), with 194
older and 48 as the counting lower bound, all on speedsolving.com rather than
arXiv, which is why the first literature pass missed them. 660 is 5.7 times
worse. What survives is narrower: 660 comes from a generic stabilizer-chain
algorithm applied to a puzzle derived from dodecahedron geometry, with no
Megaminx-specific reasoning, and it measures the cost of that generality.
