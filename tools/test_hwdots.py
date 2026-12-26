#!/usr/bin/env python3
"""[hwdotsd]: screenshots of the ball of dots over the chequered valley (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace =
the whole cart) against tools/hwdots.py's model, every pixel of lines 0-255: the ball exactly at its frame's place, with the picture of that
frame or of one before (up to OLD, OLDB in the change into the cube), the inks, the valley.  A shot may be of the frame before, AceDL's
of three before, and cut once by its beam: the newer frame above, an older one below."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwdots as D  # noqa: E402
import hwvalley as V  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR = 14                                 # AceDL's colours are a little off
OLD, OLDB, END, FIRST = 3, 6, D.T_END + 3, 4     # (the first picture is there FIRST frames after the original's at the latest; from END on: test_hwhand.py)
picture = functools.lru_cache(None)(D.picture)
BASE = [V.overlay(D.T_0)[y] if y in V.overlay(D.T_0) else [0] * 320 for y in range(256)]


def frame(t, p):
    """-> 256 lines of 320 inks: frame T with picture P (None: no ball)"""
    if p is None or t >= D.T_END: return BASE
    x, y = D.place(t); ink = D.FADE[min(max(t - D.T_FADE + 1, 0), 8)]; o = list(BASE)
    for j, r in enumerate(picture(p)):
        if 0 <= y + j < 256 and any(r):
            l = list(o[y + j])
            for i, v in enumerate(r):
                if v: l[x + 2 * i] = l[x + 2 * i + 1] = ink[v - 1]
            o[y + j] = l
    return o


def candidates(t):
    if t >= D.T_END or t < D.T_0: return [None]
    return [p for p in range(t, t - 1 - (OLDB if D.T_BLEND <= t < D.T_CUBE + OLDB else OLD), -1) if p >= D.T_0] + [None] * (t < D.T_0 + FIRST)


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and D.T_0 + 1 <= t < END: shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); ages = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0; seen = []; best = None
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]; known = {}

        @functools.lru_cache(None)
        def same(c, k): return all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
        base = [all(same(c, k) for c, k in set(zip(got[y], BASE[y]))) for y in range(256)]
        for T in (t, t - 1, *((t - 2, t - 3) if ace else ())):
            for p in candidates(T):
                off = [y for y, l in enumerate(frame(T, p)) if not (base[y] if l is BASE[y] else all(same(c, k) for c, k in set(zip(got[y], l))))]; seen.append((T, off))
                if not off: best = (t - T, None if p is None or T >= D.T_END else T - p); break
            if best: break
        if best is None and ace and any(a > b and new[0] >= old[-1] for a, new in seen for b, old in seen): cut += 1
        elif best is None: bad += 1; m = min((o for _, o in seen), key=len); print(f"  {pathlib.Path(fn).name} (frame {t}): {len(m)} lines differ, {m[:12]}")
        else: ages[kind, "change" if D.T_BLEND <= t < D.T_CUBE + OLDB else "", best[1]] += 1
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; pictures' ages {dict(ages)}"); ok = shots and not bad
    print("[hwdotsd]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
