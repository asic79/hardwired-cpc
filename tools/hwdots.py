#!/usr/bin/env python3
"""Hardwired's ball of dots over the chequered valley, for src/hw/dots.asm, and a model of its pictures, exact to the pixel.
179 dots, turned by one angle about two axes (4 degrees a frame: 90 pictures a turn), all of them drawn, a picture every other frame;
it falls in, hangs, bounces, and changes into a cube (a straight blend of the points in 45 frames).  Places: 50 Hz, from the original.
Shown by 8 sprites, four times as wide as a mode 2 pixel: 32 x 64 pixels; the other 8 are drawn on meanwhile.
A dot's place is a sum of table entries: column = Yu[y] + Zu[z] (eighths), line = Yv[y] + Zv[z] + Xv[x] (quarters); no perspective
(it is 1.3 pixels at most); the entries: products by quarter squares, made anew for each picture.  A dot below the floor is put on it.
data/valley/dots.xz: the points of the ball and of the cube, the places, the floor's line for each x, from the original's memory."""
import functools
import json
import lzma
import math
import pathlib
import sys

import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE = 76
T_0, T_BLEND, T_CUBE, T_FADE, T_END = 14143, 15222, 15267, 15434, 15441     # it comes; changes; is the cube; gets darker; is gone
PHASE = 14232; STEP, STEPB = 2, 4               # angle 0; frames a picture, in the change
INKS = 0x345, 0x567, 0x89B; FADE = [INKS, (0x235, 0x457, 0x77A), (0x234, 0x346, 0x669), (0x124, 0x335, 0x557), (0x123, 0x234, 0x446), (0x112, 0x123, 0x335), (0x012, 0x112, 0x223), (0, 0x001, 0x112), (0, 0, 0)]
DOT = [(0, 1, 1), (0, 2, 1), (0, 3, 1), (1, 0, 1), (1, 1, 3), (1, 2, 2), (1, 3, 1), (1, 4, 1), (2, 1, 1), (2, 2, 1), (2, 3, 1)]     # column, line, pen
TY, TZ, TX = 0xA0, 0xA2, 0xA4                  # the sums' tables (pages): column, then line; X: line only
PEAK = 256 * 1.2 / 3                           # 300 units of the points, in the sums' units


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/valley/dots.xz").read_bytes()))


def points(s): return data()[("points", "cube")[s]]


@functools.lru_cache(None)
def levels(s, axis):
    """The coordinates there are (x and y have one table), the largest first, + before -, 0 last"""
    v = {p[a] for p in points(s) for a in ((2,) if axis == 2 else (0, 1))}; o = sorted(v, key=lambda x: (-abs(x), x < 0)); assert len(o) <= 64; return o


def index(s, axis, v): return levels(s, axis).index(v) + 64 * s
def size(v): return math.floor(127 * abs(v) / 300 + .5)
def square(n): return math.floor(n * n / 4 * PEAK / 127 ** 2 + .5)
def product(b, v): p = square(b + size(v)) - square(b - size(v)); return p if v >= 0 else -p


@functools.lru_cache(None)
def turns():
    """Angle J: the factors of Yu, Yv, Zu, (Zv: always one sign,) Xv"""
    r = lambda v: math.floor(v + .5); o = []
    for j in range(90): a = math.radians(4 * (j + 1)); s, c = math.sin(a), math.cos(a); o.append((r(-127 * c), r(-127 * s * c), r(127 * s), r(-127 * c * c), r(-127 * s)))
    return o


def angle(t): return (t - PHASE) % 90
def scaled(b, f): return (abs(b) * f >> 8) * (1 if b >= 0 else -1)
def blend(t): k = t - T_BLEND; return min(255, round(256 * (45 - k) / 45)), round(256 * k / 45)


def place(t):
    """-> the left upper corner of the 64 x 64 pixels the ball is in, in frame T"""
    x, y = data()["way"][min(max(t, T_0), T_END - 1) - T_0]; return x + 40, y + 51


def limit(t):
    """-> for each column a dot may be in: the lowest line for it, quarters"""
    x, y = place(t); f = data()["floor"]; o = []
    for c in range(30): v = f[min(2 * ((x >> 1) + c) + 1, 319)] - 1 - y; o.append(240 if v >= 60 else 4 * max(v, 0))
    return o


@functools.lru_cache(None)
def order(s):
    """The dots as they are drawn"""
    return sorted(range(len(points(s))), key=lambda i: (points(s)[i][2], points(s)[i][1], points(s)[i][0]))


def places(t):
    """The picture for frame T -> [(column 0-31, line 0-63)] of the dots, as the sums give them"""
    q = turns()[angle(t)]; lim = limit(t); o = []; mix = T_BLEND <= t < T_CUBE; s = int(t >= T_CUBE)
    if mix: parts = [(k, [scaled(b, f) for b in q]) for k, f in enumerate(blend(t))]
    else: parts = [(s, q)]
    memo = {(k, n, v): product(w[n], v) for k, w in parts for n, a in enumerate((1, 1, 2, 2, 0)) for v in levels(k, a)}
    for i in order(0 if mix else s):
        u = v = 120
        for k, _ in parts: x, y, z = points(k)[i]; u += memo[k, 0, y] + memo[k, 2, z]; v += memo[k, 1, y] + memo[k, 3, z] + memo[k, 4, x]
        assert 0 <= u < 240 and 0 <= v < 240, (t, u, v); c = u >> 3; o.append((c, min(v, lim[c]) >> 2))
    return o


def picture(t):
    """-> 64 lines of 32 pens"""
    o = [[0] * 32 for _ in range(64)]
    for c, l in places(t):
        for a, b, p in DOT: o[l + b][c + a] = p
    return o


PENS = {1: "b", 3: "3", 2: "2"}                # (pen 1 is in B, 16 in C)


def plot(cx, cy):
    """A dot's code, HL = its corner's byte, A = L: a sprite is a page, two side by side; CX, CY of its columns, lines are on the next one"""
    todo = sorted((((a + cx >= 3) + 2 * (b + cy >= 5)), (16 * b + a - 16 * (a + cx >= 3)) & 255, p) for a, b, p in DOT); h = l = acc = 0; q = []
    for page, low, p in todo:
        if page != h: q += ["inc h"] * (page - h); h = page
        d = low - l & 255; e = low - acc & 255
        if d in (0, 1, 2, 255) and not (d and e == 16 and d != 1): q += ["inc l"] * d if d < 3 else ["dec l"]
        elif 16 <= e < 18 or e % 16 < 2 and e <= 64: q += ["add a,c"] * (e // 16) + ["ld l,a"] + ["inc l"] * (e % 16); acc += e // 16 * 16
        else: q += ["ld a,l", f"add a,{d}", "ld l,a"]; acc = low
        l = low; q.append(f"ld (hl),{PENS[p]}")
    return "".join(f"        {x}\n" for x in q + ["ret"])


def shape(s):
    """All dots of a shape, one after the other: those of a level of z, of a y share what they can"""
    g = {}; o = []
    for i in order(s): x, y, z = points(s)[i]; g.setdefault(z, {}).setdefault(y, []).append(x)
    for z in g:
        o += [f"ld hl,{TZ * 256 + index(s, 2, z)}", "ld a,(hl)", "ld ixl,a", "inc h", "ld a,(hl)", "ld ixh,a"]
        for y, n in g[z].items():
            o += [f"ld hl,{TY * 256 + index(s, 1, y)}", "ld a,(hl)", "add a,ixl", "ld e,a", "inc h", "ld a,(hl)", "add a,ixh"]
            if len(n) > 1: o += ["ld iyl,a", "ld iyh,e"]
            for k, x in enumerate(n):
                if k: o += ["ld a,iyl", "ld e,iyh"]
                o += [f"ld hl,{TX * 256 + index(s, 0, x)}", "add a,(hl)", "call d_dot"]
    return "".join(f"        {x}\n" for x in o + ["ret"])


def table(s, axis):
    """A sums' table: HL there, IX = the squares' middle + the factor, C = what is added"""
    o = []
    q = levels(s, axis)
    for v in q:
        a = size(v)
        if v > 0 and -v in q: o += [f"ld a,(ix+{a})", f"sub (ix-{a})", "ld d,a", "add a,c", "ld (hl),a", "inc l", "ld a,c", "sub d", "ld (hl),a", "inc l"]
        elif not v: o += ["ld (hl),c"]
        elif -v not in q: o += [f"ld a,(ix{'+-'[v < 0]}{a})", f"sub (ix{'-+'[v < 0]}{a})", "add a,c", "ld (hl),a", "inc l"]
    return "".join(f"        {x}\n" for x in o + ["ret"])


def ways(): return [f"{max(0, (i & 15) - 13)}{max(0, (i >> 4) - 11)}" if i & 15 > 13 or i >> 4 > 11 else "01" for i in range(256)]     # by the corner's low byte


def spans():
    """The code that clears a picture, H = its first page: only where dots of any picture can be"""
    m = {(c + a, l + b) for t in range(T_0, T_END) for c, l in set(places(t)) for a, b, _ in DOT}; o = []; n = 0
    for page in range(8):
        if page: o.append("inc h")
        for y in range(16):
            q = [x for x in range(16) if (x + 16 * (page & 1), y + 16 * (page >> 1)) in m]
            if q: k = q[-1] - q[0] + 1; n += k; o += [f"ld l,{16 * y + q[0]}"] + ["ld (hl),a", "inc l"] * (k - 1) + ["ld (hl),a"]
    return "".join(f"        {x}\n" for x in o + ["ret"]), n


def lookups():
    """4 pages, by a sum: a line's sprite in the first 8 (+ 0x40: over its end), its low byte; a column's low byte, sprite (+ 0x40)"""
    v = [min(i, 239) >> 2 for i in range(256)]; u = [min(i, 239) >> 3 for i in range(256)]
    return bytes(0x40 + ((y >> 4) << 1) + 0x40 * (y & 15 > 11) for y in v) + bytes((y & 15) << 4 for y in v) + bytes(x & 15 for x in u) + bytes((x >> 4) + 0x40 * (x & 15 > 13) for x in u)


def way():
    """-> where it hangs still, frames until then, the frame it goes on, then a byte a frame: x + 8 << 4 | y + 8"""
    w = [place(t) for t in range(T_0, T_END)]; a = w.index(w[200]); b = next(i for i in range(a, len(w)) if w[i] != w[a]) - 1
    assert all((q[0] - p[0], q[1] - p[1]) == (0, 1) for p, q in zip(w[:a], w[1:a + 1])); o = [(q[0] - p[0], q[1] - p[1]) for p, q in zip(w[b:], w[b + 1:])]; assert all(-8 <= v < 8 for q in o for v in q)
    return w, a, b, bytes((x + 8) << 4 | y + 8 for x, y in o)


def main():
    out = lambda n, b: (B / n).write_bytes(bytes(v & 255 for v in b)); txt = lambda n, s: (B / n).write_text(s)
    txt("dot_v.inc", "".join(f"dv_{x}{y}:\n        ex    de,hl\n        ld    a,l\n{plot(x, y)}" for x in range(3) for y in range(5) if x or y) + "        align 256\nd_jump:\n" + "".join("        defb " + ",".join(f"dv_{v} {b}" for v in ways()[i:i + 16]) + "\n" for b in ("& 255", ">> 8") for i in range(0, 256, 16)))
    c, n = spans(); txt("dot_c.inc", c); txt("dot_f.inc", plot(0, 0)); txt("dot_0.inc", shape(0)); txt("dot_1.inc", shape(1)); lk = lookups(); z = zxpack.encode(lk); (B / "dot_l.zx").write_bytes(z)
    txt("dot_t.inc", f"d_t0:\n{table(0, 0)}d_t0z:\n{table(0, 2)}d_t1:\n{table(1, 0)}d_t1z:\n{table(1, 2)}")
    out("dot_s.bin", [square(i - 256) for i in range(512)]); q = turns(); out("dot_a.bin", [w[0] for w in q] + [w[1] for w in q] + [w[3] for w in q] + [w[2] for w in q] + [w[2] for w in q[:45]])
    out("dot_b.bin", [v for t in range(T_BLEND, T_CUBE) for v in blend(t)])
    out("dot_m.bin", [v for i in order(0) for s in (0, 1) for v in (index(s, 1, points(s)[i][1]), index(s, 2, points(s)[i][2]), index(s, 0, points(s)[i][0]))])
    w, a, b, e = way(); out("dot_w.bin", e)
    f = data()["floor"]; out("dot_g.bin", [min(255, f[min(2 * i + 1, 319)]) for i in range(160)])
    out("dot_p.bin", [v for r in FADE for c in r for v in ((c >> 4 & 0xF0) | c & 15, c >> 4 & 15)])
    txt("dot_n.inc", "".join(f"{k:9}equ   {v}\n" for k, v in dict(DOT_PAGE=PAGE, DOT_T0=T_0, DOT_TB=T_BLEND, DOT_TC=T_CUBE, DOT_TF=T_FADE, DOT_TE=T_END, DOT_PH=PHASE, DOT_ST=STEP, DOT_SB=STEPB, DOT_N=len(points(0)), DOT_X=w[0][0], DOT_Y=w[0][1] + 40, DOT_WA=T_0 + a, DOT_WB=T_0 + b).items()))
    print("  the dots:", len(points(0)), "in the ball; clearing", n, "bytes; the way", len(e), "bytes; look-ups", len(z))


if __name__ == "__main__":
    sys.exit(main())
