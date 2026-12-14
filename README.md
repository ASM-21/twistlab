# twistlab: the demigod diameter bound overshoots every enumerable twisty puzzle by 35 to 59 percent

[![DOI](https://zenodo.org/badge/1393034959.svg)](https://zenodo.org/badge/latest-doi/1393034959)

![twistlab](assets/social-preview.png)

**Rule tested:** Published diameter bounds for twisty puzzles are tight. **Verdict: Fails.**

twistlab measures things about twisty puzzles that are usually assumed, and
checks each measurement against something it did not choose: a published
God's number, a group order from Schreier-Sims, or an independent
implementation. Every puzzle is derived from 3D geometry rather than typed in
as a permutation table.

```bash
git clone https://github.com/ASM-21/twistlab && cd twistlab
pip install .
twistlab findings
```

## Findings

Six exact results. The full argument, with scope conditions and the
literature each one builds on, is in **[FINDINGS.md](FINDINGS.md)**.

| # | result | scope |
|---|---|---|
| 1 | The demigod bound `2 mu` overshoots the true diameter by 35 to 59 percent on every exactly enumerable group, and the overshoot is not a function of size | 14 groups, up to 88,179,840 states |
| 2 | On the 4x4x4 the bound's vertex-transitivity hypothesis fails, because interchangeable centres make the colour stabilizer non-normal | every NxNxN, N >= 4 |
| 3 | On enumerable groups the bound's error is structural, not statistical: sampling costs nothing, the factor of two costs 4 to 6 moves | exact `mu` |
| 4 | The 4x4x4 OBTM <= 54 composition step holds under an independent implementation, and the claim's retained artifacts match its own hash manifest | composition and integrity only |
| 5 | Taking the shortest edge orientation is suboptimal in 77% of random scrambles (95% CI 63 to 87%), even when the solver picks the axis | 44 scrambles |
| 6 | Above ten million states D/mu follows how a group is built, not its size: a 24-fold cover leaves it at 1.255, an 81-fold product raises it to 1.434 | 3 groups, 75 to 88 million states |

Findings 1 and 5 were **rescoped in place** after adversarial re-runs; the
superseded wording is in the git history. One earlier claim is **retracted**
at the bottom of FINDINGS.md.

Who would use each finding outside this repository, and what they would do
differently, is in [docs/PRACTITIONERS.md](docs/PRACTITIONERS.md). Where each
one sits in the academic literature, and which is closest to a short paper,
is in [docs/ACADEMIC.md](docs/ACADEMIC.md).

## The thread across them

Each result is a case where a convenient summary misleads: twice the mean
distance as a stand-in for the diameter, group size as a stand-in for how
tight that bound is, the shortest edge orientation as a
stand-in for the shortest solution, and (in the modeled results) a WCA single
as a stand-in for skill and move count as a stand-in for speed. The
measurements say how far each proxy drifts and under what conditions.

## Why you can trust the numbers

- **External anchors.** Every breadth-first search reproduces its published
  diameter where one exists; every generated group matches its published order; the OBTM audit
  shares no code with the claim it checks.
- **Guarded prose.** `scripts/check_claims.py` recomputes every figure quoted
  in the README and FINDINGS.md from `results/` and fails CI on drift, on a
  deleted caveat, on an overclaiming phrase outside a quotation, or on a
  modeled figure appearing among the findings. Each guard is tested by
  injecting the failure it catches.
- **Provenance is a field.** Every results file declares whether it is exact,
  deterministic, published, or modeled.
- **Literature searched after the fact.** [LITERATURE.md](LITERATURE.md)
  records what was searched, what was already known, and what that changed.

## Modeled, not measured

Two results rest on simulated data or an uncalibrated model: a best-of-five
WCA single biasing fitted learning rates, and a grip model finding no robust
speed win among shorter algorithms. Both are in
[MODELED.md](MODELED.md), labelled as not citable, with what would make each
real.

## The one open blocker

`twistlab/analytics/` has never run on real WCA data, so its result stays
modeled. The WCA export host is not reachable from the environment this was
built in. Seven other routes were tried:

| source | reachable | why not used |
|---|---|---|
| WCA export, worldcubeassociation.org | no | host not reachable |
| wca-rest-api mirror | partly | publishes through its own domain |
| `rudy-reyn/WCA-Statistics` | yes | scripts only, no data committed |
| `birthdayboycaleb/speedcubing-improvement-analysis` | yes | per-competitor summary only; the per-competition file is gitignored, there are no singles, and no license |
| `SAuroux/wca-analysis` (one cuber's practice solves) | yes | no license, personal data of a named person, and a single subject cannot support a population estimate |
| `@wca/helpers` on npm | yes | per-competition format, not longitudinal |
| PyPI | yes | no package carries the data |

On an unrestricted machine this is a download: fetch the export, write the
loader described in ROADMAP.md, and rerun `twistlab/analytics/validate.py`.
The analysis refuses to run on fewer than 30 independent competitors rather
than return a degenerate interval.

Separately, the 3.45 GB phase-1 payload for the OBTM claim is reachable but
unused, for size rather than access.

## Contribute

[CONTRIBUTING.md](CONTRIBUTING.md) lists scoped first contributions that do not
need the blocked data. The most valuable one takes a single command: run
finding 5 on your own scrambles.

```bash
twistlab eo --scrambles your_scrambles.txt
```

## Layout

| module | what it does |
|---|---|
| `twistlab/core/` | puzzles derived from 3D geometry, 2x2 through 7x7, Skewb, Pyraminx, Megaminx |
| `twistlab/solvers/diameter/` | exact BFS, D/mu sweep, demigod pipeline, coordinate BFS to ~10^8 states |
| `twistlab/solvers/demigod_bound/` | vertex-transitivity checks |
| `twistlab/solvers/minkwitz/` | generic complete solver with a deterministic bound |
| `twistlab/audit/` | independent checks of other people's published claims |
| `twistlab/fmc/` | insertion finder, exact block solver, Domino Reduction, axis sweep |
| `twistlab/algdb/` | OLL and PLL cases from first principles, proven-optimal search |
| `twistlab/analytics/` | learning-curve estimator (modeled; see blocker) |
| `twistlab/ergonomics/` | grip-state execution model (modeled, uncalibrated) |

## Cite

See [CITATION.cff](CITATION.cff); cite the tagged release `v1.0`. Maintained by
Andrew Morrissey ([ORCID 0009-0004-8758-2687](https://orcid.org/0009-0004-8758-2687)).

## License

Apache-2.0 for the code. Third-party work referenced here keeps its own terms;
see [NOTICE](NOTICE).
