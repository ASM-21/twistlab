# algdb

Move-count-optimal last-layer algorithms under move-set constraints, searched
from scratch.

```
python -m twistlab.algdb.build --moveset ruf --depth 6 --forward 7 --family PLL
python -m twistlab.algdb.query --moveset ruf
python -m twistlab.algdb.query --compare
```

## Cases are generated, not typed in

`cases.py` enumerates every legal last-layer configuration from first
principles and collapses it under AUF (`g ~ U^i g U^j`):

* OLL: 3^4 corner orientations x 2^4 edge orientations, subject to the sum
  constraints, minus solved. **57 classes.**
* PLL: 4! corner x 4! edge permutations with matching parity, minus anything
  that is solved up to AUF. **21 classes.**

Those are the numbers the speedsolving community arrived at by hand, so
reproducing them exactly is the correctness check on the whole pipeline. A
Burnside count confirms 58 OLL orbits including solved.

## Search

Meet in the middle. One backward BFS table is built from the goal set and
reused by all 78 cases, which is what makes the run cheap.

The goal set differs by family, and this matters:

* **PLL** goal = fully solved, up to AUF (4 states).
* **OLL** goal = last layer *oriented*, permutation free (288 states). OLL
  only has to orient; where the pieces land is PLL's problem.

With the table complete to depth `B` and forward search to depth `F`, every
solution of length <= `B + F` is found (split any such solution at
`f = max(0, L - B)`). Scanning forward depth by depth and stopping once
`best <= (f - 1) + B` therefore returns a proven optimum, not just a short
algorithm. Every returned algorithm is re-applied to the case and checked.

Search-space pruning: consecutive turns of the same face are skipped, and
commuting face pairs are forced into one canonical order (`R L` explored,
`L R` not), which cuts HTM branching by about 37%.

## Results

| move set | family | proven optimal | optimum range | coverage |
|---|---|---|---|---|
| `ru` (2-gen) | PLL | 4 / 21 | 11, 11, 11, 15 | 20 |
| `ru` | OLL | 7 / 57 | 7 to 13 | 15 |
| `ruf` (3-gen) | OLL | 53 / 57 | 6 to 11 | 11 |
| `ruf` | PLL | 13 / 21 | 11 to 13 | 13 |
| `htm` | PLL | 5 / 21 | 9 | 9 |
| `htm` | OLL | 3 / 57 | 6 | 6 |

A row is marked optimal only when its length fits inside that run's coverage
bound. Solutions found through a partially-expanded ply are recorded, and
flagged, as valid-but-unproven rather than being passed off as optima.

Two independent confirmations that the pipeline is sound:

* Exactly four PLLs are reachable with two generators, and they are the four
  the community uses 2-gen algorithms for (Ua, Ub, H, Z). The optimum found
  for Ua and Ub is 11, matching the standard algorithms move for move.
* Twenty widely-taught PLL algorithms, fed in unlabelled, each identify onto
  a *distinct* enumerated case.

Unsolved entries are honest gaps, not failures: they mean no solution exists
within the coverage bound, and the database records that bound per row.

### Where the taught algorithms are not move-optimal

Five of the twenty reference PLLs are beaten on move count within their own
move set:

| alg | case | taught | optimal | saving |
|---|---|---|---|---|
| Na | PLL08 | 21 | 13 | 8 |
| Y | PLL10 | 17 | 13 | 4 |
| Nb | PLL21 | 17 | 13 | 4 |
| Jb | PLL05 | 14 | 11 | 3 |
| Rb | PLL14 | 14 | 13 | 1 |

Read these carefully, and then read `twistlab/ergonomics/README.md`, which now settles
the question: **none of these nine move-count wins survives as a robust
execution-time win.** Two are robustly slower than the taught algorithm and
seven are undecided. The Na row saves eight moves and comes out a coin flip on
predicted time; the Rb row saves one move and is the most robustly worse of the
lot. Move count and execution time are close to uncorrelated here.

So treat this table as input to the ergonomic ranking, not as a
recommendation to relearn anything. It is evidence that the community did not
optimise these algorithms for move count -- not evidence that it optimised
them badly.

Everything else in the reference set is confirmed move-optimal under its own
restriction: Ua, Ub, H, Sune, Antisune, the dot-OLL, Pi, T-OLL, L-OLL, and
both A-perms.

## Reference comparison

`reference.py` holds commonly-taught algorithms. They are **self-identifying**:
invert the algorithm, read the last-layer pattern it produces, and look up the
case. Nothing is labelled by hand, so a mistyped algorithm surfaces as
`UNIDENTIFIED` rather than silently attaching to the wrong case. (The entry
named `Bowtie` is deliberately wrong, as a live check that this works.)

Comparisons only run within the same move-set restriction. Holding a 3-gen
optimum against an algorithm that uses `D` or a cube rotation would be
meaningless.

## Limits

Pure-Python MITM tops out around 2-3M table entries. In practice that means:

* `ruf` reaches coverage 11 (OLL) and 13 (PLL). Four OLL and eight PLL cases
  have optima beyond that.
* `htm` reaches coverage 9. Most PLL optima are longer, so the HTM table is
  mostly gaps and should be treated as a lower bound of "at least 10".

Each extra ply costs about 6x in RUF and 13x in HTM, so closing these gaps is
not a matter of waiting longer. What it needs, in order of payoff:

1. **Symmetry reduction.** The move sets here are closed under conjugation by
   `y`, so the state space can be quotiented by the 4-element AUF group for a
   4x cut in both table size and forward branching.
2. **Batched numpy expansion.** Frontier as an `(N, 54)` uint8 array with a
   single gather per move, dedup via `np.unique` on a byte view. Should buy
   20-50x and moves the memory ceiling from dict overhead (~180 bytes/entry)
   to raw bytes (~48).
3. Native (Rust/C) core if depth 8+ tables are wanted.

4x4 parity cases are deliberately not attempted. Optimal parity algorithms run
to 15+ moves over a much larger generator set, which is several orders of
magnitude past what this engine can prove.
