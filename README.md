# twistlab

![twistlab](assets/social-preview.png)

**Measuring things about twisty puzzles that were previously assumed.**

Seven results so far: a published diameter bound gets looser exactly where you
need it and may not even apply to the 4x4x4; WCA records systematically hide
improvement rather than exaggerate it; shorter algorithms are not faster ones;
and taking the shortest edge-orientation step, the standard opening move in
fewest-moves solving, is the wrong choice 85% of the time.

Every puzzle is derived from 3D geometry rather than hand-typed permutation
tables, and every result is checked against something external — a published
God's number, a group order from Schreier-Sims, or a parameter the experiment
knew in advance. Where a result did not survive that check, it is retracted in
place rather than quietly removed.

[![tests](https://github.com/USERNAME/twistlab/actions/workflows/tests.yml/badge.svg)](https://github.com/USERNAME/twistlab/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**[→ Read the findings](FINDINGS.md)**

```bash
git clone https://github.com/USERNAME/twistlab && cd twistlab
pip install -r requirements.txt
python -m pytest -q                      # 111 tests, under a minute
```

```python
from twistlab.core import get_puzzle, puzzle_order

meg = get_puzzle("megaminx")             # built from dodecahedron geometry
puzzle_order(meg, meg.face_names)        # 1.00670e68, matching the published count
```

## What's here

| module | what it does | headline |
|---|---|---|
| `twistlab/core/` | puzzles derived from 3D geometry, 2x2 through 7x7 plus Skewb, Pyraminx, Megaminx | state counts match published values exactly |
| `twistlab/algdb/` | OLL/PLL cases generated from first principles, meet-in-the-middle optimality | exactly 57 OLL + 21 PLL falls out, as it must |
| `twistlab/solvers/diameter/` | how loose is the "demigod" diameter bound? | it approaches its worst case as puzzles grow |
| `twistlab/solvers/minkwitz/` | complete solver with a deterministic diameter bound | 660 HTM for the Megaminx, from generic machinery |
| `twistlab/analytics/` | WCA learning-curve estimation | best-of-5 **masks** improvement, biasing rates ~12% low |
| `twistlab/ergonomics/` | execution time from a grip state machine | none of algdb's move-count wins is a robust time win |
| `twistlab/fmc/` | fewest-moves insertion finder | searching slots saves 3-4 moves, up to 9 |

Also `twistlab/solvers/demigod_bound/`, the statistical layer plus the
vertex-transitivity check that decided the 4x4x4 attempt should be dropped.

Every module has its own README with the full method, the numbers, and the
bugs that were subtle enough to be worth recording.

## Findings

**The demigod bound gets looser exactly where you need it.** Merino &
Subercaseaux (FUN 2026) bound a vertex-transitive graph's diameter by
`D < 2μ`. Nobody had measured how loose that step is. Complete BFS on every
group small enough to enumerate — reproducing Pyraminx 11, Skewb 11, 2x2x2
11/14, 3x3x3 square-turn 15 from scratch — gives exact means, so the slack is
measured rather than assumed. `D/μ` falls monotonically toward 1 as groups
grow (1.48 at 6.6e5 states, 1.09 at 4.3e19), so the method approaches its
worst-case factor of 2 precisely on the puzzles whose diameters are unknown.

**And on the 4x4x4 its hypothesis may not even hold.** Interchangeable centres
make the visible-state graph a Schreier coset graph whose colour stabilizer is
non-normal (verified: `|G| = 24·N·(4!)⁶/2`). An enumerable puzzle with the same
defect is *provably* not vertex-transitive. Both load-bearing facts break.

**The error is in the solver, not the sampling.** Running the real pipeline
with an exact distance table as the solver pins solver error to zero: the
Hoeffding pad contributes ~0.12 moves at 200k samples, against +4 to +6 from
the factor-of-2 step. Every move of solver overshoot costs exactly two moves of
bound.

**A WCA `single` is the best of five attempts, which masks improvement.**
Erratic beginners are flattered more than consistent experts, so early times
are pulled down harder and fitted learning rates come out ~12% low — the
opposite direction from what selection effects suggest. Correcting via the
single/average ratio (same five attempts, so it reads spread directly) brings
parameter recovery to +1.1%.

**Move count is not execution time.** `algdb` proved nine taught PLL
algorithms beatable on move count. Under a grip cost model with every
parameter perturbed ±50%, *none* survives as a robust time win: two are
robustly slower, seven undecided. The case saving eight moves is a coin flip;
the case saving one move is the most robustly worse.

### Retracted

An earlier version claimed the 660 HTM Megaminx bound was the first published
for that puzzle. **It is not.** The published bound is 116 (Botz), with 194
older and 48 as the counting lower bound, all on speedsolving.com rather than
arXiv, which is why the first literature pass missed it. 660 is 5.7x worse.

What remains true is narrower: 116 comes from a purpose-built multi-stage
solver, while 660 comes from a generic algorithm applied to a puzzle definition
derived from dodecahedron geometry, with no Megaminx-specific reasoning
anywhere. The same code gives 45 for the Pyraminx unmodified. That measures the
cost of generality, not the Megaminx.

## Reproducing

```bash
python -m twistlab.solvers.diameter.study        # exact BFS + model validation
python -m twistlab.solvers.diameter.pipeline     # error decomposition against truth
python -m twistlab.solvers.minkwitz.run --puzzle megaminx --checkpoint chain.json
python -m twistlab.analytics.validate            # parameter recovery
python -m twistlab.ergonomics.robustness         # which verdicts survive ±50%
python -m twistlab.fmc.bench                     # what searching slots is worth
```

Two results ship precomputed because they take many minutes to rebuild:
`twistlab/solvers/minkwitz/megaminx_chain.json` (self-validating — permutations are
recomputed from stored words on load) and `twistlab/algdb/algs.sqlite`. Caches under
`twistlab/fmc/*.pkl` are gitignored and rebuild on first use.

## The one open blocker

`analytics/` has never run on real data, and that is the only place a result
here is limited by something outside the code.

The estimator is built, tested, and validated by parameter recovery in
simulation, but the WCA export host is not reachable from the sandbox this was
developed in, and no GitHub-hosted mirror carrying per-competitor result
series was findable either. On an unrestricted machine this is a download and
an afternoon of plumbing; see ROADMAP item 2 for the loader spec, including
the v2 schema change (`results.value1-5` became a `result_attempts` table)
that breaks most existing WCA analysis code.

Everything else below is a scoped limit rather than a blocker.

## Status and limits

Stated plainly, because several of these bound what the results mean:

- `twistlab/analytics/` has **never run on real data**. The WCA export host was
  unreachable during development, so the estimator is validated by parameter
  recovery in simulation. Export v2 also replaced `results.value1-5` with a
  `result_attempts` table, which breaks most v1-era analysis code.
- `twistlab/ergonomics/` is **uncalibrated**. Its seven parameters are plausible
  seconds, not fitted ones, so no single predicted time means anything. Only
  verdicts stable under ±50% perturbation are reported.
- `twistlab/fmc/` finishes skeletons and solves 2x2x2 blocks exactly, but the
  **end-to-end skeleton generator is unfinished**. Domino Reduction
  (`twistlab/fmc/dr.py`, `twistlab/fmc/search.py`) is a **draft with no tests** and did not
  finish a run inside the development time budget.
- The Megaminx bound is **not competitive** with the published one; see above.

See [ROADMAP.md](ROADMAP.md) for what to do about each.

## License

MIT.
