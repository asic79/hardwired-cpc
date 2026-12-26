#!/usr/bin/env python3
"""[hwtorusd]: screenshots of the dot torus (hw_probe.py / acerun.py, TAG b / aceb =
build/hwc.xpr, t / ace = the whole cart) against tools/hwtorus.py's model, every pixel of
lines 0-255: the three newest pictures' dots exactly, in their shades; the darkest plane is worked on
while it is on, so there may be the oldest picture's dots (not wiped yet) or the next one's, and no
others.  A picture may come late; how many did is told, LATE (%) are allowed.  AceDL's may be cut once by its beam."""
import collections
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwtorus as M  # noqa: E402
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB  # noqa: E402

FROM, TO, LATE = 8318, 8860, 3                    # before that: test_hwtwist.py (its last caption may leave late)
BG, SH = RGB[M.BG], [RGB[c] for c in M.SHADES]


@functools.lru_cache(16)
def dots(t): return M.dots(t) if M.T_IN <= t <= M.T_END else frozenset()


@functools.lru_cache(64)
def picture(t):
    """-> 200 lines of 160 sets of colours that may be there; t: the picture's time"""
    if not M.T_IN <= t < M.T_END:
        return [[{BG}] * 160] * 200
    d = 8 * M.shift(t); lay = [dots(t - 2 * a) for a in range(4)] + [dots(t + 2)]; o = [[{BG}] * 160 for _ in range(200)]
    for a in (4, 3):
        for x, y in lay[a]:
            if 0 <= y + d < 200:
                o[y + d][x] = {BG, SH[3]}
    for a in (2, 1, 0):
        for x, y in lay[a]:
            if 0 <= y + d < 200:
                o[y + d][x] = {SH[a]}
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < TO:
                shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); offs = collections.Counter()
    edge = {y: RGB[0] for y in [*range(3), *range(218, 256)]} | {3: RGB[0xFFF], 217: RGB[0xFFF]} | {y: BG for y in [*range(4, 8), *range(208, 217)]}
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tab = {}
        def col(c):                       # AceDL's colours -> the nearest of ours
            if c not in tab:
                k = min((*SH, BG, RGB[0], RGB[0xFFF]), key=lambda k: sum(abs(a - b) for a, b in zip(k, c))); tab[c] = k if max(abs(a - b) for a, b in zip(k, c)) <= (14 if ace else 0) else c
            return tab[c]
        got = []
        for y in range(256):
            a = d[((oy + 2 * y) * w + ox) * 3:][:1920]; q = [a[i:i + 3] for i in range(0, 1920, 3)]
            got.append([col(q[i]) if q[i:i + 4] == [q[i]] * 4 else b"" for i in range(0, 640, 4)])
        off = [y for y, c in edge.items() if any(g != c for g in got[y])]; best = None; seen = []
        for T in [t + (t & 1) + k for k in (0, 2, -2, 4, -4)]:
            p = picture(T); w_ = [y + 8 for y in range(200) if any(g not in s for g, s in zip(got[y + 8], p[y]))]; seen.append(w_)
            if best is None or len(w_) < len(best[0]):
                best = w_, T - t
            if not w_:
                break
        if best[0] and ace and max(v[0] for v in seen if v) >= min(v[-1] for v in seen if v):
            cut += 1
        elif off + best[0]:
            bad += 1
            if bad < 13:
                print(f"  {kind} frame {t}: {len(off + best[0])} lines off: {(off + best[0])[:8]}")
        elif M.T_IN + 8 < t < M.T_END - 4:
            offs[ace, best[1]] += 1
    # on time: the same two offsets, for the even frames and the odd ones; those that are less are late.  Each emulator by itself: AceDL's
    # screenshot may be of the frame before
    all_ = sum(offs.values()); late = 0
    for a in (False, True):
        for odd in (0, 1):
            v = [c for (k, o), c in offs.items() if k == a and o % 2 == odd]; late += sum(v) - max(v, default=0)
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; late {late} of {all_}; offsets {({'ace' if a else 'kc': dict(sorted((o, c) for (k, o), c in offs.items() if k == a)) for a in (False, True)})}")
    ok = n and not bad and late * 100 <= LATE * max(all_, 34); print("[hwtorusd] VERIFIED" if ok else "[hwtorusd] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
