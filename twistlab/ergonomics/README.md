# ergonomics

Predicted execution time instead of move count, and the reason `algdb`'s
move-count wins turned out not to be wins.

```
python -m twistlab.ergonomics.rank         # re-rank algdb output by predicted time
python -m twistlab.ergonomics.robustness   # which verdicts survive uncalibrated params
```

## The finding

`twistlab/algdb/` proved that five taught PLL algorithms are beatable on move count,
one of them by eight moves, and I flagged at the time that the 13-move Na-perm
replacement would probably execute slower despite being shorter. That was a
guess. This settles it, and the answer is stronger than the guess:

**Not one of the nine move-count improvements survives as a robust
execution-time improvement.** Two are robustly worse than the taught
algorithm, and seven are undecided at the model's precision.

| alg | case | moves saved | faster in sweep | median margin | verdict |
|---|---|---|---|---|---|
| Na | PLL08 | 8 | 56% | -0.07s | UNDECIDED |
| Y | PLL10 | 4 | 32% | +0.15s | UNDECIDED |
| Nb | PLL21 | 4 | 84% | -0.32s | UNDECIDED |
| Jb | PLL05 | 3 | 40% | +0.05s | UNDECIDED |
| Ua | PLL03 | 2 | 38% | +0.05s | UNDECIDED |
| Ub | PLL04 | 2 | 38% | +0.05s | UNDECIDED |
| H | PLL20 | 2 | 1% | +0.28s | **taught faster** |
| Ra | PLL17 | 2 | 88% | -0.16s | UNDECIDED |
| Rb | PLL14 | 1 | 0% | +0.50s | **taught faster** |

Move count and predicted time are close to uncorrelated across these rows. The
case saving the most moves (Na, eight) is undecided; the case saving the fewest
(Rb, one) is the most robustly *worse*. Whatever the community optimised these
algorithms for over two decades, it was not move count, and move-count search
alone produced zero actionable replacements.

## Model

A human picks a fingering, not just a move sequence, so the cost of an
algorithm is the cost of its cheapest legal fingering. That makes this a
shortest-path problem: states are grips, edges are executions of the next move
from a grip, and regrips are edges that consume time without turning anything.
Solved exactly by DP over (move index, grip).

```
cost(alg) = min over grip sequences of
            sum(move cost | grip, previous hand) + sum(regrip costs)
```

Three behaviours fall out of the structure rather than being asserted:

* `D` and `B` are expensive because no grip turns them cheaply without a
  regrip, not because a lookup table says so. `B` in particular is
  unreachable from a normal grip, so the model must pay for access.
* Alternating hands is cheap because consecutive same-hand moves pay a finger
  reset that alternating ones avoid. This is why `<R,U>` algorithms rate well.
* Half turns cost less than two quarter turns, so half-turn-heavy optimal
  algorithms are not automatically penalised. The model has to decide, and
  sometimes it says they are fine.

A time comparison is also legitimate across move-set restrictions where a
move-count comparison is not. `algdb` could only hold a 3-gen optimum against
3-gen algorithms, since a 13-move RUF algorithm and a 17-move algorithm using
`D` are not commensurable in move count. Seconds are commensurable, so the
comparison this enables is strictly wider than move counting allows.

## Calibration, or the lack of it

**The model is not calibrated.** The seven parameters are plausible values in
seconds, not fitted ones, because published per-algorithm timings are not
reachable from this sandbox. No single predicted time here means anything.

What can still be salvaged are comparative claims that do not depend on the
parameter values, and `robustness.py` is how they are separated: perturb every
parameter by ±50%, independently, 400 times, and record how often each verdict
flips. A verdict near 0 or 1 is a property of the algorithms; a verdict near
0.5 is a property of my guesses and is reported as UNDECIDED rather than as a
result. Only 2 of 9 came out decided.

This is also what keeps the headline honest. Na beats the taught version by
0.12s at default parameters, which sounds like a finding until you notice that
0.12s is smaller than the effect of nudging the regrip cost alone. Move count
said "8 moves better"; the defaults said "barely better"; the sweep says
"unknown". The last one is correct.

## Validation without calibration

`tests/test_ergonomics.py` asserts qualitative agreement with things the
community already knows, since those are checkable where absolute times are
not:

* `<R,U>` algorithms require zero regrips
* `R D R' D'` is slower than `R U R' U'`, and `R B R' B'` slower than `R F R' F'`
* the sexy move is the fastest per move among a set of its awkward mirrors
* known-fast algorithms (sexy, Sune, Antisune) all outrank known-slow ones
  (both A-perms, which use `B`)
* the T-perm lands between 0.5s and 4s, which no sane parameter set should exit

The predicted turns-per-second ranking is the broader sanity check, and it
comes out community-plausible without being tuned to: Ua, Ub, the dot-OLL,
Sune and Antisune at the top; both A-perms and the Z-perm at the bottom.

## What is missing

Timing data, and nothing else. The model structure is complete and its
parameters are seven scalars that a few hundred timed executions would pin
down — the calibration target is small and the experiment is cheap. Until then
this module ranks, it does not measure.

Two extensions worth noting once calibrated: the same DP handles OLL and any
other case set already in `algdb`, and the cost model is the natural objective
for a *search* that optimises predicted time directly rather than re-ranking
move-optimal candidates after the fact. The second is where the real headroom
is, since re-ranking can only pick from algorithms move-count search happened
to find.
