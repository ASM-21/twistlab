# Roadmap

Ranked by (value if it works) / (effort to find out). Each entry says what
exists now, what the next step actually is, and how you would know it worked.

---

## Done: exact D/mu above ten million states (finding 6)

**DONE (December 2026).** `twistlab/solvers/diameter/coord.py` is a
coordinate BFS built from the geometry-derived piece decomposition, and
`large.py` runs it on the Pyraminx with tips and the 3x3x3 corner group in
both metrics (75 to 88 million states). Finding 1 now covers 14 groups, and
finding 6 shows a 24-fold cover leaves D/mu unchanged while an 81-fold product
raises it.

**Next step.** A *generic* group in the 10^7 to 10^9 range, one that is
neither a cover nor a product of something already measured. The 3x3x3
`<U,R>` subgroup is the obvious candidate, but its corner and edge
permutations are coupled, so the dense index here would be about 10^5 times
larger than the group. It needs a ranked coordinate for the reachable
permutation pairs (or a hash-based visited set) before it fits in memory.

*Done when:* one generic group above 10^7 states has exact D and mu, and
finding 1's Spearman figure includes it.

---

## 1. Verify or falsify the 54-move 4x4x4 OBTM claim

**Composition step DONE (see `twistlab/audit/obtm54.py` and FINDINGS.md finding 4).
The 18 and the 16 remain open.**

A July 2026 speedsolving post claims the 4x4x4 OBTM upper bound improves from
55 to 54, via a new exact 18-move bound on the combined phase 1+2 reduction,
combined with published 16-move (phase 3) and 20-move (reduced 3x3x3) bounds.
The author published a repo with certificates and verification scripts and
explicitly invited scrutiny of the phase boundaries, parity handling, and coset
composition.

This is auditing, not original computation, which is why it is first. The
artifact is public, the claim is falsifiable, and `twistlab/core/` already has a
verified 4x4x4 with the group order confirmed
(`|G| = 24·N·(4!)⁶/2`, matching Hirata's N exactly).

**Pin the metric before touching anything.** OBTM counts an outer block turn as
one move; the 67-82 figures elsewhere in this repo are HTM and block-turn
metrics. Comparing across them without conversion is the most common error in
this literature and the fastest way to a wrong conclusion in either direction.

**What is done.** The metric composition was audited independently and holds:
the outer-turn subgroup of a geometry-derived 4x4x4 is exactly |3x3x3| x 2048,
so the 20-move theorem lifts with no surcharge, and the subgroup provably
contains no parity states. That localises all residual risk onto the phase-3
exit domain.

Artifact integrity was also checked: every retained file matches the SHA-256
manifest in the claim's own composition certificate (3 of 8 present, 0
mismatched, 5 held in the release), and the retained phase-2 depth histogram
matches the published one.

**What is left.** Reproduce the phase 1+2 18-move SAT certificate, or produce
the phase-3 exit-domain certificate that nobody currently has. The second is
the higher-value target, because the audit shows the whole composition rests
on it.

The `proof-artifacts-v1` release page is reachable, so the 3.45 GB phase-1
payload is obtainable given bandwidth and disk, the barrier is size and
compute, not access. Reproducing the phase-2 BFS independently would require
reimplementing the upstream solver's exact centre-code encoding, which is a
substantial reverse-engineering job on its own.

*Done when:* the 18-move certificate is independently reproduced, or a
specific step is shown to fail.

---

## 2. Run `twistlab/analytics/` on the real WCA export

**Blocked on data access.** The routes tried, and the sources that were
reachable but unusable, are listed once in the README under "The one open
blocker". On an unrestricted machine this is a download plus a loader.

Loader spec: TSV zip to a per-competitor series of (competition date, single,
average). Export v2 replaced `results.value1-5` with a `result_attempts`
table, renamed tables to snake_case, and changed `persons.id` to
`persons.wca_id`, which breaks most v1-era analysis code. The fit already
refuses to run on fewer than 30 independent competitors
(`require_independent_units` in `twistlab/analytics/curves.py`).

*Done when:* `twistlab/analytics/validate.py` runs on real careers and M1 in
MODELED.md can move to FINDINGS.md.

## 3. Calibrate `twistlab/ergonomics/`

**An afternoon of data collection. Turns seven "undecided" verdicts into answers.**

The model structure is complete and the parameters are seven scalars. A few
hundred timed executions would pin them down, a stackmat, or video with frame
counting, over a set of algorithms chosen to separate the parameters (pure
`<R,U>` for `flick`, algorithms with a forced regrip for `regrip`, half-turn
versus quarter-turn pairs for `double`).

Then the real headroom: use the cost model as a **search objective** rather
than a re-ranker. Re-ranking can only pick from algorithms that move-count
search happened to surface. Searching directly on predicted time would find
algorithms nobody has, and the same DP already handles OLL and every other case
set in `algdb`.

*Done when:* `robustness.py` reports decided verdicts on all nine cases.

---

## 4. Finish the FMC skeleton generator

**A week. The pieces exist and are tested individually.**

`blocks.py` solves the 2x2x2 block exactly (253,440 coordinates, max distance
8, all optimal solutions in ~1ms). `insert.py` finishes skeletons exhaustively
over slots. What is missing is the middle: take each optimal block solve,
extend to 2x2x3 and beyond, and hand the result to the insertion finder.

Two failed approaches are already documented in `twistlab/fmc/README.md` so they are not
repeated: scoring straight at the leftover finds nothing, and greedy block
progress plateaus at 4 of 6 pieces because completing a block requires
temporarily breaking it.

Domino Reduction landed in `twistlab/fmc/dr.py` and `twistlab/fmc/search.py` late in
development and is **unverified**: the modules import, but `python -m
fmc.search` did not finish inside the time budget available, and there are no
tests for either. Treat them as a draft. First step is a timing profile and a
correctness test against known DR cases, not new features, the block solver
in this same package was 78x slower than it should have been for a reason that
only profiling revealed.

*Done when:* end-to-end mean finished move count is reported on random
scrambles. Anything under 30 is respectable for an automated first pass;
humans reach 20-25 over a full hour.

*Repeatable lesson from this package:* test from a clean checkout, not from
your working tree. `cycles.pkl` is generated, and the generator's defaults
produced 992/1008 corner coverage while the working tree held a 1008/1008
table built with non-default arguments. Every test passed locally and a fresh
clone failed. Defaults must reproduce shipped results.

---

## 5. Rubik's Clock exhaustive BFS

**A weekend. No published God's number exists.**

Small state space relative to the 3x3x3 and plausibly tractable with the
machinery in `twistlab/solvers/diameter/exact.py`, which already does complete BFS with
disk caching. The catch is that Clock is not a face-turning puzzle, so it needs
a new representation rather than a new `twistlab/core/` puzzle, pins and dials, not
sticker permutations.

*Done when:* a complete BFS produces a diameter and a depth distribution.

---

## 6. Tighten the Kilominx bounds

**Moderate compute. The gap is already narrow (18-34).**

Nearest neighbour to work already done. The Minkwitz chain in
`twistlab/solvers/minkwitz/` runs on any puzzle in `twistlab/core/` without modification, so a
Kilominx definition in `twistlab/core/` gets an upper bound immediately. Given the
Megaminx experience, expect the generic bound to be loose against a staged
one, the interesting question is by how much on a smaller group.

---

## 7. Square-1

**Hardest and most open. Nobody has published a rigorous result.**

Genuinely different: moves change the puzzle's outer shape, so the state graph
is not a Cayley graph on a single permutation group and none of `twistlab/core/`'s
geometry-derived machinery applies directly. High novelty if it works, and the
representation problem is the whole project.

---

## Smaller items

- **`algdb` symmetry reduction.** 4x on table size and branching via
  y-conjugation, which would unblock proven-optimal HTM results (currently
  capped at coverage 9 by a pure-Python ceiling of ~2-3M table entries).
- **Prove the 3-cycle database optimal.** `twistlab/fmc/` algorithms are shortest-found,
  not proven optimal. `algdb`'s meet-in-the-middle engine could prove it per
  case, hours, not minutes, at ~1000 corner cases.
- **Edge 3-cycle coverage.** 1272/1760 (72%). Compute budget, not a structural
  limit; corner coverage is already complete at 1008/1008.
- **Megaminx solver under 50 moves.** Would make a demigod bound on the
  Megaminx worth having. This is a real research project of the same shape as
  CayleyPy's contribution on large cubes, not an afternoon.
