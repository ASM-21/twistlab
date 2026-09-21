# core

Every puzzle in this repo is derived from 3D geometry. Nothing here is a
hand-typed permutation table.

```python
from core import get_puzzle, puzzle_order

p = get_puzzle("megaminx")
puzzle_order(p, p.face_names)     # 1.007e68, matching the published count
p.do("R U R' U'")                 # apply a sequence
```

## How a puzzle gets built

A puzzle is defined by its solid and its cutting planes, not by its cycles.
Stickers are placed on the solid's faces; a move is a rigid rotation applied to
the stickers a half-space predicate selects; the resulting sticker permutation
falls out of matching rotated positions back to original ones. That means
adding a puzzle is describing a shape, and it means the permutations cannot
disagree with the geometry, because they are computed from it.

Covers 2x2 through 7x7, Skewb, Pyraminx and Megaminx through `get_puzzle`.

## Why that choice earns its keep

The generated groups were checked against published state counts using
Schreier-Sims (via sympy):

| puzzle | order | published |
|---|---|---|
| 2x2x2 | 3,674,160 | matches |
| 3x3x3 | 4.3252e19 | matches |
| Skewb | 3,149,280 | matches |
| Pyraminx | 933,120 (75,582,720 with tips) | matches |
| Megaminx | 1.00670e68 | matches |

Two bugs surfaced this way, and neither would have been visible by inspection:
the dodecahedron face normals were being dualized wrongly, and corner sticker
chirality was reversed by sorting face indices. Both produced puzzles that
looked plausible and turned correctly, and both showed up immediately as a
wrong group order.

## Pieces

`pieces.py` recovers cubies from stickers using *anchors* recorded at build
time rather than by clustering stickers by distance. Distance clustering is the
obvious approach and it fails on the Megaminx and Pyraminx, where sticker
spacing does not separate pieces cleanly. Anchors are exact.

`decompose(puzzle)` gives slots, per-slot sticker indices, and piece-level move
tables in the form `moves[face][src] = (dst, shift)`, which is what the block
coordinate in `twistlab/fmc/blocks.py` and the samplers in `twistlab/solvers/diameter/` are built
on.

## Performance

`compile_perm()` turns a permutation into an `itemgetter`, giving roughly 1.7M
state applications per second in pure Python. That number is what makes the
complete BFS runs in `twistlab/solvers/diameter/` practical.

## Conventions

- A permutation `p` maps point `i` to `p[i]`.
- `compose(p, q)` means do `p`, then `q`.
- `apply(state, perm)` applies a permutation to a sticker state, and
  `do(sequence)` parses and applies a move string. They agree:
  `apply(apply(solved, R), U) == do("R U")`.

Getting these backwards is the single easiest way to produce code that runs,
returns plausible output, and is wrong. Tests pin all three.
