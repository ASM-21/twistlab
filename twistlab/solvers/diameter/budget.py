"""What a Megaminx demigod run would actually cost.

    python -m solvers.diameter.budget

Megaminx is the one target that survives the analysis in README.md: it is a
genuine Cayley graph, its diameter is open, and no constructive bound is well
established. So it is worth costing properly rather than hand-waving.

Three inputs set the price, and only one of them is the part the brief
worried about.

**C, the a-priori distance bound.** Hoeffding needs a range for the random
variable, so the method needs some already-known upper bound on the diameter
before it can prove a better one. Merino & Subercaseaux use the "human's
number" 205 for the 3x3x3. No analogous published constant exists for the
Megaminx, and sample complexity scales as C^2, so this constant is worth more
than any amount of sampling cleverness.

**epsilon, the precision on mu.** Since the bound is floor(2*(mu+eps)), an
error of eps costs 2*eps moves. Getting inside a single move of the ceiling
means eps = 0.5.

**The solver.** Every sample needs one solve, and the bound is 2 * the solver
mean, so solver quality sets the floor and solver speed sets the wall-clock.
"""

from __future__ import annotations

import math

# Estimated from Hirata's recursion with our own Megaminx level counts.
MEGAMINX_MU = 49.5
MEGAMINX_D_EST = 53

# Plausible values for the a-priori bound C, since none is published.
C_VALUES = [
    (100, "an optimistic reduction-method worst case"),
    (200, "a plausible worst case for a full method"),
    (300, "a conservative one"),
    (116, "PUBLISHED best (Botz staged solver) -- use this one"),
    (660, "from solvers/minkwitz; generic, but 5.7x worse than published"),
]

EPSILONS = [(0.5, "within 1 move of the ceiling"),
            (1.0, "within 2 moves"),
            (2.0, "within 4 moves")]

DELTA = 1e-10


def samples_needed(C: float, eps: float, delta: float = DELTA) -> int:
    """Hoeffding: s >= C^2 ln(1/delta) / (2 eps^2)."""
    return math.ceil(C * C * math.log(1.0 / delta) / (2.0 * eps * eps))


def main() -> None:
    print("Cost of a Megaminx demigod run")
    print(f"(estimated mu ~ {MEGAMINX_MU}, estimated diameter ~ {MEGAMINX_D_EST},"
          f" delta = {DELTA:g})")
    print()
    print("Samples required, by a-priori bound C and target precision eps:")
    print()
    hdr = "  ".join(f"{'eps=' + str(e):>9s}" for e, _ in EPSILONS)
    print(f"{'C':>5s}  {hdr}")
    print("-" * 42)
    for C, _ in C_VALUES:
        cells = "  ".join(f"{samples_needed(C, e):>9,}" for e, _ in EPSILONS)
        print(f"{C:>5d}  {cells}")
    print()
    for C, why in C_VALUES:
        print(f"  C = {C:<4d} {why}")
    print()

    print("Wall-clock, at eps=0.5 and one solve per sample:")
    print()
    print(f"{'C':>5s} {'samples':>12s} {'at 1k/s':>10s} {'at 100/s':>10s} "
          f"{'at 10/s':>10s}")
    print("-" * 52)
    for C, _ in C_VALUES:
        s = samples_needed(C, 0.5)
        print(f"{C:>5d} {s:>12,} {_dur(s / 1000):>10s} {_dur(s / 100):>10s} "
              f"{_dur(s / 10):>10s}")
    print()
    print("So the sampling itself is cheap even at the conservative end: a few")
    print("million solves. That is hours on one machine, not a research")
    print("programme. It is the wrong thing to optimize.")
    print()

    print("What actually gates the result:")
    print()
    need = MEGAMINX_MU
    print(f"  1. A solver averaging under ~{need:.0f} moves. The bound is")
    print(f"     2 * (solver mean), so a solver averaging m certifies 2m. At")
    print(f"     m = {need:.0f} that is {2 * need:.0f}, against an estimated true")
    print(f"     diameter of {MEGAMINX_D_EST}. A solver averaging 150 -- which is")
    print(f"     roughly where reduction methods sit -- certifies 300, i.e.")
    print(f"     nothing.")
    print()
    print("  2. C is DONE, and from the literature rather than from us:")
    print("     the published Megaminx upper bound is 116 (Botz), against 660")
    print("     from solvers/minkwitz. Since sample cost scales as C^2, using")
    print("     116 instead of 660 cuts the sampling requirement by ~32x.")
    print("     Either way this is no longer the blocker.")
    print()
    print("  3. The two-stage trick. Merino & Subercaseaux swap C=205 for")
    print("     C=20 on states their solver handles quickly, which is what")
    print("     makes their sample count tractable. The Megaminx analogue")
    print("     needs the solver from (1) before it can be set up.")
    print()
    print("Ordering: solver first, then C, then sampling. The sampler in")
    print("sampler.py is already done and validated (spec_state_count matches")
    print("1.007e68 exactly), so it is not on the critical path.")


def _dur(seconds: float) -> str:
    if seconds < 90:
        return f"{seconds:.0f}s"
    if seconds < 5400:
        return f"{seconds / 60:.0f}m"
    if seconds < 172800:
        return f"{seconds / 3600:.1f}h"
    return f"{seconds / 86400:.1f}d"


if __name__ == "__main__":
    main()
