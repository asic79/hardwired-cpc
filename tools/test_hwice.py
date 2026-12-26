#!/usr/bin/env python3
"""[hwice]: screenshots of the vector ice (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against
tools/hwice.py's model, every pixel of lines 0-255: the plane line by line (its big pictures are drawn in parts), then the caption at one step of
its fade, and the letters: the picture that is due, at most SLIP frames late.  A shot may be of the frame before, AceDL's of three before."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwice as D  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, SLIP, PARTS, SWITCH = 14, 6, 9, (D.T_FIELD - 1, D.T_FIELD + 22)       # AceDL's colours are a little off; the field's own rules in SWITCH
TOP, X, ROW, CAP_Y, CAP_X = 121, 56, 123, 24, 16; BLUE = D.BLUE; PIX = {D.mode0(a, b): (a, b) for a in range(16) for b in range(16)}
JOBS = [(45, h) for h in range(1, 12)] + [(16 + i % 30, 11) for i in range(630)] + [(45, h) for h in range(10, -1, -1)]; TIMES = D.times(); CAPTION = D.caption()



def level(v, l): return sum((((v >> s & 15) * l + 4) // 8) << s for s in (8, 4, 0))


@functools.lru_cache(None)
def letters(k, high):
    """-> the picture's lines, 4 pixels a byte"""
    return [[c for b in l for p in PIX[b] for c in (D.SHADES[p],) * 2] for l in D.picture(k, high)]


whole = functools.lru_cache(64)(lambda t: D.plane(t) if t >= 15977 else {})


@functools.lru_cache(8192)
def plane(t, y):
    l = whole(t).get(y); return tuple(BLUE if l and l[x >> 2] >> 7 - (x & 3) & 1 else 0 for x in range(320))


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and D.T_0 + 10 <= t < D.T_END: shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); ages = collections.Counter(); slips = collections.Counter()
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]

        @functools.lru_cache(None)
        def same(c, k): return all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
        line = lambda y, want: all(same(c, k) for c, k in set(zip(got[y], want)))
        old = 3 if ace else 1; off = []; age = None; black, blue = (0,) * 320, (BLUE,) * 320
        if t < SWITCH[0]:
            off = [y for y in range(256) if not any(line(y, plane(T, y)) for T in range(t, t - old - PARTS, -1))]
            if len(off) == 1: cut += 1; off = []   # (the beam within a line)
        elif t < SWITCH[1]:                     # the plane's last parts, then the field, the first letters may come; above it: black or a dark caption
            off = [y for y in range(TOP) if not line(y, black) and not all(max(c) < 100 for c in got[y])]
            off += [y for y in range(TOP, 256) if not line(y, blue) and not any(line(y, plane(T, y)) for T in range(D.T_FIELD, D.T_FIELD - 12, -1)) and not (ROW <= y < ROW + D.ROWS)]
        else:
            fades = [[0] + [level(c, l) for c in D.CAP] for l in range(9)]; best = None
            for i in range(len(TIMES) - 1, -1, -1):
                if TIMES[i] > t or i + 1 < len(TIMES) and TIMES[i + 1] < t - old - SLIP: continue
                p = letters(*JOBS[i]); o = [y for y in range(TOP, 256) if not line(y, blue if not ROW <= y < ROW + D.ROWS else (BLUE,) * X + tuple(p[y - ROW]) + (BLUE,) * (320 - X - len(p[0])))]
                if best is None or len(o) < len(best): best = o; age = i
                if not o: break
            if best and all(ROW <= y < ROW + D.ROWS for y in best):      # the beam in a picture that changes: neighbours' lines, one after the other;
                cuts = 2 if ace else 1; first = max(i for i in range(len(TIMES)) if TIMES[i] <= t) + 1      # AceDL's shot is cut by itself too
                fits = {i: [line(ROW + y, (BLUE,) * X + tuple(letters(*JOBS[i])[y]) + (BLUE,) * 56) for y in range(D.ROWS)] for i in range(max(0, first - 8), min(first + 1, len(JOBS))) if i + 1 >= len(TIMES) or TIMES[i + 1] >= t - old - SLIP}
                for way in (1, -1):              # cost[i]: the fewest lines nobody has, now in picture i, after so many cuts (a cut's own pair of lines may be odd)
                    cost = {(i, 0): 0 for i in fits}
                    for y in range(D.ROWS):
                        cost = {(i, c): min(cost.get((i, c), 999) + (not fits[i][y]), *(cost.get((i - way * w, c - 1), 999) for w in range(1, 3 if ace else 2))) for i in fits for c in range(cuts + 1)}
                    if best and first and t - TIMES[first - 1] <= old + SLIP and any(v <= 2 * c for (i, c), v in cost.items()): cut += 1; best = []; age = len(TIMES)
            off = best if best is not None else [-1]
            if not off and age + 1 < len(TIMES): slips[max(0, t - TIMES[age + 1])] += 1
            tops = []
            for f in fades:
                o = []
                for y in range(TOP):
                    want = black if not CAP_Y <= y < CAP_Y + 78 else (0,) * CAP_X + tuple(f[v] for b in CAPTION[y - CAP_Y] for v in (b >> 7 - i & 1 | (b >> 3 - i & 1) << 1 for i in range(4))) + (0,) * (320 - CAP_X - 4 * D.CAPW)
                    if not line(y, want): o.append(y)
                tops.append((len(o), o))
            top = min(tops)[1]
            for (_, a), (_, b) in [q for p in zip(tops, tops[1:]) for q in (p, p[::-1])]:      # the beam where the fade goes one step on
                if top and max(b, default=-1) < min(a, default=TOP): cut += 1; top = []
            off = top + off
        if off: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}): {len(off)} lines differ, {off[:12]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; frames a picture was late: {dict(slips)}"); ok = shots and not bad
    print("[hwice]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
