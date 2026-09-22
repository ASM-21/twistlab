"""MODEL NOTICE: uncalibrated. Parameters are plausible seconds, not fitted
ones, and every result carries provenance="model_uncalibrated". The grip-state
DP is a reimplementation of prior community work; see LITERATURE.md.

Predicting execution time instead of counting moves.

The gap this exists to close showed up concretely in ``algdb/``: the
move-optimal replacement for the Na-perm is 13 moves against the taught 21,
but it is almost entirely half turns across three faces and would very likely
execute *slower*. Move count is not time.

Model
-----
A human picks a fingering, not just a move sequence. So the cost of an
algorithm is the cost of the cheapest legal fingering, and the natural
formulation is a shortest path: states are grips, edges are executions of the
next move from a grip, and regrips are edges that consume time without turning
anything.

    cost(alg) = min over grip sequences of
                sum(move cost | grip, previous hand) + sum(regrip costs)

This is solved exactly by dynamic programming over (move index, grip). Three
things fall out of the structure rather than being asserted:

* ``D`` and ``B`` are expensive because no grip makes them cheap without a
  regrip, not because a table says so.
* alternating hands is cheap because consecutive same-hand moves pay a finger
  reset the other hand does not.
* half turns cost less than two quarter turns, which is why move-optimal
  algorithms full of half turns are not automatically slow -- the model has to
  decide, and sometimes it says they are fine.

Calibration
-----------
Not calibrated. The parameters below are plausible values in seconds, not
fitted ones, because published per-algorithm execution timings are not
reachable from this sandbox. That makes any single predicted time meaningless.
What survives is *comparative* claims that hold across a wide sweep of
parameters, which is what ``robustness.py`` measures. A conclusion that flips
under a 50% parameter change is reported as undecided rather than as a result.
"""

from __future__ import annotations

PROVENANCE = "model_uncalibrated"

from dataclasses import dataclass, field

INF = float("inf")

# Which hand naturally drives each face.
HAND = {"R": "R", "L": "L", "U": "B", "D": "B", "F": "B", "B": "B"}

# Grips: what the hands are configured for. HOME is the standard grip.
GRIPS = ("home", "d_access", "b_access")


@dataclass(frozen=True)
class Params:
    """All timings in seconds. Plausible, not fitted -- see module docstring."""

    flick: float = 0.09          # index or ring on R/L/U from home
    double: float = 0.15         # a half turn as one motion
    push: float = 0.16           # thumb push, e.g. F from home
    awkward: float = 0.30        # reachable but bad, e.g. D from home
    regrip: float = 0.22         # re-seating the hands
    same_hand: float = 0.05      # finger reset when one hand turns twice
    wrist: float = 0.12          # wrist turn rather than a finger

    def base(self, face: str, turns: int, grip: str) -> float:
        """Cost of one turn of ``face`` by ``turns`` quarters, from ``grip``."""
        half = turns == 2
        if face in ("R", "L", "U"):
            c = self.double if half else self.flick
            return c
        if face == "F":
            c = self.double if half else self.push
            return c
        if face == "D":
            if grip == "d_access":
                return self.double if half else self.flick
            return (self.double + self.awkward) if half else self.awkward
        if face == "B":
            if grip == "b_access":
                return self.double if half else self.push
            return INF  # no cheap way to turn B from a normal grip
        raise ValueError(face)


DEFAULT = Params()


def parse(alg: str) -> list[tuple[str, int]]:
    """'R U2 R\\'' -> [('R',1), ('U',2), ('R',3)]"""
    out = []
    for tok in alg.split():
        face = tok[0]
        rest = tok[1:]
        if rest in ("", "1"):
            turns = 1
        elif rest == "2":
            turns = 2
        elif rest in ("'", "3"):
            turns = 3
        elif rest == "2'":
            turns = 2
        else:
            raise ValueError(f"cannot parse {tok!r}")
        out.append((face, turns))
    return out


@dataclass
class Execution:
    seconds: float
    grips: list[str]
    regrips: int
    per_move: list[float] = field(default_factory=list)

    @property
    def n_moves(self) -> int:
        return len(self.per_move)

    @property
    def tps(self) -> float:
        return self.n_moves / self.seconds if self.seconds > 0 else 0.0


def execute(alg: str | list[tuple[str, int]], p: Params = DEFAULT) -> Execution:
    """Cheapest fingering of ``alg``, by DP over (move index, grip)."""
    moves = parse(alg) if isinstance(alg, str) else list(alg)
    if not moves:
        return Execution(0.0, [], 0)

    # state: (grip, hand that moved last). cost -> (total, backpointer)
    start = {(g, None): (0.0 if g == "home" else p.regrip, None)
             for g in GRIPS}
    table = [start]

    for i, (face, turns) in enumerate(moves):
        nxt: dict[tuple[str, str | None], tuple[float, object]] = {}
        for (grip, last_hand), (cost, _) in table[-1].items():
            if cost == INF:
                continue
            for g2 in GRIPS:
                move_cost = p.base(face, turns, g2)
                if move_cost == INF:
                    continue
                step = move_cost + (0.0 if g2 == grip else p.regrip)
                hand = HAND[face]
                if last_hand is not None and hand == last_hand:
                    step += p.same_hand
                key = (g2, hand)
                total = cost + step
                if key not in nxt or total < nxt[key][0]:
                    nxt[key] = (total, (grip, last_hand, move_cost))
        if not nxt:
            return Execution(INF, [], 0)
        table.append(nxt)

    # best final state, then walk the backpointers
    end_key = min(table[-1], key=lambda k: table[-1][k][0])
    total = table[-1][end_key][0]
    grips: list[str] = []
    per_move: list[float] = []
    key = end_key
    for i in range(len(moves), 0, -1):
        cost, back = table[i][key]
        grips.append(key[0])
        per_move.append(back[2])
        key = (back[0], back[1])
    grips.reverse()
    per_move.reverse()
    regrips = sum(1 for a, b in zip(grips, grips[1:]) if a != b)
    regrips += 1 if grips and grips[0] != "home" else 0
    return Execution(total, grips, regrips, per_move)


def cost(alg: str, p: Params = DEFAULT) -> float:
    return execute(alg, p).seconds


def compare(a: str, b: str, p: Params = DEFAULT) -> dict:
    """Head-to-head: move count against predicted time."""
    ea, eb = execute(a, p), execute(b, p)
    return {
        "a": a, "b": b,
        "a_moves": ea.n_moves, "b_moves": eb.n_moves,
        "a_sec": ea.seconds, "b_sec": eb.seconds,
        "shorter": "a" if ea.n_moves < eb.n_moves else
                   ("b" if eb.n_moves < ea.n_moves else "tie"),
        "faster": "a" if ea.seconds < eb.seconds else
                  ("b" if eb.seconds < ea.seconds else "tie"),
    }
