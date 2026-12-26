#!/usr/bin/env python3
"""The still pictures of the ship's scenes, the title before them, the man in the hangar and the small ship before the planet (Amiga 25050-28500)
-> data/ship/pics.xz for tools/hwship.py.  A picture: 160 x 256 pens (two of the Amiga's pixels: their mean) and its palettes: pen 0 black, 1-7 the ship's where it
flies; two palettes: from line "split" on the second, and the SWAP lines from there on use only pens that are the same in both.
Out of the recording (scratch: cache/ref/lfr.py; numpy), so this runs only beside it.
    cd cache/ref; ../an/bin/python ../../tools/amiga/ship_pics.py"""
import json
import lzma
import pathlib
import sys

import numpy as np

sys.path.insert(0, ".")
from lfr import frame, rgb  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]; SWAP = 4
SHIP = [0xDDF, 0xBBD, 0x99B, 0x779, 0x668, 0x59B, 0x368]
PICS = [("hangar", 26717, True, 183), ("planet", 27020, False, 0), ("castle", 27180, True, 165), ("machine", 28240, True, 0), ("doors", 28256, False, 0)]
W = np.array([.55, .9, .45]); RGB = lambda c: np.array([(c >> 8) * 17, (c >> 4 & 15) * 17, (c & 15) * 17], float)
cut = lambda f: frame(f)[18:274, 20:340]


def palette(p, fixed, n):
    """the fixed colours and n more for the pixels p"""
    q = p.reshape(-1, 3) * W; u, c = np.unique(np.round(q / 2) * 2, axis=0, return_counts=True); cen = [RGB(v) * W for v in fixed]; d = np.min([((u - v) ** 2).sum(1) for v in cen], 0); k0 = len(cen)
    for _ in range(n): k = np.argmax(d * c ** .7); cen.append(u[k]); d = np.minimum(d, ((u - u[k]) ** 2).sum(1))
    cen = np.array(cen)
    for _ in range(25):
        w = ((u[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for k in range(k0, len(cen)):
            m = w == k
            if m.any(): cen[k] = (u[m] * c[m, None]).sum(0) / c[m].sum()
    o = np.round(cen / W / 17).clip(0, 15).astype(int); return [int(r << 8 | g << 4 | b) for r, g, b in o]


def pens(p, pal, use=range(16)):
    use = list(use); c = np.array([RGB(pal[k]) for k in use]); return np.array(use)[(((p[:, :, None] - c[None, None]) * W) ** 2).sum(3).argmin(2)]


def picture(f, ship, split):
    a = rgb(cut(f)).astype(float); p = (a[:, 0::2] + a[:, 1::2]) / 2; fix = [0] + (SHIP if ship else [])
    if not split: pal = palette(p, fix, 16 - len(fix)); return pens(p, pal), [pal], p
    A = palette(p[:split], fix, 16 - len(fix)); low = palette(p[split:], [0], 15); lo = [0] + [None] * 15; rest = low[1:]
    for d, k, v in sorted((float(((RGB(A[k]) - RGB(v)) * W @ ((RGB(A[k]) - RGB(v)) * W))), k, v) for k in range(1, 16) for v in rest):    # a pen near one of the first palette's becomes that one
        if d < 150 and lo[k] is None and v in rest: lo[k] = A[k]; rest.remove(v)
    for k in range(16):
        if lo[k] is None: lo[k] = rest.pop()
    same = [k for k in range(16) if lo[k] == A[k]]; o = np.vstack([pens(p[:split], A), pens(p[split:split + SWAP], A, same), pens(p[split + SWAP:], lo)]); print("    pens in both:", len(same)); return o, [A, lo], p


def man():
    """[(frame, x, y, rows of 12-bit colours, -1: nothing)]: what differs from the picture without him; and nothing from the last frame on"""
    bg = frame(26230); o = []; last = None
    for f in range(25955, 26196):
        a = frame(f).astype(int); d = a != bg; d[:140] = False; d[238:] = False
        if not d.any(): o.append([f, 0, 0, []]); return o
        ys, xs = np.nonzero(d); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); r = np.where(d, a, -1)[y0:y1 + 1, x0:x1 + 1].tolist()
        if r != last: o.append([f, int(x0) - 20, int(y0) - 18, r]); last = r


def main():
    out = dict(pics={}); show = []
    for n, f, ship, split in PICS:
        o, pals, p = picture(f, ship, split); c = np.zeros_like(p)
        for y in range(256): c[y] = np.array([RGB(v) for v in pals[1 if split and y >= split + SWAP else 0]])[o[y]]
        print(f"  {n}: off by {np.sqrt(((c - p) ** 2).mean()):.1f}"); out["pics"][n] = dict(split=split, pals=pals, pens=["".join("%x" % v for v in r) for r in o]); show.append(np.hstack([np.repeat(p, 2, 1), np.repeat(c, 2, 1)]).astype(np.uint8))
    t = cut(25400); ys, xs = np.nonzero(t); x0, x1, y0, y1 = xs.min() // 8 * 8, xs.max() // 8 * 8 + 8, ys.min(), ys.max() + 1; g = (t[y0:y1, x0:x1] >> 4 & 15).astype(int)
    out["title"] = dict(x=int(x0), y=int(y0), pens=["".join(str(int(v)) for v in np.digitize(r, [2, 7, 13])) for r in g], pal=[0, 0x444, 0x999, 0xFFF]); print("  title", x0, y0, g.shape)
    out["man"] = man(); cols = sorted({v for m in out["man"] for r in m[3] for v in r if v >= 0}); print(f"  the man: {len(out['man'])} pictures, {len(cols)} colours")
    z = lzma.compress(json.dumps(out, separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME); (ROOT / "data/ship/pics.xz").write_bytes(z); print(f"  data/ship/pics.xz: {len(z)} bytes")
    from PIL import Image
    Image.fromarray(np.vstack([show[0], show[2]]).repeat(2, 0).repeat(2, 1)).save("pics.png")


if __name__ == "__main__":
    main()
