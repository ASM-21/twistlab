"""Skewb, Pyraminx and Megaminx, all derived from geometry.

Same trick as the NxN cube: place every sticker at a 3D point, define each
move as (half-space predicate) + (rigid rotation), and read off the induced
sticker permutation.
"""

from __future__ import annotations

import math

from .puzzle import (
    PermutationPuzzle,
    Sticker,
    Vec,
    add,
    build_move,
    cross,
    dot,
    pkey,
    rotation,
    scale,
    unit,
)

# ==========================================================================
# Skewb
# ==========================================================================
#
# Cube of half-edge 3.  Each face carries 5 stickers: one rotated-square
# centre plus 4 corner triangles.  A Skewb turn rotates everything strictly
# on one side of a plane perpendicular to a body diagonal through the centre,
# i.e. 4 corners + 3 centres.
#
# Notation: the four axes are named by the corner they pass through:
# U = UFR, R = DFR, L = DFL, B = DBR.  These are exactly the four axes whose
# turning half never contains the UBL corner, so UBL stays put -- the usual
# fixed-corner convention, under which the state count is 3,149,280.

SKEWB_FACES = ["U", "R", "F", "D", "L", "B"]
_SKEWB_NORMALS: dict[str, Vec] = {
    "U": (0.0, 1.0, 0.0),
    "R": (1.0, 0.0, 0.0),
    "F": (0.0, 0.0, 1.0),
    "D": (0.0, -1.0, 0.0),
    "L": (-1.0, 0.0, 0.0),
    "B": (0.0, 0.0, -1.0),
}
SKEWB_AXES: dict[str, Vec] = {
    "U": (1.0, 1.0, 1.0),    # UFR
    "R": (1.0, -1.0, 1.0),   # DFR
    "L": (-1.0, -1.0, 1.0),  # DFL
    "B": (1.0, -1.0, -1.0),  # DBR
}


def build_skewb() -> PermutationPuzzle:
    stickers: list[Sticker] = []
    for fi, f in enumerate(SKEWB_FACES):
        n = _SKEWB_NORMALS[f]
        # in-plane basis
        u = (n[1], n[2], n[0])
        u = unit(tuple(u[i] - dot(u, n) * n[i] for i in range(3)))  # type: ignore
        v = cross(n, u)
        centre = scale(n, 3.0)
        inward = lambda q: pkey(tuple(q[i] - n[i] for i in range(3)))
        stickers.append(Sticker(fi, centre, (f, "c"), inward(centre)))
        for su in (-1, 1):
            for sv in (-1, 1):
                p = add(centre, add(scale(u, 2.0 * su), scale(v, 2.0 * sv)))
                stickers.append(Sticker(fi, p, (f, su, sv), inward(p)))

    moves = {}
    for name, axis in SKEWB_AXES.items():
        rot = rotation(axis, -120.0)
        moves[name] = build_move(stickers, lambda s, a=axis: dot(s.pos, a) > 1e-9, rot)

    puz = PermutationPuzzle("Skewb", stickers, moves, SKEWB_FACES)
    puz.check_moves()
    return puz


# ==========================================================================
# Pyraminx
# ==========================================================================
#
# Regular tetrahedron, vertices at (1,1,1), (1,-1,-1), (-1,1,-1), (-1,-1,1).
# Each face is split into 9 small triangles.  Along a vertex axis the solid
# spans dot in [-1, 3]; the two cuts sit at 5/3 (tip) and 1/3 (vertex layer).
#
# Notation: U L R B turn the vertex layer (tip + 3 pieces); u l r b turn the
# tip only.  Faces are named by the vertex they are *opposite* to.

PYRA_VERTS: dict[str, Vec] = {
    "U": (1.0, 1.0, 1.0),
    "L": (-1.0, -1.0, 1.0),
    "R": (1.0, -1.0, -1.0),
    "B": (-1.0, 1.0, -1.0),
}
PYRA_FACES = ["U", "L", "R", "B"]  # face i is opposite vertex i


def build_pyraminx() -> PermutationPuzzle:
    names = PYRA_FACES
    stickers: list[Sticker] = []
    for fi, f in enumerate(names):
        tri = [PYRA_VERTS[k] for k in names if k != f]
        A, B, C = tri
        # upward sub-triangles: a+b+c = 2.  A weight of 2 means the little
        # triangle sits in a corner of the face (a tip sticker); weights
        # (1,1,0) mean it straddles an edge midpoint (an edge sticker).
        for a in range(3):
            for b in range(3 - a):
                c = 2 - a - b
                w = ((a + 1 / 3), (b + 1 / 3), (c + 1 / 3))
                p = tuple(
                    (w[0] * A[i] + w[1] * B[i] + w[2] * C[i]) / 3.0 for i in range(3)
                )
                idx = (a, b, c)
                if 2 in idx:
                    anchor = ("tip", pkey(tri[idx.index(2)]))
                else:
                    ends = [tri[k] for k in range(3) if idx[k] == 1]
                    anchor = ("edge", pkey(scale(add(ends[0], ends[1]), 0.5)))
                stickers.append(Sticker(fi, p, (f, "up", a, b, c), anchor))  # type: ignore
        # downward sub-triangles: a+b+c = 1
        for a in range(2):
            for b in range(2 - a):
                c = 1 - a - b
                w = ((a + 2 / 3), (b + 2 / 3), (c + 2 / 3))
                p = tuple(
                    (w[0] * A[i] + w[1] * B[i] + w[2] * C[i]) / 3.0 for i in range(3)
                )
                anchor = ("axial", pkey(tri[(a, b, c).index(1)]))
                stickers.append(Sticker(fi, p, (f, "dn", a, b, c), anchor))  # type: ignore

    moves = {}
    for name, v in PYRA_VERTS.items():
        rot = rotation(v, -120.0)
        moves[name] = build_move(
            stickers, lambda s, v=v: dot(s.pos, v) > 1 / 3 + 1e-9, rot
        )
        moves[name.lower()] = build_move(
            stickers, lambda s, v=v: dot(s.pos, v) > 5 / 3 + 1e-9, rot
        )

    puz = PermutationPuzzle("Pyraminx", stickers, moves, PYRA_FACES)
    puz.check_moves()
    return puz


# ==========================================================================
# Megaminx
# ==========================================================================
#
# Regular dodecahedron.  12 faces x 11 stickers (1 centre, 5 edges, 5
# corners) = 132.  A face turn is 72 degrees and moves the face itself plus
# the adjacent ring: 11 + 5*3 = 26 stickers.
#
# Faces are named U, F, R, BR, BL, L (upper ring), then DR, DBR, DB, DBL, DL
# (lower ring), then D.

PHI = (1 + math.sqrt(5)) / 2


def _dodeca_normals() -> list[Vec]:
    out = []
    for s1 in (1, -1):
        for s2 in (1, -1):
            out.append((0.0, s1 * PHI, s2 * 1.0))
            out.append((s1 * PHI, s2 * 1.0, 0.0))
            out.append((s2 * 1.0, 0.0, s1 * PHI))
    return [unit(v) for v in out]


def _name_faces(normals: list[Vec]) -> list[str]:
    """Assign conventional-ish names by height then azimuth."""
    idx = sorted(range(12), key=lambda i: -normals[i][1])
    top, upper, lower, bottom = idx[0], idx[1:6], idx[6:11], idx[11]

    def azim(i: int) -> float:
        n = normals[i]
        return math.atan2(n[0], n[2])  # 0 = +z (front)

    upper = sorted(upper, key=azim)
    lower = sorted(lower, key=azim)
    # rotate so that the ring starts at the face closest to +z
    upper = sorted(upper, key=lambda i: (azim(i) % (2 * math.pi)))
    lower = sorted(lower, key=lambda i: (azim(i) % (2 * math.pi)))
    names = [""] * 12
    names[top] = "U"
    for nm, i in zip(["F", "R", "BR", "BL", "L"], upper):
        names[i] = nm
    for nm, i in zip(["DF", "DR", "DBR", "DBL", "DL"], lower):
        names[i] = nm
    names[bottom] = "D"
    return names


def build_megaminx() -> PermutationPuzzle:
    normals = _dodeca_normals()
    names = _name_faces(normals)

    # dodecahedron vertices: the 20 points where three faces meet
    verts: list[Vec] = []
    for s1 in (1, -1):
        for s2 in (1, -1):
            for s3 in (1, -1):
                verts.append((float(s1), float(s2), float(s3)))
    for s1 in (1, -1):
        for s2 in (1, -1):
            verts.append((0.0, s1 / PHI, s2 * PHI))
            verts.append((s1 / PHI, s2 * PHI, 0.0))
            verts.append((s2 * PHI, 0.0, s1 / PHI))
    verts = [unit(v) for v in verts]

    stickers: list[Sticker] = []
    for fi, n in enumerate(normals):
        # the 5 vertices of this face are the closest 5 to the normal
        vs = sorted(verts, key=lambda v, n=n: -dot(v, n))[:5]
        centre = scale(n, dot(vs[0], n))  # face plane
        # order them around the face
        u = unit(tuple(vs[0][i] - centre[i] for i in range(3)))  # type: ignore
        w = cross(n, u)
        vs = sorted(
            vs,
            key=lambda v, c=centre, u=u, w=w: math.atan2(
                dot(tuple(v[i] - c[i] for i in range(3)), w),  # type: ignore
                dot(tuple(v[i] - c[i] for i in range(3)), u),  # type: ignore
            ),
        )
        stickers.append(Sticker(fi, centre, (names[fi], "c"), ("c", fi)))
        for k in range(5):
            a, b = vs[k], vs[(k + 1) % 5]
            corner = add(centre, scale(tuple(a[i] - centre[i] for i in range(3)), 0.62))  # type: ignore
            mid = scale(add(a, b), 0.5)
            edge = add(centre, scale(tuple(mid[i] - centre[i] for i in range(3)), 0.80))  # type: ignore
            stickers.append(
                Sticker(fi, corner, (names[fi], "corner", k), ("v", pkey(a)))
            )
            stickers.append(
                Sticker(fi, edge, (names[fi], "edge", k), ("e", pkey(mid)))
            )

    moves = {}
    for fi, n in enumerate(normals):
        # top layer = own face (11) + adjacent ring (5 faces x 3) = 26 stickers
        ds = sorted((dot(s.pos, n) for s in stickers), reverse=True)
        if ds[25] - ds[26] < 1e-6:
            raise RuntimeError("megaminx cut plane is ambiguous")
        cut = (ds[25] + ds[26]) / 2
        rot = rotation(n, -72.0)
        moves[names[fi]] = build_move(
            stickers, lambda s, n=n, cut=cut: dot(s.pos, n) > cut, rot
        )

    puz = PermutationPuzzle("Megaminx", stickers, moves, names)
    puz.check_moves()
    return puz
