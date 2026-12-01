# Literature: what was searched, what was found, what it changed

Searched in September 2026, **after** the results existed, to find out whether
each result was already known rather than to frame it in advance. The effect
was to reduce most claims from discoveries to measured demonstrations, which
is stated in each finding. Corrections are welcome, especially on the items
listed under "not settled".

## What was searched

- The demigod bound and follow-ups: Merino and Subercaseaux (FUN 2026,
  arXiv:2501.00144); Hirata's probabilistic and graph-theoretical diameter
  estimates (arXiv:2404.07337, arXiv:2407.12961); the CayleyPy line of work.
- Fewest-moves practice on edge orientation and Domino Reduction:
  SpeedSolving forum threads, the SpeedSolving wiki entry on Domino Reduction,
  the Fokianos and Raposio guide (2019), and Tronto's Nissy.
- Execution-time models for algorithms: SpeedSolving threads on hand
  simulators and trangium's Movecount Coefficient Calculator.
- WCA learning-curve analyses and public WCA-derived datasets on GitHub.
- The 4x4x4 OBTM <= 54 claim: its repository, certificates and release notes.

## What was found, and what it changed

**Finding 1 (D/mu).** Exact distance distributions for the 2x2x2, Pyraminx
and Skewb are individually published, and concentration of the distance
distribution on large Cayley graphs has been reported directly. Changed: the
claim is presented as a collected measurement against the demigod bound, not
as a new phenomenon. Hirata's second paper also treats some of these Cayley
graphs as symmetric graphs, which bears on finding 2's scope.

**Finding 2 (vertex-transitivity).** No discussion of the interchangeable-
centre problem for the demigod method on NxNxN cubes was found. Not settled:
whether this is noted in the Schreier coset graph literature generally; it may
well be standard there.

**Finding 6 (D/mu above ten million states).** Added December 2026 and
searched from memory and the sources already listed, not afresh, because
network access was restricted. That distances add on a Cartesian product of
graphs, and that a quotient map cannot lengthen distances, are standard graph
theory. Changed: the finding is framed as the measured effect of those two
standard constructions on the demigod bound's slack, not as a new property.
Not settled: whether an exact depth distribution for the 3x3x3 corner group
(all six faces, no corner fixed) is published; one likely is, in the cube
enumeration community, but none was checked against.

**Finding 4 (OBTM audit).** The claim's own documents already separate what
was locally verified from what was relied on, and invite exactly this kind of
check. Changed: the audit is framed as independent support for one step, not
as a verification of the bound.

**Finding 5 (shortest EO).** The mechanism is established practice. Strong
solvers deliberately generate many EOs and select for good continuations, and
forum posts argue for several longer EOs over one short one. Nissy can
already gather statistics over random scrambles. Changed: the finding is a
quantification of known practice under exact optimality. Not settled: whether
someone has published this frequency; a Nissy-based measurement may exist
that this search did not surface.

**Modeled result M2 (execution time).** The grip-state dynamic program was
described in a 2020 SpeedSolving thread on hand simulators, and trangium's
Movecount Coefficient Calculator is the established scorer. That move count is
a poor proxy for speed is community consensus. Changed: the ergonomics module
is described as a reimplementation of prior art, and the useful next step is
comparing its verdicts with MCC rather than calibrating a rival model.

**Modeled result M1 (best-of-five bias).** Public WCA analyses of improvement
were found, including one covering 48,696 competitors, but none that tests
whether a fitted learning-rate estimator recovers a known rate. Not settled:
the statistics literature on learning curves fitted to order statistics was
not searched in depth.

**Retraction.** The Megaminx bound of 116 (Botz) was found on speedsolving.com
only after an earlier, mistaken priority claim; the lesson that community forums hold
results arXiv does not is why this file exists.

## How this builds on the literature, and what is not there

- It takes the demigod method as given and measures its slack exactly where
  that is possible, which the original paper does not do.
- It tests the method's hypothesis on the puzzles the method is most likely
  to be pointed at next.
- It audits one step of a published claim with an implementation that shares
  no code with it.
- It turns a piece of fewest-moves folklore into a number with an interval.
- It separates group size from group structure as causes of the bound's
  slack, using two constructions whose effect is predictable in advance.

Per-finding positioning against the closest literature, the gap each one
fills, and candidate venues are in [docs/ACADEMIC.md](docs/ACADEMIC.md).

Not there, and worth doing by someone: exact D/mu on generic groups between
10^9 and 10^19 states. Finding 6 reaches 8.8 x 10^7, but only on a cover and
a product chosen to separate size from structure, so the question of what a
typical large puzzle group does is still open.
