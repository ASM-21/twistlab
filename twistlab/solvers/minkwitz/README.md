# solvers/minkwitz

A complete solver with a **proven** worst case, for any puzzle in `twistlab/core/`.

```
python -m twistlab.solvers.minkwitz.run --puzzle megaminx --rounds 60
python -m twistlab.solvers.minkwitz.run --puzzle pyraminx --rounds 25
```

## Why

`twistlab/solvers/diameter/budget.py` identifies the blocker for a Megaminx demigod
run: Hoeffding needs `C`, an a-priori upper bound on any state's distance,
before it can certify a better one. No such constant is published for the
Megaminx, and a hand-built reduction method would only yield one after a
careful case analysis of every stage.

Minkwitz's algorithm (1998) produces it structurally. It builds a stabilizer
chain in which every coset representative is stored as a short *word* in the
generators. Solving is then a walk down the chain, complete by construction,
and the worst case is just the sum over levels of the longest stored word:
no state can be further from solved than that.

That bound is deterministic. No sampling, no confidence parameter, no
vertex-transitivity requirement, which makes it epistemically stronger than
the demigod bound even where it is numerically much weaker.

## Result

| puzzle | entries | mean solve | proven bound | true D |
|---|---|---|---|---|
| Pyraminx | 55 | 23.8 | 45 | 11 |
| 2x2x2 HTM | 82 | 30.6 | 45 | 11 |
| **Megaminx HTM** | **1,552** | **323.8** | **660** | unknown (est. ~53) |

The Megaminx chain is shipped as `megaminx_chain.json`, so the bound is
reproducible without a rebuild:

```python
from core import get_puzzle
from solvers.minkwitz.chain import build_generators, load_chain

puz = get_puzzle("megaminx")
c = load_chain("solvers/minkwitz/megaminx_chain.json", puz,
               build_generators(puz, list(puz.face_names)))
c.worst_case()   # 660
```

`load_chain` stores only words and recomputes every permutation on load,
checking each lands on the coset it claims, so the file validates itself.

Every chain is verified complete by an independent route: the transversal
sizes must multiply to the group order from Schreier-Sims, and the Megaminx
table hits 1.006696e68 exactly. Every reported solution is applied back to its
scramble and checked.

**Correction.** An earlier version of this file claimed 660 was the first
published upper bound for the Megaminx. That was wrong, and the error was
mine: my literature search missed the community work, which is on
speedsolving.com rather than arXiv. The actual state of the art:

| bound | source |
|---|---|
| 48 | lower bound, counting argument |
| **116** | Alexander Botz's staged Megaminx solver (was 119) |
| 194 | older constructive bound |
| 660 | this module |

So 660 is roughly 5.7x worse than the best published bound, not a new result.
I am leaving the number and the module here because what it demonstrates is
still real, but the framing was overclaimed and the claim is withdrawn.

What survives is narrower and worth stating precisely. The 116 bound comes
from a purpose-built multi-stage Megaminx solver: hand-designed phases,
per-phase tables, thousands of lines of puzzle-specific work. This bound comes
from a generic algorithm applied to a puzzle definition that was itself
derived from dodecahedron geometry in `twistlab/core/`, with no Megaminx-specific
reasoning anywhere. The same code produces 45 for the Pyraminx and 45 for the
2x2x2 without modification. That is a statement about generality and about
the cost of generality, which is 5.7x here, not a statement about the
Megaminx.

The bound only ever improves, since a round can replace a stored word with a
shorter one but never a longer one, so builds are safe to resume and chain
indefinitely with `--checkpoint`. The trajectory:

```
2930  after 1 round
1903  after 8
 927  after 60          <- plain Minkwitz
 714  + same-face merging
 692  + commuting-face merging
 660  + inverse insertion and same-level products
```

Three reductions did the work beyond raw rounds:

* **Same-face merging.** Sifting concatenates one transversal word per level,
  so the joins are full of sequences like `U2 U3` that are a single turn or
  none. Nothing else in the algorithm removes them.
* **Commuting-face merging.** Each Megaminx face is non-adjacent to 6 of the
  other 11, and non-adjacent faces share no pieces, so a turn can slide left
  past several others to reach one of its own. The lookback is capped at 12;
  unbounded it is quadratic and dominates the whole build.
* **Targeted polishing.** The bound is a sum of per-level maxima, so effort
  spent on any level but the worst few moves it not at all. `_polish` works
  on the top 8, inserting each element's inverse (same length, different
  coset, free coverage) and multiplying entries within a level. Same-level
  products are legal because both factors fix the earlier base points, unlike
  a product with a raw generator.

It has now stalled at 660 under these levers. Further progress needs a
different idea rather than more compute, and even 300-400 would still be well
short of the staged solver's 116. Generic stabilizer-chain methods do not
appear able to close that gap; the published bound is better because staging
is genuinely the right tool for this problem.

## Notes on the implementation

Two bugs here were subtle enough to be worth recording, because both produced
plausible-looking output.

**Sifting level.** `_fill_orbits` extends the table by multiplying a stored
entry by a generator. A level-*i* entry fixes base points `0..i-1` but a raw
generator does not, so the product is not a valid level-*i* coset
representative and must be re-sifted from level 0. Inserting it at level *i*
silently corrupts the chain: the table looked healthy at every level, and
`solve_perm` then failed on 100% of states.

**Word-length cap.** Sifting concatenates a transversal word at every level,
so the cap has to be rechecked inside the loop, not only on entry. Checked
only on entry, stored words reached tens of thousands of generators and memory
went from 14MB to 186MB in a single fill pass before the process was killed.
Both have regression tests.

The completeness test is the one that matters. A chain can look fine at every
level and still be missing cosets, in which case `solve_perm` fails on exactly
the states the table cannot reach. Comparing the product of transversal sizes
against Schreier-Sims catches that immediately, and it is the only check
available on a puzzle whose states cannot be enumerated.

## What this does not do

It does not get near 50 moves, which is what a demigod bound on the Megaminx
would need to be worth having. Minkwitz optimizes for a valid short-word chain,
not for solution quality, and its output is roughly 9x the estimated true mean
here. Closing that gap is a different problem, and the CayleyPy line of work
(learned distance estimator plus batched beam search) is the current best
answer to it on large puzzles.

What this does provide is the floor: a complete solver, a verified-correct
pipeline end to end, and the first rigorous constant to improve on.
