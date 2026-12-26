#!/usr/bin/env python3
"""[hwblurd]: screenshots of the motion-blur vectors (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace =
the whole cart) against tools/hwblur.py's model, every pixel of lines 0-255: the logo that stands, then a picture and
the one before it in the frame's inks, the rules, nothing else.  A picture may be one late (told; LATE % at most).
AceDL's shot may be of a frame before, and cut once by its beam: only konCePCja's tell what is late."""
import collections
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwblur as M  # noqa: E402
from test_hwcred import intro  # noqa: E402

FROM, LATE = M.T_TAKE, 2
READY = 10845                                  # until then its first ink may still be the cube's white
BG = 0x104
rgb = lambda c: bytes((c >> s & 15) * 17 for s in (8, 4, 0))
EDGE = {y: 0 for y in [*range(3), *range(218, 256)]} | {3: 0xFFF, 217: 0xFFF} | {y: BG for y in [*range(4, 24), *range(200, 217)]}


def lines(t, late=0, white=0):
    """-> lines 24-199 of frame t: {line: {x: colour}}; the picture LATE old"""
    o = collections.defaultdict(dict); n = (t - M.T0 >> 1) - late
    if t < M.T0 or n < 0:
        for x, y in M.logo(): o[y][x] = 0xFFF if t < white else 0xEEF
        return o
    c = M.inks(M.level(t)); a, b = M.picture(min(n, M.count() - 1)), M.picture(n - 1)
    for q in a | b: o[q[1]][q[0]] = c[2] if q in a and q in b else c[0]
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < M.T_END: shots.append((m[1], t, fn))
    bad = cut = late = 0; n = collections.Counter(); ages = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; near = {}

        def same(c, k):                   # AceDL's colours are a little off
            if (c, k) not in near: near[c, k] = max(abs(a - b) for a, b in zip(c, rgb(k))) <= (14 if ace else 0)
            return near[c, k]
        got = []
        for y in range(256):
            a = d[((oy + 2 * y) * w + ox) * 3:][:1920]; got.append([a[i:i + 3] for i in range(0, 1920, 6)])
        off = [y for y, c in EDGE.items() if not all(same(g, c) for g in got[y])]; seen = []; age = None
        for T, l in ((t, 0), (t - 1, 0), *([(t - 2, 0), (t - 3, 0)] if ace else []), (t, 1), (t - 1, 1), (t - 1, 2)):
            p = lines(T, l, READY * (t < READY and l > 0)); seen.append([y for y in range(24, 200) if not all(same(g, p[y].get(x, BG)) for x, g in enumerate(got[y]))])
            if not seen[-1]: age = t - (T & ~1) + 2 * l; break
        if age is None and ace and max(v[0] for v in seen) >= min(v[-1] for v in seen): cut += 1
        elif age is None: off += min(seen, key=len)
        elif not ace and M.T0 + 4 < t < M.F_OUT: ages[kind, t & 1, age] += 1
        if off:
            bad += 1
            if bad < 13: print(f"  {kind} frame {t}: {len(off)} lines off: {off[:8]}, picture lines {[len(v) for v in seen]}")
    for k in {k[:2] for k in ages}:       # on time: the same age for the even frames and for the odd ones
        v = [c for q, c in ages.items() if q[:2] == k]; late += sum(v) - max(v)
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; {late} pictures late; ages {dict(sorted(ages.items()))}")
    ok = n and not bad and late * 100 <= LATE * max(sum(n.values()), 50); print("[hwblurd]", "VERIFIED" if ok else "DIVERGED"); return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
