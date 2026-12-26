#!/usr/bin/env python3
"""[hwhandd]: screenshots of the hand that wipes the valley (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole
cart) against tools/hwhand.py's model, every pixel of lines 0-255: the hand at its frame's place; a cell of the valley is there before its time
and gone LATE frames after it.  A shot may be of the frame before, AceDL's of three before, and cut once by its beam."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwhand as D  # noqa: E402
import hwvalley as V  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, LATE, FIRST = 14, 10, 4             # AceDL's colours are a little off;  it may still be missing in its first FIRST frames (its fingertips, at the bottom)
LINES = V.overlay(D.T_0)


@functools.lru_cache(8)
def frame(t, there=True):
    """-> 256 lines of 320 (ink, the other ink it may be)"""
    o = [[(0, 0)] * 320 for _ in range(256)]
    for y in range(108):
        l = LINES[V.TOP + y]
        for c in range(80):
            at = D.G_0 + 2 * D.time(y >> 1, c)
            for x in range(4 * c, 4 * c + 4): o[V.TOP + y][x] = (l[x], l[x]) if t < at else (0, l[x]) if t < at + LATE and t < D.T_GONE else (0, 0)
    if there and (p := D.place(t)):
        for x, y, mag, q in D.sprites():
            w, h = (2, 4) if mag == 15 else (1, 2)
            for r in range(16):
                for c in range(16):
                    if v := q[r][c]:
                        for yy in range(p[1] + y + h * r, p[1] + y + h * r + h):
                            for xx in range(p[0] + x + w * c, p[0] + x + w * c + w):
                                if 0 <= yy < 256 and 0 <= xx < 320: o[yy][xx] = (D.inks()[v - 1],) * 2
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and D.T_0 + 1 <= t < min(D.T_GONE + 60, 15977): shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); ages = collections.Counter()
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0; seen = []; best = None
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]

        @functools.lru_cache(None)
        def same(c, ks): return any(all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0))) for k in ks)
        for T, there in [(T, h) for T in (t, t - 1, *((t - 2, t - 3) if ace else ())) for h in ((True, False) if T < D.T_0 + FIRST else (True,))]:
            off = [y for y, l in enumerate(frame(T, there)) if not all(same(c, k) for c, k in set(zip(got[y], l)))]; seen.append(off)
            if not off: best = t - T; break
        if best is None and ace and any(new[0] >= old[-1] for i, new in enumerate(seen) for old in seen[i + 1:]): cut += 1
        elif best is None: bad += 1; m = min(seen, key=len); print(f"  {pathlib.Path(fn).name} (frame {t}): {len(m)} lines differ, {m[:12]}")
        else: ages[kind, best] += 1
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; ages {dict(ages)}"); ok = shots and not bad
    print("[hwhandd]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
