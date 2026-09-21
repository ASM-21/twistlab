"""Compare found optima against commonly-taught algorithms.

Reference algorithms are *self-identifying*: inverting an algorithm and
reading off the resulting last-layer pattern tells you which case it belongs
to, so nothing has to be labelled by hand and a mistyped algorithm shows up
as "unidentified" instead of quietly attaching itself to the wrong case.

Comparisons are only made within the same move-set restriction. Comparing a
3-gen optimum against an algorithm that uses D, L or a rotation would be
meaningless.
"""

from __future__ import annotations

from dataclasses import dataclass

from twistlab.core import compose, inverse, power

from .cases import Case, LastLayer, enumerate_oll, enumerate_pll

# Widely taught PLL algorithms. Names are informational only.
PLL_REFERENCE: dict[str, str] = {
    "Ua": "R U' R U R U R U' R' U' R2",
    "Ub": "R2 U R U R' U' R' U' R' U R'",
    "H": "R2 U2 R U2 R2 U2 R2 U2 R U2 R2",
    "T": "R U R' U' R' F R2 U' R' U' R U R' F'",
    "Jb": "R U R' F' R U R' U' R' F R2 U' R' U'",
    "Y": "F R U' R' U' R U R' F' R U R' U' R' F R F'",
    "Ra": "R U' R' U' R U R D R' U' R D' R' U2 R'",
    "Rb": "R' U2 R U2 R' F R U R' U' R' F' R2 U'",
    "F": "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R",
    "Aa": "R' F R' B2 R F' R' B2 R2",
    "Ab": "R B' R F2 R' B R F2 R2",
    "Ga": "R2 U R' U R' U' R U' R2 U' D R' U R D'",
    "Gb": "R' U' R U D' R2 U R' U R U' R U' R2 D",
    "Gc": "R2 U' R U' R U R' U R2 U D' R U' R' D",
    "Gd": "R U R' U' D R2 U' R U' R' U R' U R2 D'",
    "Na": "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'",
    "Nb": "R' U R U' R' F' U' F R U R' F R' F' R U' R",
    "V": "R' U R' U' B' R' B2 U' B' U B' R B R",
    "E": "R B' R' F R B R' F' R B R' F R B' R' F'",
    "Z": "R B' R' B F R' F B' R' B R F2",
}

# A few standard OLL algorithms, same idea.
OLL_REFERENCE: dict[str, str] = {
    "Sune": "R U R' U R U2 R'",
    "Antisune": "R U2 R' U' R U' R'",
    "H (dot)": "R U R' U R U' R' U R U2 R'",
    "Pi": "R U2 R2 U' R2 U' R2 U2 R",
    "T (OLL)": "R U R' U' R' F R F'",
    "L (OLL)": "F R' F' R U R U' R'",
    "U (OLL)": "R2 D R' U2 R D' R' U2 R'",
    "Bowtie": "F' R U R' U' R' F R",
}


@dataclass
class RefResult:
    name: str
    alg: str
    family: str
    case_index: int | None
    length: int
    bases: frozenset[str]
    moveset: str | None


def _tightest_moveset(bases: frozenset[str]) -> str | None:
    for name, allowed in (
        ("ru", {"R", "U"}),
        ("ruf", {"R", "U", "F"}),
        ("htm", {"R", "U", "F", "D", "L", "B"}),
    ):
        if bases <= allowed:
            return name
    return None


class Identifier:
    """Maps an algorithm to the last-layer case it solves."""

    def __init__(self, ll: LastLayer | None = None):
        self.ll = ll or LastLayer()
        self.oll = {c.key: c for c in enumerate_oll(self.ll)}
        self.pll = {c.key: c for c in enumerate_pll(self.ll)}

    def identify(self, alg: str) -> tuple[str, Case | None]:
        ll = self.ll
        perm = ll.puz.parse(alg)
        undone = inverse(perm)

        # PLL: the inverse algorithm's own AUF class is the case
        c = self.pll.get(ll.auf_key(undone))
        if c is not None:
            return "PLL", c

        # OLL: read the orientation pattern the inverse algorithm produces
        state = ll.pc.do(alg_inverse_tokens(alg, ll))
        co = tuple(state[s][1] for s in ll.corners)
        eo = tuple(state[s][1] for s in ll.edges)
        if sum(co) % 3 == 0 and sum(eo) % 2 == 0:
            ident = (0, 1, 2, 3)
            key = ll.auf_key(ll.state_to_perm(ll.build(ident, co, ident, eo)))
            c = self.oll.get(key)
            if c is not None:
                return "OLL", c
        return "?", None


def alg_inverse_tokens(alg: str, ll: LastLayer) -> list[str]:
    out = []
    for tok in reversed(alg.split()):
        base = tok.rstrip("'23456789")
        rest = tok[len(base):]
        k = int(rest.rstrip("'") or 1)
        if rest.endswith("'"):
            k = -k
        from twistlab.core import order as perm_order

        o = perm_order(ll.puz.moves[base])
        k = (-k) % o
        out.append(base if k == 1 else (base + "'" if k == o - 1 else f"{base}{k}"))
    return out


def survey(ident: Identifier | None = None) -> list[RefResult]:
    ident = ident or Identifier()
    out: list[RefResult] = []
    for family, table in (("PLL", PLL_REFERENCE), ("OLL", OLL_REFERENCE)):
        for name, alg in table.items():
            fam, case = ident.identify(alg)
            toks = alg.split()
            bases = frozenset(t.rstrip("'23456789") for t in toks)
            out.append(
                RefResult(
                    name=name,
                    alg=alg,
                    family=fam,
                    case_index=case.index if case else None,
                    length=len(toks),
                    bases=bases,
                    moveset=_tightest_moveset(bases),
                )
            )
    return out
