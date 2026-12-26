#!/usr/bin/env python3
"""[hwstarsd]: screenshots of the stars (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart)
against tools/hwstars.py's model, every pixel of lines 0-255: the stars of the frame or the one before, the box, the inks,
the rules, the bands of the fade, the valley that rises (up to where the balls' part has its own frames).  AceDL's shot may be of a frame before, and cut once by its beam:
the newer frame above, an older one below, every line one of the two's."""
import collections
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwstars as M  # noqa: E402
import hwvalley as V  # noqa: E402
from test_hwcred import intro  # noqa: E402

FROM = 12362; NEAR = 14                   # AceDL's colours are a little off
RULE = {y: 0 for y in [*range(3), *range(218, 256)]} | {3: 0xFFF, 217: 0xFFF}


def pens(n):
    """The picture of frame n -> {line: {x: pen 1-3}}"""
    o = collections.defaultdict(dict)
    if n < M.T_IN: return o
    if n < M.T_C:
        for x, y in M.picture(n): o[y][x] = 1
    else:
        for (b, y), v in M.cpicture(n).items():
            for x in range(4):
                if p := (v >> 7 - x & 1) | (v >> 3 - x & 1) << 1: o[y][4 * b + x] = p
    return o


def shown(t):
    """-> the picture that is on in frame t"""
    if t < M.T_TURN: return t
    if t < M.T_C: return min(t - (t - M.T_TURN) % 2, M.T_TURN + (M.T_BOX - M.T_TURN) // 2 * 2)
    return min(t - (t - M.T_C) % 2, M.T_CE - 1 - (M.T_CE - 1 - M.T_C) % 2)


def frame(t, i):
    """-> lines of picture I with frame t's inks: [(ground, {x: colour})]"""
    p = pens(i); v = V.overlay(t); end = min(v, default=257) - 3; g, s = 0x104, (0x104,) * 3; o = []
    for at, a, b in M.inks():
        if at <= t: g, s = a, b
    for y in range(256):                   # (a band that begins on lines 0-8 is there from line 0: stars.asm's xs_b1, no interrupt so high)
        if y in v: o.append((0, dict(enumerate(v[y])))); continue
        k = max(0, (max(y, 8) - (M.BAND0 - t)) // 32 + 1) if t >= M.T_BAND + 4 else 0; k -= k > 0 and (at := M.BAND0 - t + 32 * (k - 1)) >= max(9, end)      # (no band just above the valley)
        if v and y >= 200 and min(v) < 203: q = {x + 192: n for x, n in p[y - 200].items() if x < 128}     # (three frames without the split: the RAM goes on)
        else: q = p[y]
        c = [sum(max(0, (v >> b & 15) - k) << b for b in (8, 4, 0)) for v in s] if k else s
        o.append((RULE.get(y, g) if i < M.T_TURN else g, {x: c[q - 1] for x, q in q.items() if i >= M.T_TURN or y not in RULE}))
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < V.T_GO: shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); ages = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0; seen = []; best = None
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]; known = {}

        def same(c, k):
            if (c, k) not in known: known[c, k] = all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
            return known[c, k]
        for T in (t, t - 1, *((t - 2, t - 3) if ace else ())):
            f = frame(T, shown(T)); off = []
            for y, (g, l) in enumerate(f):
                if not all(same(c, k) for c, k in set(zip(got[y], (l.get(x, g) for x in range(320))))): off.append(y)
            seen.append(off)
            if not off: best = t - T; break
        if best is None and ace and any(new[0] >= old[-1] for i, new in enumerate(seen) for old in seen[i + 1:]): cut += 1
        elif best is None: bad += 1; m = min(seen, key=len); print(f"  {pathlib.Path(fn).name} (frame {t}): {len(m)} lines differ, {m[:12]}")
        else: ages[kind, best] += 1
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; ages {dict(ages)}"); ok = shots and not bad
    print("[hwstarsd]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
