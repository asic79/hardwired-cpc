#!/usr/bin/env python3
"""Hardwired's vector ice (Amiga 20280-21850), for src/hw/ice.asm, and a model of it.  As the original: 46 points of three flat letters are
turned (6 degrees a picture; upside down they are the same: 30 pictures), a pixel's shade is the number of layers it is under: the
filled letters 1-3 lines below their place, their outline 3-13 lines below (the original: 14; 4 bits hold it so).  Mode 0, 15 shades.
Here: at each edge marks +-16 (left pixel) or +-1 (right) in a column of bytes, then one adding pass down each column of bytes."""
import functools
import json
import lzma
import math
import pathlib

import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
POINTS = [(72, 26), (33, 26), (29, 23), (28, 17), (28, -27), (45, -27), (45, 12), (46, 13), (72, 13), (72, 25), (17, 26), (-22, 26), (-22, 13), (4, 13), (5, 11), (5, 7), (3, 6),
          (-17, 6), (-21, 3), (-22, -3), (-22, -22), (-19, -26), (-13, -27), (22, -27), (22, -14), (-4, -14), (-5, -13), (-5, -8), (-4, -7), (17, -7), (20, -5), (22, -2), (22, 21),
          (20, 24), (19, 25), (18, 25), (-28, 26), (-45, 26), (-45, -13), (-47, -14), (-72, -14), (-72, -27), (-33, -27), (-30, -25), (-28, -22), (-28, 25)]
SHAPES = [10, 26, 10]                          # so many points each, closed
X_0, COLS, ROWS = 28, 52, 112                  # the field: its first pixel (of 160), bytes a line, lines
Z_0, Z_N = 256, 308                            # the depths' tables: 2 x the original's / 10
UP = 80 + 2                                    # screen row = 230400 / depth - UP
SIN = [round(127 * math.sin(i * math.pi / 30)) for i in range(75)]
RCP = [min(255, round(65536 / z)) for z in range(Z_0, Z_0 + Z_N)]
ROW = [max(0, min(127, round(46080 / z) - UP)) for z in range(Z_0, Z_0 + Z_N)]


def mul(a, s): p = abs(a) * abs(s); return -p if (a < 0) != (s < 0) else p


def points(k):
    """-> [(pixel in the field, row)] in the turn's step K"""
    s, c = SIN[k % 60], SIN[k % 60 + 15]; o = []
    for x, y in POINTS:
        z = (mul(y, s) + mul(x, c) + 32 >> 6) + 410 - Z_0; u = mul(x, s) - mul(y, c) + 32 >> 6      # both 2 x (127 / 128)
        p = abs(u) * RCP[z] + 256 >> 9; o.append((80 - X_0 + (p if u < 0 else -p), ROW[z]))
    return o


def marks(k, high=11):
    """-> COLS columns of 128 bytes; walls of HIGH lines, their foot where it always is"""
    d = [bytearray(128) for _ in range(COLS)]; p = [(x, y + 11 - high) for x, y in points(k)]; i = 0
    if not high: return d

    def add(x, y, v): d[x >> 1][y] = d[x >> 1][y] + (v if x & 1 else 16 * v) & 255
    for n in SHAPES:
        for j in range(n):
            (x0, y0), (x1, y1) = p[i + j], p[i + (j + 1) % n]; s = 1
            if x0 == x1:                       # upright: only the outline
                a, b = min(y0, y1), max(y0, y1)
                for y in range(a, b): add(x0, y + 3, 1); add(x0, y + 3 + high, -1)
                continue
            if x0 > x1: x0, y0, x1, y1, s = x1, y1, x0, y0, -1
            n_ = x1 - x0; q, r = divmod(abs(y1 - y0), n_); up = y1 < y0; e = n_ >> 1; y = y0
            for x in range(x0, x1):            # each column: Q rows, one more when the rest runs over; the outline's part: at least one
                m = q; e -= r
                if e < 0: e += n_; m += 1
                for t in (1, 2, 3): add(x, y + t, s)
                for t in range(max(m, 1)): w = y - t if up else y + t; add(x, w + 3, 1); add(x, w + 3 + high, -1)
                y += -m if up else m
        i += n
    return d


def shades(k, high=11):
    """-> ROWS lines of 2 x COLS shades, how far the sums went"""
    o = [[0] * (2 * COLS) for _ in range(ROWS)]; top = 0; low = 0
    for c, col in enumerate(marks(k, high)):
        l = r = 0
        for y in range(ROWS):
            v = col[y]; lo = (v & 15) - 16 * (v & 15 > 7); hi = (v - lo >> 4) & 15; hi -= 16 * (hi > 7); l += hi; r += lo; o[y][2 * c], o[y][2 * c + 1] = l & 15, r & 15; top = max(top, l, r); low = min(low, l, r)
    return o, top, low


def mode0(a, b): f = lambda p: (p & 1) << 7 | (p >> 1 & 1) << 3 | (p >> 2 & 1) << 5 | (p >> 3 & 1) << 1; return f(a) | f(b) >> 1
def picture(k, high=11): return [bytes(mode0(l[2 * c], l[2 * c + 1]) for c in range(COLS)) for l in shades(k, high)[0]]


def runs():
    """The map bytes' table: first bit | last bit x 16 | 128 if there is a gap of two or more"""
    o = []
    for v in range(256):
        b = [i for i in range(8) if v >> i & 1] or [0]; o.append(b[0] | b[-1] << 4 | (128 if any(y - x > 2 for x, y in zip(b, b[1:])) else 0))
    return bytes(o)


# ---- the scene
T_0, T_FIELD = 15957, 16105                     # it begins; the plane fills the field
T_LET = 16114                                  # the letters begin to rise
T_OUT, T_END = 17452, 17578                     # the caption goes; the end
CAP = [0x124, 0x346, 0x568]; BLUE = 0x105; CAPW = 71; UP = 0             # UP: the side the edges that go up lie on (0: left)
SHADES = [0x105, 0x226, 0x337, 0x448, 0x559, 0x66A, 0x77B, 0x88C, 0x99D, 0xAAE, 0xBBF, 0xCCF, 0xDDF, 0xEEF, 0xFFF, 0xFFF]
def ink(c): return bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15))      # red, blue; green


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/ice/ice.xz").read_bytes()))


def outline(t):
    q = dict((a, b) for a, b in data()["quad"]).get(t, []); return [(x, min(y, 254)) for x, y in q]    # (254: the Z80's line behind the last is a byte)


def spans(t, raw=False):
    """-> {line: (left, right) x 64}: the outline's edges, one way round to the right, the other to the left"""
    q = outline(t); o = {}
    for i, (x0, y0) in enumerate(q):
        x1, y1 = q[(i + 1) % len(q)]; side = y1 > y0
        if y1 == y0: continue
        if y0 > y1: x0, y0, x1, y1 = x1, y1, x0, y0
        d = abs(x1 - x0) * 64 // (y1 - y0); d = -d if x1 < x0 else d; x = x0 * 64 + 32
        for y in range(y0, y1 + 1): o.setdefault(y, [None, None])[side] = x; x += d
    if raw: return {y: v for y, v in o.items() if None not in v}
    return {y: (v[UP], v[1 - UP]) for y, v in o.items() if None not in v}


def plane(t):
    """-> {line: 80 bytes} of the plane, mode 1, pen 1"""
    o = {}
    for y, (l, r) in spans(t).items():
        l >>= 6; r >>= 6; r = l if r >> 2 < l >> 2 else r; o[y] = bytes(sum(0x80 >> i for i in range(4) if l <= 4 * c + i <= r) for c in range(80))
    return o


def caption():
    """-> 78 lines of CAPW bytes, mode 1 (from pixel 16 on)"""
    o = []
    for l in data()["caption"]:
        p = [min(range(4), key=lambda i: sum((([0, *CAP][i] >> s & 15) - (v >> s & 15)) ** 2 for s in (8, 4, 0))) for v in l]; o.append(bytes(sum((p[16 + 4 * c + i] & 1) << 7 - i | (p[16 + 4 * c + i] >> 1) << 3 - i for i in range(4)) for c in range(CAPW)))
    return o


def times():
    """-> the frames at which a picture shows: 11 (rise), 30 (a turn) x 21, 11 (sinking, the last one empty)"""
    t = data()["times"]; t = [T_LET] + t[1:-13] + t[-12:-1]; assert len(t) == 652
    # the first turn at the pace at which its pictures get ready (the original's: 10 frames each); then ever faster, until picture 79: from
    # there on the original shows one a frame, and so do we
    pace = 12.6; end = t[11] + 29 * pace; t[11:41] = [round(t[11] + i * pace) for i in range(30)]; lo, hi = 0.5, 1.0; ways = []
    for _ in range(40):
        r = (lo + hi) / 2; at = end; ways = []
        for i in range(1, 39): at += max(1, pace * r ** i); ways.append(at)
        lo, hi = (r, hi) if at + 1 < t[79] else (lo, r)
    way = [t[40]] + [round(v) for v in ways] + [t[79]]; at = way[0]
    for i, d in enumerate(sorted((b - a for a, b in zip(way, way[1:])), reverse=True)[:-1]): at += d; t[41 + i] = at
    assert all(a < b for a, b in zip(t, t[1:])), t[:90]
    return t


def main():
    (B / "ice_m.bin").write_bytes(bytes(mode0(v >> 4, v & 15) for v in range(256))); (B / "ice_r.bin").write_bytes(runs())
    db = lambda v: "".join(f"        defb  {','.join(str(x & 255) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16))
    (B / "ice_t.inc").write_text(f"ICE_Z0 equ {Z_0}\nICE_ZN equ {Z_N}\nICE_COLS equ {COLS}\nICE_ROWS equ {ROWS}\nICE_X equ {80 - X_0}\ni_pts:\n" + db([v for p in POINTS for v in p]) + "i_sin:\n" + db(SIN) + "i_rcp:\n" + db(RCP) + "i_row:\n" + db(ROW))
    q = []; at = []                             # the plane: per frame corners (+ 8, 16 .. : x's bit 8 of the first, second ..), x, y
    for t in range(15977, T_FIELD + 1):
        c = outline(t); assert len(c) <= 5; q += [len(c) | sum((x >> 8) << 3 + i for i, (x, _) in enumerate(c))] + [v & 255 for x, y in c for v in (x, y)]
    (B / "ice_q.bin").write_bytes(bytes(q)); cap = zxpack.encode(b"".join(l for l in caption())); (B / "ice_c.bin").write_bytes(cap)
    u = (ROOT / "data/ice/rise.bin").read_bytes(); pk = zxpack.encode(u); (B / "ice_u.bin").write_bytes(pk)   # (test_hwice_z80.py makes it and compares)
    n = times(); d = [b - a for a, b in zip(n, n[1:])]; one = [i for i in range(len(d)) if d[i] == 1]; a, z = one[0], one[-1] + 1; assert all(x == 1 for x in d[a:z]) and max(d) < 256 and len(n) == 652, (len(n), a, z)
    sides = [a <= b for t in range(15977, T_FIELD + 1) for a, b in spans(t, True).values()]; up = int(sum(sides) * 2 < len(sides)); assert up == UP
    out = lambda f, l: bytes(x for v in f for x in ink(sum((((v >> s & 15) * l + 4) // 8) << s for s in (8, 4, 0))))
    (B / "ice_s.inc").write_text(f"ICE_T0 equ {T_0}\nICE_TQ equ 15977\nICE_TF equ {T_FIELD}\nICE_TL equ {n[0]}\nICE_TO equ {T_OUT}\nICE_TE equ {T_END}\nICE_TURNS equ {(len(n) - 11 - 11) // 30}\nICE_CAPW equ {CAPW}\nICE_RISN equ {len(u)}\nICE_QUP equ {up}\nICE_QDN equ {1 - up}\n"
                                  + "i_dur:\n" + db(d[:a] + [0, z - a & 255, z - a >> 8] + d[z:] + [255]) + "i_inks:\n" + db(b"".join(ink(c) for c in SHADES)) + "i_fade:\n" + db(b"".join(out(CAP, l) for l in range(9))))
    print(f"  the ice's scene: plane {len(q)} bytes, caption {len(cap)}, rise {len(u)} -> {len(pk)}, {len(n)} pictures shown")
    t = [max(shades(k)[1] for k in range(16, 46)), min(shades(k)[2] for k in range(16, 46))]; assert t[0] <= 15 and t[1] >= 0, t
    print(f"  the ice: shades up to {t[0]}")


if __name__ == "__main__":
    main()
