#!/usr/bin/env python3
"""[hwlogo]: screenshots of the big logo (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against tools/hwlogo.py's model, every
Amiga pixel: the logo's height, its colours, the ship's shape (at most SLIP frames late), the white border.  A shot may be of the frame before, AceDL's of
three before; the beam may cut one."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwlogo as G  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, SLIP = 14, 2
TL = G.timeline(); LEV = G.picture(); PAL1, PAL0 = G.inks(); W, FIRST = 0xFFF, 24330
rgb = lambda c: bytes(17 * (c >> s & 15) for s in (8, 4, 0))
SHARP = [[rgb(PAL1[p]) for p in l] for l in LEV]; FLY = [[rgb(PAL0[p]) for p in l] for l in LEV]


def state(t):
    """-> (what is on in frame t: -2 black, -1 rising, None still, else the shape; lines to go)"""
    if t >= G.END: return -2, 0
    if t >= TL[-1][0] + G.STILL: return None, 0
    k = max((k for k, (u, _, _) in enumerate(TL) if u <= t), default=-1)
    return (k, TL[k][1]) if k >= 0 else (-1, G.off(t))


@functools.lru_cache(64)
def frame(k, o):
    out = []
    for y in range(256):
        l = LEV and y - o - 5; row = [rgb(W)] * 256
        if k == -2: out.append([rgb(0)] * 320); continue
        if not o or y < 248:
            if k is None or k == -1: row = SHARP[l] if 0 <= l < 250 else row
            else:
                row = list(FLY[l]) if 0 <= l < 250 else row; r = (y - o) % 256
                if r >> 1 < len(TL[k][2].xs) and TL[k][2].xs[r >> 1]:
                    for x, p in enumerate(G.L.paint(TL[k][2].xs[r >> 1], 128)):
                        if p: row[2 * x:2 * x + 2] = [rgb(PAL0[q]) for q in G.PENS[p][::-1 if r & 1 else 1]]
        out.append([rgb(W)] * 32 + row + [rgb(W)] * 32)
    return out


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; n = collections.Counter(); bad = cut = 0; late = collections.Counter()
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FIRST <= t < G.END + 8: shots.append((m[1], t, fn))
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]

        @functools.lru_cache(None)
        def same(a, b): return all(abs(x - y) <= tol for x, y in zip(a, b))
        fits = {}
        for u in range(t, t - (3 if ace else 1) - SLIP - 1, -1):
            k = state(u)
            if k not in fits: fits[k] = [y for y in range(256) if not all(same(a, b) for a, b in set(zip(got[y], frame(*k)[y])))]
        now = state(t); k, off = min(fits.items(), key=lambda q: len(q[1])); late[list(fits).index(k)] += 1
        if len(off) > 1 and any(a is not b and max(a, default=-1) <= min(b, default=256) + 1 for a in fits.values() for b in fits.values()): off = []; cut += 1
        if len(off) > 1: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}, {now}, nearest {k}): {len(off)} lines differ, {off[:12]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; states behind {dict(late)}"); ok = shots and not bad
    print("[hwlogo]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
