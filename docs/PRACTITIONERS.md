# Who would use these findings, and what they would do differently

This page is for people outside speedcubing research who build, run or rely
on search over permutation-structured state spaces. Each section names the
finding, who it is useful to, and the concrete change it suggests. The
numbers are the ones in [FINDINGS.md](../FINDINGS.md), which the claims check
keeps in sync with `results/`. Nothing on [MODELED.md](../MODELED.md) is used
here, because those results are simulated or uncalibrated.

Readers this page has in mind:

- **Puzzle-solver authors** (optimal and near-optimal solvers, fewest-moves
  tools, scramble programs).
- **Competition organizers and the WCA's software and regulations side**,
  who decide how scrambles are generated and how records are checked.
- **Puzzle designers and manufacturers**, who describe new puzzles by state
  count.
- **People building search and AI benchmarks on permutation puzzles**
  (learned heuristics, beam search, the Kaggle Santa-style permutation
  challenges, Cayley-graph pathfinding papers).
- **Engineers using combinatorial search in logistics, robotics and network
  design**, where the state space is a permutation group or close to one:
  sorting and rearrangement planners, multi-robot reconfiguration, and
  Cayley-graph interconnection networks.

---

## Finding 1: the `2 mu` diameter bound overshoots by 35 to 59 percent

**Useful to:** benchmark builders and anyone who estimates a worst case from
an average, including network designers who size Cayley-graph topologies
from mean hop count.

**What they would do differently.**

- Stop treating `2 x (mean solve length)` as a useful upper estimate of the
  worst case on a puzzle-like graph. On every group measured exactly here the
  true diameter sits between 1.255 and 1.481 times the mean, so `2 mu` is
  loose by a predictable margin.
- Use that band as a calibration prior: a measured mean distance of 10 on a
  puzzle-like group suggests a diameter of roughly 13 to 15, not "under 20".
  It is an empirical band, not a bound; state it that way.
- When reporting a learned or heuristic solver on a benchmark, report the
  depth distribution (or at least mean and maximum), not only the mean,
  because the mean alone does not pin the worst case.

## Finding 2: vertex-transitivity fails on the 4x4x4 and larger cubes

**Useful to:** solver and benchmark authors working on NxNxN cubes with
N >= 4, and anyone modelling a system with interchangeable identical parts
(identical robots, identical containers, identical packets).

**What they would do differently.**

- Do not assume "distance from the solved state" is representative of
  distance between random states once identical pieces exist. On the merged
  2x2x2 test case eccentricity varies between vertices, so the solved state is
  not a typical start point.
- Either work in the "supercube" (label the identical pieces, which restores
  the Cayley-graph property at the cost of a larger graph that upper-bounds
  the real one) or sample distances from several start states.
- In rearrangement planning with identical agents, the same caution applies:
  a graph of unlabeled configurations is a coset graph, and averages measured
  from one configuration need not transfer to others.

## Finding 3: the bound's error is structural, not statistical

**Useful to:** anyone budgeting compute for a Monte Carlo estimate of a
search space's diameter or mean distance (puzzle researchers, planners
estimating worst-case plan length).

**What they would do differently.**

- Spend effort on solver quality, not sample count. At 200,000 samples the
  statistical pad is about 0.12 moves and rounds away, while the factor of two
  costs 4 to 6 moves on groups where everything is known exactly.
- Every move of average solver overshoot costs two moves of bound, so a
  better solver is worth twice its improvement; a bigger sample is worth
  almost nothing past the first few hundred thousand.

## Finding 4: the 4x4x4 OBTM <= 54 composition step holds independently

**Useful to:** competition and record communities that rely on
computer-assisted bounds, and people who maintain or audit large
computational proofs in other domains.

**What they would do differently.**

- Treat the audit pattern as a checklist for any composed bound: check each
  metric conversion with an implementation that shares no code with the
  claim, recompute the subgroup order that the conversion depends on, and
  re-hash retained artifacts against the claim's own manifest.
- Recognise where the remaining risk sits. Here the composition is sound and
  the open term is the phase-3 exit domain; an auditor's time is best spent
  there, not re-checking the parts that now have independent support.

## Finding 5: the shortest edge orientation is suboptimal in 77% of random scrambles

**Useful to:** fewest-moves competitors and coaches, fewest-moves solver
authors, and engineers using multi-phase (hierarchical) search in planning.

**What they would do differently.**

- Fewest-moves solvers and competitors: keep several edge orientations,
  across all six axis assignments, rather than committing to the shortest.
  Taking the shortest costs 1.23 moves on average and up to 3 over the 44
  scrambles measured.
- Multi-phase planners in logistics or robotics (reach an intermediate
  subgoal, then finish): the same structure applies. Greedily taking the
  cheapest first phase is often not the cheapest total. Keeping the k best
  first-phase candidates, or searching first phases up to a few steps longer
  than the minimum, is the generic fix.

## Finding 6: above ten million states, D/mu follows structure, not size

**Useful to:** benchmark designers who scale instances by state count,
puzzle designers and manufacturers who describe puzzles by state count, and
solver authors deciding what to search over.

**What they would do differently.**

- **Benchmark designers.** Do not treat a larger state count as a harder
  instance. Adding the Pyraminx tips multiplies the state count by 81 and
  only adds a constant to every distance; holding no corner fixed multiplies
  the 2x2x2 by 24 and leaves the diameter and the D/mu ratio unchanged.
  Instances inflated by independent factors or by free symmetries test
  bookkeeping, not search. Report the depth distribution or D/mu alongside
  the state count.
- **Puzzle designers and manufacturers.** A state count is a statement about
  size, not difficulty. Cosmetic or independent pieces (tips, orientation
  markers, a free whole-puzzle orientation) raise the count by large factors
  while adding at most a few moves to the worst case.
- **Solver and scrambler authors.** Factor out what the structure lets you
  factor out. Independent pieces can be solved or scrambled separately, as
  Pyraminx scrambles commonly do by appending tip turns. A free symmetry is
  nearly free to carry: on the 3x3x3 corners, an optimal solution is on
  average only 0.0086 moves longer than the optimal solution of its 2x2x2
  image, and the diameter is the same. The quotient's distance table is
  therefore an admissible heuristic for the larger group that is exact on
  almost every state.
- **Combinatorial search in logistics and robotics.** The same two
  constructions are common in real problems: independent subsystems (a
  product) and a global symmetry such as an unlabeled orientation (a cover).
  Measure the factors and the quotient, not the full product space.

---

## What this page does not claim

The industry uses above are suggestions of where each measurement would
change a decision. They are not reports of anyone using them, and none of the
groups or companies implied by the reader list has been contacted.
