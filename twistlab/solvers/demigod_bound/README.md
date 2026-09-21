# solvers/demigod_bound

The statistical layer of the demigod method, plus the check that decided the
method should not be applied to the 4x4x4.

## Contents

- `estimator.py` — Hoeffding bound on the mean solve length, and the diameter
  bound `floor(2 * (xbar + pad))` that follows from it.
- `vertex_transitivity.py` — tests whether a puzzle's *visible state* graph is
  vertex-transitive, and whether the colour stabilizer is normal.
- `inequality_check.py` — direct verification of `D < 2*mu` on enumerable
  puzzles.
- `budget.py` — sample-complexity arithmetic.

## The finding

`D < 2*mu` requires vertex-transitivity. Merino & Subercaseaux get that free
from "every Cayley graph is vertex-transitive", which needs every piece to be
distinguishable. That holds for the 3x3x3 and fails for the 4x4x4, whose four
same-coloured centres per face are interchangeable: visible states are cosets
of the colour-preserving subgroup `H`, so the graph is a Schreier coset graph,
and those inherit vertex-transitivity only when `H` is normal.

`H` is not normal on the 4x4x4. From the group computation in `twistlab/core/`:

```
|G| = 24 * N * (4!)^6 / 2      exact, verified against Hirata's N = 7.401e45
|H| = (4!)^6 / 2 = 95,551,488
```

so reachable centre permutations form an index-2 subgroup of `(S4)^6` which
still contains 3-cycles. Conjugating a 3-cycle of three U centres by a move
that sends one of them to another face gives a permutation outside `H`.

Since that removes the proof but not necessarily the property, the failure was
tested directly on a puzzle small enough to enumerate: a 2x2x2 with opposite
face colours merged, which manufactures the same defect in 25,515 visible
states. It comes back with 9 distinct distance profiles and eccentricities of
both 8 and 9. **Provably not vertex-transitive.**

The bound happened to survive numerically there, but for an unnerving reason:
the solved state is an outlier, further from everything than a typical vertex,
so sampling distances-from-solved overestimates the mean and the bound comes
out conservative. That is luck, not a theorem, and nothing fixes the direction
of the error in general.

See `twistlab/solvers/diameter/README.md` for what this implies and where the method
should be pointed instead.

## Note

This module was written in a parallel work session. Tests were added afterwards
in `tests/test_demigod_bound.py`, covering bound soundness on a puzzle with a
known diameter and the vertex-transitivity detection above.
