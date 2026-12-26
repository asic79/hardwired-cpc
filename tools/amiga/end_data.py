#!/usr/bin/env python3
"""The end credits (Amiga 30951-33936) -> data/end/end.xz for tools/hwend.py, out of the recording (scratch: cache/ref: endl.py; numpy, PIL), so this runs only beside it.
Text: cells of 16 x 13 (16 a row, 6 rows, from 32, 149 on; a row every 16 lines).  Every letter's pixels are cut out of ONE pattern that stands still behind the page
(checked here: no pixel of 12,362 differs), so: which cells, 1-bit letters, the pattern in 3 inks.  Pictures: 160 or fewer pixels wide in the original, two to one, 16 colours.
    cd cache/ref; ../an/bin/python ../../tools/amiga/end_data.py"""
import collections
import json
import lzma
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "."); ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGES = [("additional", 30951, 31060), ("start", 31116, 31250), ("zoom", 31282, 31400), ("bobs", 31424, 31540), ("spline", 31566, 31680), ("glenz", 31708, 31820), ("filled", 31850, 31960), ("toilet", 31992, 32110), ("twist", 32134, 32250),
         ("dots", 32276, 32390), ("box", 32418, 32530), ("vector", 32560, 32690), ("balls", 32711, 32840), ("ice", 32864, 32990), ("gele", 33007, 33130), ("shadow", 33149, 33270), ("space", 33291, 33410)]
split = lambda a: np.stack([a >> 8, a >> 4 & 15, a & 15], -1)
join = lambda c: [int(r) << 8 | int(g) << 4 | int(b) for r, g, b in c]


def pens(a, n=16):
    """a: rows of 12-bit colours, an even width -> pens (pen 0: black), palette"""
    c = split(a).astype(float); m = np.round((c[:, 0::2] + c[:, 1::2]) / 2).astype(int); flat = m.reshape(-1, 3); u, k = np.unique(flat, axis=0, return_counts=True); dark = ~u.any(1); v, w = u[~dark], k[~dark]
    if len(v) > n - 1:
        im = Image.fromarray((np.repeat(v, np.minimum(w, 400), 0)[None] * 17).astype(np.uint8)); q = im.quantize(n - 1, method=Image.Quantize.MEDIANCUT, kmeans=5, dither=0); p = np.array(q.getpalette()[:3 * (n - 1)]).reshape(-1, 3) / 17
        for _ in range(12):
            d = ((v[:, None] - p[None]) ** 2).sum(-1).argmin(1); p = np.array([np.average(v[d == i], axis=0, weights=w[d == i]) if (d == i).any() else p[i] for i in range(n - 1)])
        v = np.unique(np.round(p).astype(int), axis=0)
    v = np.array(sorted(v.tolist(), key=sum)); p = np.concatenate([np.zeros((1, 3), int), v]); d = ((m[:, :, None] - p[None, None]) ** 2).sum(-1).argmin(-1); return ["".join("%x" % x for x in l) for l in d], join(p)


def picture(a, name):
    r, c = np.where(a.any(1))[0], np.where(a.any(0))[0]; y0, y1, x0, x1 = int(r[0]), int(r[-1]) + 1, int(c[0]) & ~3, int(c[-1]) + 4 & ~3; q, p = pens(a[y0:y1, x0:x1]); print(f"  {name}: {x1 - x0} x {y1 - y0} at {x0}, {y0}; {len(p)} colours"); return dict(name=name, x=x0, y=y0, pens=q, pal=p)


def main():
    from endl import load
    fr = load(30950)[1]; still = lambda n: fr(n).astype(int); full = {}; glyph = {}; out = dict(pages=[], pics=[])
    for name, start, at in PAGES:
        a = still(at); cells = []
        for r in range(6):
            for c in range(16):
                b = a[149 + 16 * r:162 + 16 * r, 32 + 16 * c:48 + 16 * c]; k = tuple(int("".join("1" if v else "0" for v in l), 2) for l in b); cells.append(glyph.setdefault(k, len(glyph)) if any(k) else -1)
                for y, x in zip(*np.nonzero(b)): k = 149 + 16 * r + int(y), 32 + 16 * c + int(x); v = int(b[y, x]); assert full.setdefault(k, v) == v, k
        used = np.zeros_like(a, bool)
        for r in range(6): used[149 + 16 * r:162 + 16 * r, 32:288] = True
        assert not a[130:][~used[130:]].any(), name; out["pages"].append(dict(name=name, start=start, cells=cells))
        if a[:130].any(): out["pics"].append(picture(a[:130], name))
    n = collections.Counter(full.values()); cs = split(np.array(sorted(n))); w = np.array([n[k] for k in sorted(n)]); best = None
    for i in range(len(cs)):                                 # 3 inks, the best groups of the pattern's colours by brightness
        for j in range(i + 1, len(cs)):
            o = np.argsort(cs.sum(1)); g = [o[:i + 1], o[i + 1:j + 1], o[j + 1:]]
            if not all(map(len, g)): continue
            m = [np.average(cs[q], axis=0, weights=w[q]) for q in g]; e = sum((w[q][:, None] * (cs[q] - v) ** 2).sum() for q, v in zip(g, m))
            if best is None or e < best[0]: best = e, g, m
    _, g, m = best; ink = {int(sorted(n)[k]): i + 1 for i, q in enumerate(g) for k in q}; out["inks"] = join(np.round(m).astype(int)); print("  the pattern:", {"%03x" % k: (v, ink[k]) for k, v in sorted(n.items())}, ["%03x" % c for c in out["inks"]])
    out["pattern"] = ["".join(str(ink[full[149 + 16 * r + y, x]]) if (149 + 16 * r + y, x) in full else "." for x in range(32, 288)) for r in range(6) for y in range(13)]
    out["glyphs"] = [list(k) for k in glyph]; e = still(33600); out["pics"].append(picture(np.where(np.arange(256)[:, None] < 45, 0, np.where(np.arange(256)[:, None] < 211, e, 0)), "theend"))
    h = still(33850); r = np.where(h.any(1))[0]; print("  hardwired: lines", r[0], r[-1]); out["hardwired"] = dict(y=int(r[0]), colours=[int(v) for v in np.unique(h)], sample=h[int(r[0]):int(r[-1]) + 1:16, ::2].tolist())
    z = lzma.compress(json.dumps(out, separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME); (ROOT / "data/end").mkdir(exist_ok=True); (ROOT / "data/end/end.xz").write_bytes(z); print(f"  {len(glyph)} letters, {len(z)} bytes")


if __name__ == "__main__":
    main()
