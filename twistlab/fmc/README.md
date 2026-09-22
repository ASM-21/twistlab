# fmc

An insertion finder for Fewest Moves, built on the piece of the problem that
decides whether such a tool is any good: exact cancellation.

```
python -m twistlab.fmc.algs      # build the 3-cycle database (~1 min)
python -m twistlab.fmc.insert    # find insertions for generated skeletons
python -m twistlab.fmc.bench     # how much searching slots is worth
```

## Context

FMC gives one hour to find the shortest solution to a single scramble. The
world record single is 16 moves (Sebastiano Tronto, 2019); competitive means
sit around 20-25. Nobody reaches those numbers by solving straight through.
The standard route is to build a *skeleton* -- a partial solution leaving a
few pieces unsolved, usually a 3-cycle -- and then splice a short algorithm
into the middle of it so that moves cancel at both joins. Existing tooling for
this is Insertion Finder (xuanyan) and Nissy (Tronto); this is an independent
implementation of the same core problem.

## Why cancellation is the whole problem

An insertion's cost is not the length of the algorithm. It is the length of
the algorithm minus what cancels against its neighbours, and that depends
entirely on *where* it goes. So the ranking must be on spliced length, never
on algorithm length, an easy mistake, since the algorithm is what you look
up.

`moves.py` cancels exactly, including the case naive implementations miss:
cancellation *through* a commuting move. On a 3x3x3 opposite faces commute, so

```
R L R'   ->  L        two moves cancel across the L
F B2 F2  ->  B2 F     F and F2 merge across the B2
```

An adjacent-token pass sees neither. Since opposite faces are the only
commuting pairs, a lookback of two is exhaustive rather than heuristic. Tests
check that cancellation never changes the permutation, over hundreds of random
sequences.

## The algebra

Derived in `skeleton.py` rather than asserted, and pinned by tests.

**NISS.** Competitors switch between the scramble and its inverse mid-solve.
With `N` the moves on normal and `I` the moves on inverse, the solution is
`W = N + invert(I)`. After `N` the state is `S·N`, so the inverse scramble is
`(S·N)^-1`; solving it with `I` gives `I = S·N`, hence
`S·(N + invert(I)) = e`.

**Insertions.** Splicing `A` at slot `i` of `W`, with `P = S·W[:i]` and
`Q = W[i:]`, works exactly when `P·A·Q = e`, so

```
A = Q · X^-1 · Q^-1        where X = S·W is the leftover
```

This is the load-bearing observation. The required insertion at every slot is
a *different conjugate* of the same cycle, so one database of 3-cycles serves
all slots, and the slots are genuinely different problems rather than one
problem tried in several places. A test asserts the conjugates really do
differ, if they collapsed to one permutation, searching slots would be
pointless.

## The database

Keyed by exact permutation, since that is what a slot demands.

Enumerating short sequences and filtering for 3-cycles is not an option: a
pure corner 3-cycle needs about 8 moves and a full sweep to that depth is
~10^10 states. Commutators land in the right subgroup by construction, which
is why the technique exists at all. Generation is `[A,B] = A B A' B'` over
short `A` and `B`, then conjugation by setups.

| | covered | total | mean length |
|---|---|---|---|
| corner 3-cycles | **1008** | 1008 (100%) | 10.7 |
| edge 3-cycles | 1272 | 1760 (72%) | |

Corner coverage is complete, which matters because corner 3-cycles are the
common skeleton leftover. Edge coverage lags because edge 3-cycles need longer
commutators than this enumeration reaches; the gap is a compute budget, not a
structural limit.

These are shortest-found, not proven optimal. `twistlab/algdb/`'s meet-in-the-middle
engine could prove optimality per case, but at ~1000 corner cases with a
per-case forward search that is hours, and near-optimal insertions rank slots
correctly regardless.

## What searching slots is worth

Benchmarked on skeletons constructed to leave a *known* 3-cycle, pick `W` and
`X`, define the scramble as `S = X·W^-1`, and `S·W = X` by construction. That
gives ground truth before the finder runs, which scrambling at random and
hoping does not.

| skeleton | usable slots | alg | best | worst | gap | max gap |
|---|---|---|---|---|---|---|
| 10 | 9.2 | 10.7 | 18.4 | 21.1 | 2.8 | 8 |
| 14 | 12.5 | 10.7 | 21.5 | 24.8 | 3.3 | 8 |
| 18 | 15.9 | 10.6 | 25.1 | 28.8 | 3.7 | 8 |
| 22 | 19.0 | 10.6 | 28.9 | 32.8 | 3.9 | 9 |

`gap` is the cost of not searching: moves between the best slot and the worst
one that still admits an insertion. It averages 3-4 and reaches 8-9. In an
event where the record is 16 and means sit near 20, three moves is not a
detail, it is the difference between a good result and an ordinary one. The
gap grows with skeleton length, because a longer skeleton offers more places
to cancel against.

Every reported insertion is applied back to its scramble and verified to
solve, in the benchmark and in the tests.

## Limits

**Skeleton generation is partially built** (`blocks.py`, `skeletons.py`), and
the block stage works: an exact solver for the 2x2x2 DBL block that returns
*all* optimal solutions in about a millisecond. The full generator is not
finished -- see "Skeleton search" below.

**No DR.** Domino Reduction is how modern low-move solutions are actually
found, including the 16, and is not implemented here. Nissy is the reference
tool for that step.

**Multiple insertions are shallow.** `solve()` does beam search for up to two
insertions, but the partial-insertion step samples slots rather than sweeping
them, so it is a working sketch rather than a competitive multi-insertion
search. Single insertions are exact and exhaustive over slots.


## Skeleton search (partial)

`insert.py` finishes skeletons; finding them is the other half and the harder
one. Three attempts, two of which failed in ways worth recording.

**Scoring straight at the leftover fails.** Beam search scored on "is the
remainder a 3-cycle" finds nothing: from a random scramble no 3-cycle is
reachable within any searchable depth, so every node scores alike and the beam
wanders. Measured, zero skeletons at depth 10 with a beam of 800.

**Greedy block progress also fails.** Scoring on "how many block pieces are
placed" plateaus at 4 of 6 and never finishes, at any depth up to 10, because
completing a block usually requires temporarily breaking it. The score has to
go down before it can go up, and a greedy beam cannot see that.

**Exact block solving works.** The block subproblem is small enough to
enumerate outright, so `blocks.py` builds the whole coordinate space by BFS
and solves by walking the exact distance gradient. 253,440 coordinates,
maximum block distance 8, mean optimal 2x2x2 block 6.1 moves, every optimal
solution returned in about a millisecond.

Two bugs here are worth recording because neither announced itself.

*The coordinate has to be pieces, not colours.* Tracking the colours at the
block's home facelets looks natural and is wrong: a move brings in stickers
from outside the tracked set whose colours the coordinate does not determine,
so moves are not well defined on it. It is a lossy projection, not a quotient.
BFS over it terminated at 76,996 entries -- apparently complete, actually far
short of the real 253,440 -- and returned solutions that did not solve the
block. Tracking each block piece's slot and orientation gives a genuine
quotient, and the space then comes out at exactly 24 x 24 x 22 x 20, which is
the check that it is right.

*A later definition silently shadowed an earlier one.* An IDA* implementation
left below the gradient walk in the same module won the name `solve_block`, so
every call took the slow path: 78 seconds and 22 million node expansions for a
depth-6 block with two solutions. The module imported cleanly and the answers
were correct; the only symptom was the runtime. Found by profiling, not by
reading.

What remains is joining the stages: take each optimal block solve, extend to a
2x2x3 and beyond, and hand the result to `insert.py`. The pieces are built and
tested individually; the end-to-end generator is not finished, so the
`fmc.skeletons` entry point is a working sketch rather than a competitive
solver.


## Shortest edge orientation (FINDINGS.md finding 5)

`dr.py` builds exact EO and DR tables; `search.py` finds the exact best total to
the domino state by IDA*; `axes.py` repeats that under all six axis
assignments. The figures, including the rescoping from a fixed axis to all
axes, are in FINDINGS.md finding 5 and `results/eo.json`. Test it on your own
scrambles with `twistlab eo --scrambles your_scrambles.txt`.
