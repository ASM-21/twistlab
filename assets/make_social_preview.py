"""Regenerate the GitHub social preview card, 1280x640.

    python assets/make_social_preview.py

The graphic is not decoration: it is the actual BFS depth distribution of five
puzzle groups, taken from twistlab/solvers/diameter/_bfs_cache.json. The way
each ridge crowds against its own right edge IS finding #1 -- the distance
distribution concentrates near the diameter, which is why D/mu falls toward 1
and the demigod bound approaches its worst case on large puzzles.

Anyone who knows the domain reads that instantly. Everyone else sees five
clean curves.

Constraint that overrides everything aesthetic: this renders at ~600px wide in
a Reddit or Discord card, so the wordmark has to survive being halved.
"""

import json
import os
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
# Fonts are not vendored (they carry their own OFL licences). Drop the four
# files below into assets/fonts/, or point FONT_DIR at any directory holding
# them. All are free from Google Fonts:
#     BigShoulders-Bold, InstrumentSans-Regular, InstrumentSans-Italic,
#     GeistMono-Regular, GeistMono-Bold
FONT_DIR = pathlib.Path(
    os.environ.get("FONT_DIR", pathlib.Path(__file__).parent / "fonts"))
CACHE = (pathlib.Path(__file__).resolve().parents[1]
         / "twistlab" / "solvers" / "diameter" / "_bfs_cache.json")
OUT = pathlib.Path(__file__).parent / "social-preview.png"

BG = (11, 13, 17)
INK = (233, 238, 244)
DIM = (108, 122, 137)
FAINT = (34, 40, 48)
ACCENT = (255, 141, 74)

# name, cache key, true diameter
ROWS = [
    ("PYRAMINX", "Pyraminx|U,L,R,B|half", 11),
    ("SKEWB", "Skewb|U,R,L,B|half", 11),
    ("2x2x2 HTM", "2x2x2|U,R,F|half", 11),
    ("2x2x2 QTM", "2x2x2|U,R,F|quarter", 14),
    ("3x3x3 SQ", "3x3 square|U2,R2,F2,D2,L2,B2|half", 15),
]


def font(name, size):
    path = FONT_DIR / name
    if not path.exists():
        raise SystemExit(
            f"missing font {name}. See the note at the top of this file; "
            f"put the .ttf files in {FONT_DIR} or set FONT_DIR.")
    return ImageFont.truetype(str(path), size)


def smooth(counts, n=520):
    """Monotone-ish resample of the depth histogram for a continuous ridge."""
    y = np.asarray(counts, dtype=float)
    y = y / y.max()
    x = np.arange(len(y))
    xs = np.linspace(0, len(y) - 1, n)
    # cosine interpolation: keeps the peak honest, avoids spline overshoot
    idx = np.clip(np.searchsorted(x, xs) - 1, 0, len(y) - 2)
    t = xs - idx
    t2 = (1 - np.cos(t * np.pi)) / 2
    return xs, y[idx] * (1 - t2) + y[idx + 1] * t2


def main():
    data = json.loads(CACHE.read_text())
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img, "RGBA")

    # ---------------------------------------------------------- left column
    M = 76
    d.text((M, 96), "twistlab", font=font("BigShoulders-Bold.ttf", 132),
           fill=INK)

    # accent rule under the wordmark
    d.rectangle([M, 246, M + 92, 249], fill=ACCENT)

    tag = ["Measuring things about", "twisty puzzles that were",
           "previously assumed."]
    f_tag = font("InstrumentSans-Regular.ttf", 27)
    for i, line in enumerate(tag):
        d.text((M, 288 + i * 37), line, font=f_tag, fill=(198, 208, 218))

    f_small = font("GeistMono-Regular.ttf", 15)
    d.text((M, 432), "DIAMETER BOUNDS   ALGORITHM OPTIMALITY",
           font=f_small, fill=DIM)
    d.text((M, 456), "EXECUTION TIME    FEWEST MOVES",
           font=f_small, fill=DIM)

    d.rectangle([M, 508, M + 36, 509], fill=FAINT)
    d.text((M, 530), "EXACT BFS  ·  5 PUZZLE GROUPS  ·  111 TESTS",
           font=font("GeistMono-Bold.ttf", 14), fill=(92, 104, 118))

    # vertical hairline separating the two halves
    d.rectangle([560, 76, 561, H - 76], fill=FAINT)

    # --------------------------------------------------------- ridge plot
    x0, x1 = 636, W - 76
    top, bot = 118, 542
    band = (bot - top) / len(ROWS)
    # 0.92 not 1.30: at 1.30 each ridge climbed into the row above and
    # collided with its label, so you could not tell which curve was which.
    amp = band * 0.92

    f_lab = font("GeistMono-Bold.ttf", 15)
    f_num = font("GeistMono-Regular.ttf", 14)

    for i, (label, key, diam) in enumerate(ROWS):
        counts = data[key]["counts"]
        xs, ys = smooth(counts)
        base = top + band * (i + 1) - 12
        px = x0 + xs / xs.max() * (x1 - x0)
        py = base - ys * amp

        # baseline
        d.rectangle([x0, base, x1, base + 1], fill=FAINT)

        # filled area, brightening down the stack so it reads as a series
        k = i / (len(ROWS) - 1)
        fill = (int(30 + 26 * k), int(48 + 60 * k), int(62 + 78 * k), 205)
        d.polygon([(x0, base)] + list(zip(px, py)) + [(x1, base)], fill=fill)

        # bright stroke on top of the curve
        stroke = (int(96 + 84 * k), int(150 + 74 * k), int(178 + 62 * k))
        d.line(list(zip(px, py)), fill=stroke, width=2, joint="curve")

        # the diameter tick: where the distribution runs out
        d.line([(px[-1], base + 4), (px[-1], base - 13)], fill=ACCENT, width=2)

        # Labels sit on the baseline at the left, where every distribution is
        # still flat -- the classic joyplot position. Above the peak they
        # collided with the neighbouring ridge.
        # Both labels go LEFT. Right-aligning the diameter put it directly
        # under the tallest part of every curve -- these distributions crowd
        # their right edge, which is the whole point of the graphic.
        d.text((x0 + 2, base - 24), label, font=f_lab, fill=(186, 198, 210))
        off = x0 + 2 + d.textlength(label, font=f_lab) + 18
        d.text((off, base - 23), f"D = {diam}", font=f_num, fill=(120, 134, 150))

    cap = "DISTANCE FROM SOLVED  →"
    d.text((x0 + 2, bot + 34), cap,
           font=font("GeistMono-Regular.ttf", 13), fill=(84, 96, 110))
    note = "each ridge crowds its own right edge: that is the finding"
    f_n = font("InstrumentSans-Italic.ttf", 14)
    d.text((x1 - d.textlength(note, font=f_n), bot + 33), note,
           font=f_n, fill=(96, 108, 122))

    img.save(OUT)
    print(f"wrote {OUT} (1280x640)")


if __name__ == "__main__":
    main()
