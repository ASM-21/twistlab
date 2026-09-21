"""NxNxN cube, derived from 3D geometry (no hand-typed cycles).

Coordinate frame: +x = right, +y = up, +z = towards the viewer (front).

Facelet indexing is the usual one: faces in the order U, R, F, D, L, B, each
stored row-major, N*N facelets per face.  Row 0 / col 0 conventions:

  U: row 0 = back row,  col 0 = left
  D: row 0 = front row, col 0 = left
  F/R/B/L: row 0 = top row, col 0 = the leftmost column as seen looking
  directly at that face from outside.

Sticker positions use integer coordinates: cell centres along an axis take
values ``2*i - (N-1)``, and a face plane sits at ``+/- N``.  This keeps all
arithmetic exact.

Move names
----------
``R``            outer layer
``Rw`` / ``3Rw`` layers 1..2 / 1..3 from that face
``2R`` / ``3R``  that single inner layer only (SiGN style)
``M E S``        middle slice, odd cubes only (M follows L, E follows D, S follows F)
``x y z``        whole-cube rotations
Suffixes ``'`` and ``2`` work on all of them.
"""

from __future__ import annotations

from .puzzle import PermutationPuzzle, Sticker, Vec, build_move, dot, pkey, rotation

FACES = ["U", "R", "F", "D", "L", "B"]
NORMALS: dict[str, Vec] = {
    "U": (0.0, 1.0, 0.0),
    "R": (1.0, 0.0, 0.0),
    "F": (0.0, 0.0, 1.0),
    "D": (0.0, -1.0, 0.0),
    "L": (-1.0, 0.0, 0.0),
    "B": (0.0, 0.0, -1.0),
}


def _sticker_pos(face: str, r: int, c: int, n: int) -> Vec:
    a = 2 * c - (n - 1)  # "col" coordinate
    b = 2 * r - (n - 1)  # "row" coordinate
    N = float(n)
    if face == "U":
        return (float(a), N, float(b))
    if face == "D":
        return (float(a), -N, float(-b))
    if face == "F":
        return (float(a), float(-b), N)
    if face == "B":
        return (float(-a), float(-b), -N)
    if face == "R":
        return (N, float(-b), float(-a))
    if face == "L":
        return (-N, float(-b), float(a))
    raise ValueError(face)


def build_cube(n: int) -> PermutationPuzzle:
    if n < 2:
        raise ValueError("n must be >= 2")

    stickers: list[Sticker] = []
    for fi, f in enumerate(FACES):
        for r in range(n):
            for c in range(n):
                pos = _sticker_pos(f, r, c, n)
                nrm = NORMALS[f]
                cubie = tuple(pos[i] - nrm[i] for i in range(3))
                stickers.append(Sticker(fi, pos, (f, r, c), pkey(cubie)))

    moves: dict[str, object] = {}

    def layer_move(face: str, lo: int, hi: int):
        """Layers lo..hi (1-indexed from ``face``), clockwise from outside."""
        nrm = NORMALS[face]
        rot = rotation(nrm, -90.0)
        hi_cut = n - 2 * (lo - 1)  # inclusive upper bound on dot
        lo_cut = n - 2 * hi  # inclusive lower bound on dot

        def moved(s: Sticker) -> bool:
            d = dot(s.pos, nrm)
            return lo_cut - 0.5 <= d <= hi_cut + 0.5

        return build_move(stickers, moved, rot)

    for face in FACES:
        moves[face] = layer_move(face, 1, 1)
        for d in range(2, n // 2 + 1):
            moves[f"{d}{face}"] = layer_move(face, d, d)
            moves[f"{d}{face}w"] = layer_move(face, 1, d)
        if n >= 3:
            moves[f"{face}w"] = layer_move(face, 1, 2)

    # whole-cube rotations
    for name, face in (("x", "R"), ("y", "U"), ("z", "F")):
        moves[name] = layer_move(face, 1, n)

    # slices (odd cubes only, where a true middle layer exists)
    if n % 2 == 1 and n >= 3:
        mid = (n + 1) // 2
        moves["M"] = layer_move("L", mid, mid)
        moves["E"] = layer_move("D", mid, mid)
        moves["S"] = layer_move("F", mid, mid)

    puz = PermutationPuzzle(
        f"{n}x{n}x{n}", stickers, moves, FACES  # type: ignore[arg-type]
    )
    puz.n = n
    puz.check_moves()
    return puz


def facelet_index(face: str, r: int, c: int, n: int) -> int:
    return FACES.index(face) * n * n + r * n + c


def pretty(puz: PermutationPuzzle, state) -> str:
    """Unfolded net, for eyeballing."""
    n = puz.n
    letters = [f[0] for f in FACES]

    def row(face: str, r: int) -> str:
        base = facelet_index(face, r, 0, n)
        return " ".join(letters[state[base + c]] for c in range(n))

    pad = "  " * n
    out = [pad + " " + row("U", r) for r in range(n)]
    for r in range(n):
        out.append(" ".join(row(f, r) for f in ("L", "F", "R", "B")))
    out += [pad + " " + row("D", r) for r in range(n)]
    return "\n".join(out)
