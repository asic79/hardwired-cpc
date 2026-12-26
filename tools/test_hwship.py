#!/usr/bin/env python3
"""[hwship]: screenshots of SPACE, the pictures the ship flies through and the doors (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the
whole cart) against tools/hwship.py's model, every Amiga pixel: the picture in its fade, both palettes, the ship's shape (at most SLIP frames late), the
man, the small ship, the doors.  A shot may be of the frame before, AceDL's of three before; the beam may cut one."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwship as D  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, SLIP = 14, 2
P = D.pics(); NAMES = list(P["pics"]); SCRIPT = D.script(); PENS = {n: [[int(c, 16) for c in l] for l in p["pens"]] for n, p in P["pics"].items()}; EDGE = D.edge_sprites(); DOORS = D.doors()
LISTS = {s: D.timeline(s) for s in D.LAG}; MAN = [(t, r) for t, r in D.man()]; INK = [0] + D.inks(); TINY = D.tiny(); TIN = [0] + [D.TINYC[c] for c in "Wbdg"]; BEGIN, END = D.T["title"], 24297


def fade(c, b, out): return sum((max(0, (c >> s & 15) - b) if out else min(c >> s & 15, b)) << s for s in (8, 4, 0))


@functools.lru_cache(None)
def level(u):
    """-> picture (5: the title), level, out"""
    n = None
    for t, c, a, b, d in SCRIPT:
        if t <= u and c == 1: n = a, b, d
    return n


@functools.lru_cache(None)
def shape(s, i): return [D.L.paint(l, D.WIDE) for l in LISTS[s][i][2].xs]


@functools.lru_cache(512)
def frame(u, i):
    """frame u with the ship's shape i (or the doors' picture i), -1: none -> 256 lines of 320 colours"""
    k, b, out = level(u)
    if k == 5:
        o = [[0] * 320 for _ in range(256)]; t = P["title"]
        for y, l in enumerate(t["pens"]): o[t["y"] + y][t["x"]:t["x"] + len(l)] = [fade(t["pal"][int(c)], b, out) for c in l]
        return [tuple(l) for l in o]
    n = NAMES[k]; p = P["pics"][n]; pal = [[fade(c, b, out) for c in q] for q in (p["pals"][0], p["pals"][-1])]; pen = PENS[n]
    if n == "doors":
        v = D.light(u); q = DOORS[i][1] if i >= 0 else None; pal = [[*pal[0][:D.D_LIGHT], v * 0x111, *pal[0][D.D_LIGHT + 1:]]] * 2
        if q is not None: pen = D.H.moved(pen, q, D.D_LIGHT)
    elif n in LISTS and i >= 0:
        pen = list(pen)
        for y, l in enumerate(shape(n, i)):
            if any(l): pen[2 * y], pen[2 * y + 1] = ([a or c for a, c in zip(l, pen[2 * y + j])] for j in (0, 1))
    o = [[c for x in l for c in (pal[y >= p["split"] + 2 and bool(p["split"])][x],) * 2] for y, l in enumerate(pen)]

    def put(x, y, w, px, mx, my, ink):
        for j in range(len(px) // w * my):
            for a in range(w * mx):
                c = px[j // my * w + a // mx]
                if c and 0 <= x + a < 320 and 0 <= y + j < 256: o[y + j][x + a] = ink[c]
    if n == "hangar":
        r = [r for t, r in MAN if t <= u][-1:]; ink = [fade(c, b, out) for c in INK]
        for z in ([r[0][1 + 131 * j:][:131] for j in range(r[0][0])] if r else ()): put((z[0] | z[1] << 8) // 2, z[2], 16, [v for c in z[3:] for v in (c >> 4, c & 15)], 1, 1, ink)
    if n == "planet" and 0 <= (a := u - D.TINY_T) < D.TINY_N:
        x2 = 2 * (D.TINY_X - 12) + (a * 83 >> 6); s = TINY[256 * D.fire(a):][:256]; ink = [fade(c, b, out) for c in TIN]
        for j in range(16):                      # half pixels: the shots are read at every pixel's first half
            for h in range(32):
                c = s[16 * j + (h >> 1)]
                if c and not (x2 + h) & 1: o[D.TINY_Y - 8 + j][(x2 + h) >> 1] = ink[c]
    if n == "doors" and i >= 0:
        m = D.moved(u); ink = pal[0]
        for e in range(16): put((148 - m) if e < 8 else 140 + m, e % 8 * 32, 16, EDGE[256 * e:][:256], 2, 2, ink)
    return [tuple(l) for l in o]


def rest(fits, u, i, got, same2):
    """the doors: a step is shown when it is as good as ready; its second piece, the outermost columns on the right, may still be on its way: there the buffer's step before"""
    if level(u)[0] != 4 or i < 1 or not fits[u, i] or i // 2 >= TAIL[i & 1][0]: return
    x0 = 4 * (TAIL[i & 1][1] + i // 2); f, g = frame(u, i), frame(u, max(0, i - 2))
    off = [y for y in fits[u, i] if not all(same2(c, k, k2 if x >= x0 else k) for x, (c, k, k2) in enumerate(zip(got[y], f[y], g[y])))]
    if len(off) < len(fits[u, i]): fits[u, i] = off; tails.append(u)      # (the beam may cut such a frame, too)


tails = []; TAIL = [(80 - o["cut"] + 1, o["cut"]) for o in D.door_code()[0]]


def due(u):
    n = NAMES[level(u)[0]] if level(u)[0] < 5 else ""; l = [t for t, *_ in (DOORS if n == "doors" else LISTS.get(n, ()))]; return max([i for i, t in enumerate(l) if t <= u], default=0 if n == "hangar" else -1)


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; n = collections.Counter(); bad = cut = 0; late = collections.Counter(); lag = collections.Counter()
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and BEGIN + 5 <= t < END: shots.append((m[1], t, fn))
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]

        @functools.lru_cache(None)
        def same(c, k): return all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
        fits = {}; old = 3 if ace else 1; same2 = functools.lru_cache(None)(lambda c, k, k2: same(c, k) or same(c, k2))
        for u in range(t, t - old - 1, -1):
            for i in range(due(u - SLIP) if level(u)[0] == level(u - SLIP)[0] else due(u), due(u) + 1): fits[u, i] = [y for y in range(256) if not all(same(c, k) for c, k in set(zip(got[y], frame(u, i)[y])))]; rest(fits, u, i, got, same2)
        (u, i), off = min(fits.items(), key=lambda q: (len(q[1]), t - q[0][0]))
        if len(off) > 1:                         # cut by the beam: one frame's lines above, another's below
            for a in fits.values():
                for b in fits.values():
                    if a is not b and max(a, default=-1) <= min(b, default=256) + 1: off = []; cut += 1; break
                if not off: break
        off = off if len(off) > 1 else []        # (the beam within a line)
        lag[t - u] += 1; late[due(u) - i] += 1
        if off: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}, {NAMES[level(u)[0]] if level(u)[0] < 5 else 'title'}, shape {i}): {len(off)} lines differ, {off[:12]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; shown is the frame .. before {dict(lag)}, shapes behind {dict(late)}; the doors' last columns still coming in {len(tails)}"); ok = shots and not bad
    print("[hwship]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
