#!/usr/bin/env python3
"""[hwcubed]: screenshots of the cube that sprays the logo (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr,
t / ace = the whole cart) against tools/hwcube.py's model, every pixel of lines 0-255: the strip with the dots, the
cube's picture (a new one every second frame) in the frame's inks.  The dots move while the beam is among them: each
may be at this frame's place or at the last one's, but at one of them, and nothing else may be lit; CROSS pixels are
allowed where dots cross.  A picture may be one late (told; LATE % at most).  AceDL's shot may be of a
frame before, and cut once by its beam: only konCePCja's tell what is late."""
import collections
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwcube as M  # noqa: E402
from test_hwcred import intro  # noqa: E402

FROM, TO, LATE, CROSS = 8860, M.T_END, 3, 3
BG = 0x104
rgb = lambda c: bytes((c >> s & 15) * 17 for s in (8, 4, 0))


@functools.lru_cache(8)
def flights(t):
    """-> what has landed, [(a flying dot's place now, the one before)], all that may be lit"""
    T, S = M.targets(), M.starts(); done = set(); fly = []; every = set()
    for i in range(M.launched(t)):
        n = t - (M.ONE if not i else M.DOTS + i - 1) + 1
        at = [tuple(256 * s + 128 + 8 * m * (e - s) >> 8 for s, e in zip(S[i], T[i])) for m in (min(32, n), min(32, n - 1))]
        at = [q if q[1] < 96 else None for q in at]; every |= {q for q in at if q}
        if n > 32:
            done.add(T[i])
        else:
            fly.append((at[0], at[1] if n > 1 else None))
    return done, fly, every


def strip(lit, t):
    """How many pixels of the strip are wrong (lit: those that are on), the lines"""
    done, fly, every = flights(t); miss = done - lit | {a or b for a, b in fly if None not in (a, b) and a not in lit and b not in lit}; more = lit - every
    return sorted(y for _, y in miss | more), len(miss)


def below(p, t, now):
    """The dots below the strip, over the cube: frame NOW's"""
    p = [list(r) for r in p]
    for x, y in M.sprites(now):
        p[y - 104][x] = 0xFFF
    return p


def cube(t, late=0):
    """-> lines 104-207 of frame t, 320 colours (0x0RGB) each; the cube's picture LATE pictures old"""
    o = [[BG] * 320 for _ in range(104)]; T = (t if t & 1 else t - 1) - 2 * late
    if M.T_IN <= T < M.T_OFF:
        ink = [BG, *M.inks(M.level(t))]
        for y, r in enumerate(M.cube(T)):
            o[y + M.YO - 13 - 104][M.XO - 20:M.XO + 80] = [ink[p] for p in r]
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < TO:
                shots.append((m[1], t, fn))
    bad = cut = late = cross = missing = 0; n = collections.Counter(); ages = collections.Counter()
    edge = {y: 0 for y in [*range(3), *range(218, 256)]} | {3: 0xFFF, 217: 0xFFF} | {y: BG for y in [*range(4, 8), *range(208, 217)]}
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; near = {}
        def same(c, k):                   # AceDL's colours are a little off
            if (c, k) not in near:
                near[c, k] = max(abs(a - b) for a, b in zip(c, rgb(k))) <= (14 if ace else 0)
            return near[c, k]
        got = []
        for y in range(256):
            a = d[((oy + 2 * y) * w + ox) * 3:][:1920]; got.append([a[i:i + 3] for i in range(0, 1920, 6)])
        off = [y for y, c in edge.items() if not all(same(g, c) for g in got[y])]
        off += [y for y in range(8, 104) for g in got[y] if not same(g, 0xFFF) and not same(g, BG)]
        lit = {(x, y) for y in range(96) for x in range(320) if same(got[y + 8][x], 0xFFF)}; ws = [strip(lit, T) for T in (t, t - 1, t - 2, t - 3)[:2 + 2 * ace]]; w_, gone = min(ws, key=lambda v: len(v[0]))
        if ace and len(w_) > CROSS:           # cut: one frame down to a line, another one from there on
            w_ = min(([y for y in a if y < c] + [y for y in b if y >= c] for a, _ in ws for b, _ in ws for c in range(0, 97, 4)), key=len); cut += len(w_) <= CROSS
        seen = []; age = None                 # the cube: which picture, in which frame's inks
        for T, l in ((t, 0), (t - 1, 0), *([(t - 2, 0), (t - 3, 0)] if ace else []), (t, 1), (t - 1, 1), (t - 1, 2)):
            p = below(cube(T, l), t, T); seen.append([y + 104 for y in range(104) if not all(same(g, c) for g, c in zip(got[y + 104], p[y]))])
            if not seen[-1]:
                age = t - (T if T & 1 else T - 1) + 2 * l; break
        if len(w_) > CROSS:
            off += [y + 8 for y in w_]
        elif age is None and ace and max(v[0] for v in seen) >= min(v[-1] for v in seen):
            cut += 1
        elif age is None:
            off += min(seen, key=len)
        elif not ace and M.T_IN + 8 < t < M.T_OFF - 4:
            ages[kind, t & 1, age] += 1
        if off:
            bad += 1
            if bad < 13:
                print(f"  {kind} frame {t}: {len(off)} lines off: {off[:8]}, dots {len(w_)}, {gone}")
        else:
            cross += len(w_); missing += gone
    # on time: the same age for the even frames and for the odd ones; others are late
    for k in {k[:2] for k in ages}:
        v = [c for q, c in ages.items() if q[:2] == k]; late += sum(v) - max(v)
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; {late} pictures late; {cross} pixels where dots cross, {missing} of them not lit; ages {dict(sorted(ages.items()))}")
    ok = n and not bad and late * 100 <= LATE * max(sum(n.values()), 34); print("[hwcubed] VERIFIED" if ok else "[hwcubed] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
