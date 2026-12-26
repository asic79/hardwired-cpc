#!/usr/bin/env python3
"""The light cubes (Amiga 23106-25035) -> data/light/light.xz for tools/hwlight.py: per frame the polygons from back to front (pen, points in the
Amiga's pixels, for a shadow the polygon it lies in), the colours of the 9 pens as the recording shows them (-1: not seen) and the ball (x, y of its
middle, which of 4 sizes, -1: hidden).  Pens: 1-3 the big cube's sides by axis, 4-6 the same in shadow, 7-9 the small cube's.
The 3D is the demo's own, frame by frame from its memory (scratch: cache/ref/lat2, lcmodel.py, lcdraw.py; numpy), so this runs only beside them.
    cd cache/ref; ../an/bin/python ../../tools/amiga/light_data.py"""
import json
import lzma
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, ".")
import lcproto as P  # noqa: E402
from lfr import frame  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]; FIRST, LAST = 23106, 25035
BALL = [0xFFF, 0xFFA, 0xFD5, 0xFE8, 0xFB2, 0xC82, 0xD92, 0xFFD, 0xB72]; SIZES = [(7, 37), (9, 69), (11, 97), (13, 137)]


def polygons(i):
    """-> [(pen, points, index of the polygon a shadow lies in)], and where the ball is (nearly: the shadows' light is another one)"""
    big, small, front, _, _ = P.parts(i); light = P.Q.px(P.Q.raw(min(i + 2, len(P.M) - 1), 0x72F5E) / P.Q.K); o = []; r = lambda p: [(int(round(float(x))), int(round(float(y)))) for x, y in p]; s = [(7 + P.AX[k], r(p), -1) for k, p, _ in small]
    if not front: o += s
    for k, p, _, sh in big:
        o.append((1 + P.AX[k], r(p), -1))
        if len(sh) > 2: o.append((4 + P.AX[k], r(sh), len(o) - 1))
    return o + s if front else o, light


def main():
    out = []; wrong = 0; ref = {}; size = 0; places = []
    for f in range(FIRST, LAST + 1):
        a = frame(f)[13:269, 20:340]; o, light = polygons(f - 23054); im = Image.new("L", (320, 256)); d = ImageDraw.Draw(im)
        for c, p, _ in o: d.polygon(p, fill=c)
        m = np.array(im); ball = np.isin(a, BALL); col = [-1] * 9; g = np.zeros_like(a)
        for c in range(1, 10):
            q = a[(m == c) & ~ball]
            if len(q) >= 12: v, n = np.unique(q, return_counts=True); col[c - 1] = int(v[n.argmax()]); g[m == c] = col[c - 1]
        wrong += int(((g != a) & ~ball).sum()); x, y, on = *light, -1
        if ball.any():
            ys, xs = np.nonzero(ball); n = int(ball.sum()); w, h = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1); k = next((k for k, (e, _) in enumerate(SIZES) if e == w == h), None)
            if k is not None: ref[f - FIRST] = (xs.min() + w // 2 - x, ys.min() + h // 2 - y); size = k; on = k if 2 * n >= SIZES[k][1] else -1
            else: on = size if xs.min() == 0 or 2 * n >= SIZES[size][1] else -1
        out.append([o, col, on]); places.append((x, y))
    at = sorted(ref); e = np.abs(np.array([ref[k] for k in at])); fix = [np.interp(range(len(out)), at, [ref[k][j] for k in at]) for j in (0, 1)]
    for k, (o, xy) in enumerate(zip(out, places)): o[2] = [int(round(float(xy[j] + fix[j][k]))) for j in (0, 1)] + [o[2]]
    print(f"  {len(out)} frames, {wrong / len(out):.0f} pixels a frame unlike the recording; the ball's place by the 3D: off by {e.mean(0).round(2)}, most {e.max(0).round(1)}")
    z = lzma.compress(json.dumps(dict(first=FIRST, frames=out), separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME); (ROOT / "data/light").mkdir(exist_ok=True); (ROOT / "data/light/light.xz").write_bytes(z); print(f"  data/light/light.xz: {len(z)} bytes")


if __name__ == "__main__":
    main()
