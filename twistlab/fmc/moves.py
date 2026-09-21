"""Move sequence arithmetic: cancellation done exactly.

This is the piece that quietly decides whether an insertion finder is any
good. When an algorithm is spliced into a skeleton, moves cancel at both
boundaries, and the whole point of choosing one insertion point over another
is how much cancels. Counting it wrong ranks the candidates wrong.

The fiddly case, and the one naive implementations miss, is cancellation
*through* a commuting move. On a 3x3x3 opposite faces commute, so

    R L R'   ->   L        (two moves cancel across the L)
    F B2 F2  ->  B2 F      (F and F2 merge across the B2)

A pass that only compares adjacent tokens sees neither. Sliding a move left
past everything it commutes with, then merging, catches both. Since opposite
faces are the only commuting pairs on a 3x3x3, a lookback of two is enough to
be exhaustive rather than heuristic -- a move can be blocked by at most one
commuting face before meeting a non-commuting one.

Every function here is checked against the actual permutation in the tests:
cancellation must never change what a sequence does.
"""

from __future__ import annotations

FACES = "URFDLB"
OPPOSITE = {"U": "D", "D": "U", "R": "L", "L": "R", "F": "B", "B": "F"}


def parse(seq: str | list[str]) -> list[tuple[str, int]]:
    """'R U2 F\\'' -> [('R',1), ('U',2), ('F',3)]"""
    toks = seq.split() if isinstance(seq, str) else list(seq)
    out = []
    for t in toks:
        if not t:
            continue
        face = t[0].upper()
        if face not in FACES:
            raise ValueError(f"bad move {t!r}")
        rest = t[1:]
        if rest in ("", "1"):
            k = 1
        elif rest == "2":
            k = 2
        elif rest in ("'", "3", "1'"):
            k = 3
        elif rest == "2'":
            k = 2
        elif rest == "3'":
            k = 1
        else:
            raise ValueError(f"bad move {t!r}")
        out.append((face, k))
    return out


def to_str(moves: list[tuple[str, int]]) -> str:
    out = []
    for face, k in moves:
        k %= 4
        if k == 0:
            continue
        out.append(face + ("" if k == 1 else "2" if k == 2 else "'"))
    return " ".join(out)


def commutes(a: str, b: str) -> bool:
    return a == b or OPPOSITE[a] == b


def cancel(moves: list[tuple[str, int]] | str) -> list[tuple[str, int]]:
    """Fully cancel a move sequence, including across commuting faces."""
    if isinstance(moves, str):
        moves = parse(moves)
    out: list[tuple[str, int]] = []
    for face, k in moves:
        k %= 4
        if k == 0:
            continue
        # slide left past commuting faces looking for our own
        j = len(out) - 1
        hit = -1
        while j >= 0:
            of, _ = out[j]
            if of == face:
                hit = j
                break
            if not commutes(of, face):
                break
            j -= 1
        if hit >= 0:
            nk = (out[hit][1] + k) % 4
            if nk:
                out[hit] = (face, nk)
            else:
                del out[hit]
                # a removal can expose a new pair behind it
                out = cancel(out)
            continue
        out.append((face, k))
    return out


def length(moves: list[tuple[str, int]] | str) -> int:
    """Move count in HTM after full cancellation."""
    return len(cancel(moves))


def invert(moves: list[tuple[str, int]] | str) -> list[tuple[str, int]]:
    if isinstance(moves, str):
        moves = parse(moves)
    return [(f, (-k) % 4) for f, k in reversed(moves)]


def splice(prefix, insertion, suffix) -> list[tuple[str, int]]:
    """prefix + insertion + suffix, fully cancelled."""
    for x in (prefix, insertion, suffix):
        pass
    a = parse(prefix) if isinstance(prefix, str) else list(prefix)
    b = parse(insertion) if isinstance(insertion, str) else list(insertion)
    c = parse(suffix) if isinstance(suffix, str) else list(suffix)
    return cancel(a + b + c)


def cancellation(prefix, insertion, suffix) -> int:
    """How many moves an insertion saves relative to naive concatenation.

    This is the number the insertion finder ranks on, so it is defined
    carefully: the difference between the summed lengths of the three
    already-cancelled pieces and the length of the cancelled whole.
    """
    a = cancel(prefix)
    b = cancel(insertion)
    c = cancel(suffix)
    return len(a) + len(b) + len(c) - len(splice(a, b, c))
