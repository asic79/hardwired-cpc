#!/usr/bin/env python3
"""[hwcube]: Hardwired's cube that sprays the logo: the numbers for src/hw/cube.asm, and a model.
    hwcube.py           write build/cub_n.inc, cub_d.bin (before the assembly)
    hwcube.py check     the model against the Amiga's frames, if they are here
The turn: two angles, 4 degrees a frame, the second 22 steps ahead: 90 frames, 45 pictures here.
A dot a frame flies 32 frames straight from the cube to the next pixel of the logo.  The cube is
hollow: a hole shows the wall behind it.  Holes: every fifth of the original's.
data/cube/cube.xz (tools/amiga/cube_data.py): the logo's 40 lines of 20 bytes, 1335 holes u, v (0-62)."""
import functools
import lzma
import math
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hwbobs import ink  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
HOLES, POSES, STEP = 255, 45, 2
XO, YO = 52, 121                               # the box's corner in the original's picture; 97 x 88 pixels
SMALL = 300                                    # a holed face of fewer pixels goes without
CORNERS = [(x, y, z) for z in (1, -1) for x, y in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
FACES = {"+z": (0, 1, 2, 3), "-z": (4, 7, 6, 5), "+x": (0, 4, 5, 1), "-x": (3, 2, 6, 7), "+y": (0, 3, 7, 4), "-y": (1, 5, 6, 2)}
PENS = {"z": 3, "x": 1, "y": 2}                # outside; every hole is in +z: pen 3, so AND makes any wall's pen
WALLS = {"z": 1, "x": 2, "y": 0}               # inside
PAGE = 70
T_IN, T_OFF, T_END = 9211, 10809, 10814        # the first picture; none from here on; the next part
ONE, DOTS = 9281, 9357                         # the first dot leaves; the others, one a frame
FADE, F_IN, F_OUT, SHADES = 50, 9207, 10755, (0xAAA, 0xFFF, 0x777)   # so many steps; pens 1-3
LOGO = 80, 19                                  # its place in the strip (lines 8-103 of the screen)
C7 = 0x50                                      # bank 0xC7: the ring of dots, then the tables' pages: patterns, or by line
EDG, LLO, XB, KEEPN, REC, S_LO, S_X, LIST = C7, C7 + 9, C7 + 14, C7 + 15, C7 + 16, C7 + 18, C7 + 20, C7 + 22
BYTE = 0x00, 0xF0, 0x0F, 0xFF


def data():
    d = lzma.decompress((ROOT / "data/cube/cube.xz").read_bytes()); assert d[:4] == b"HWC1"
    return d[4:804], [(d[804 + 2 * i], d[805 + 2 * i]) for i in range(1335)]


@functools.lru_cache(None)
def project(p, k):
    x, y, z = p; a, b = (math.radians(4 * (k + i)) for i in (0, 22)); Y = y * math.cos(a) - z * math.sin(a); Z = y * math.sin(a) + z * math.cos(a)
    X = x * math.sin(b) + Z * math.cos(b); D = Z * math.sin(b) - x * math.cos(b) - 9600; return 256 * X / D + 100, 256 * Y / D + 165


def corners(k): return [tuple(math.floor(v - o + .5) for v, o in zip(project(tuple(1024 * c for c in p), k), (XO, YO))) for p in CORNERS]
def area(q): return -sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) / 2


def topology(P):
    """-> edges (upper, lower corner), bands [(its last corner, [(edge, pen left, pen right)])], the first line"""
    vis = {n: q for n, q in FACES.items() if area([P[i] for i in q]) > 0}; E = set()
    for q in vis.values():
        for a, b in zip(q, q[1:] + q[:1]):
            E.add((a, b) if P[a][::-1] <= P[b][::-1] else (b, a))
    edges = sorted(E); vs = sorted({v for e in edges for v in e}, key=lambda v: P[v][::-1]); bands = []; top = y = P[vs[0]][1]
    for v in vs[1:]:
        y1 = P[v][1]
        if y1 <= y:
            continue
        ym = (y + y1) / 2; act = []
        for i, (a, b) in enumerate(edges):
            (xa, ya), (xb, yb) = P[a], P[b]
            if ya <= y and yb >= y1 and yb > ya:
                act.append((xa + (xb - xa) * (ym - ya) / (yb - ya), i))
        act.sort(); bs = []; left = 0
        for k, (x, i) in enumerate(act):
            c = 0
            if k + 1 < len(act):
                xm = (x + act[k + 1][0]) / 2
                for n, q in vis.items():
                    g = [P[j] for j in q]
                    if all((b[0] - a[0]) * (ym - a[1]) - (b[1] - a[1]) * (xm - a[0]) <= 1e-9 for a, b in zip(g, g[1:] + g[:1])):
                        c = PENS[n[1]]
            bs.append((i, left, c)); left = c
        bands.append((v, bs)); y = y1
    return edges, bands, top




def buffers(): return [0xC000 + 54, 0xC000 + 1078, 54]
def pose(t): return (t + 63) % 90
def launched(t): return 0 if t < ONE else 1 if t < DOTS else min(1335, t - DOTS + 2)
def level(t): return max(0, min(FADE, t - F_IN if t < 10000 else FADE - (t - F_OUT)))
def inks(n): return [sum((b + (((c >> s & 15) - b) * n // FADE)) << s for s, b in ((8, 1), (4, 0), (0, 4))) for c in SHADES]


@functools.lru_cache(None)
def holed(k): return area([corners(k)[i] for i in FACES["+z"]]) > SMALL


# ---- the Z80's sums, bit by bit
def mu(a, c): return a * c + 128 >> 8
def muls(a, c): return -mu(-a, c) if a < 0 else mu(a, c)
def s8(v): return (v + 128 & 255) - 128


def params(k):
    """A pose's holed face: the corner, the two sides, the rest; what is seen of the wall behind (u0, u1, v0, v1 / 256), the widths beside it"""
    q = [corners(k)[i] for i in FACES["+z"]]; p = [v for j in (0, 1) for v in (q[0][j], q[1][j] - q[0][j], q[3][j] - q[0][j], q[2][j] - q[3][j] - q[1][j] + q[0][j])]
    a, b = math.radians(4 * k), math.radians(4 * (k + 22)); cam = [9600 * v for v in (-math.cos(b), math.sin(a) * math.sin(b), math.cos(a) * math.sin(b))]; w = []
    r = (1024 - cam[2]) / (-1024 - cam[2])
    for i in (0, 1):
        w += [max(0, min(255, int((1024 - (cam[i] + (s * 1024 - cam[i]) * r)) / 8))) for s in (1, -1)]
    return p, w, (w[0], 255 - w[1], w[2], 255 - w[3])


def place(p, u, v):
    """-> x, y in the box, for u, v / 256 of the face"""
    f = lambda x0, a, b, c: (x0 + muls(s8(b), u) + muls(s8(muls(s8(c), u) + a), v)) & 255
    return f(*p[:4]), f(*p[4:])


def wall(w, g, u, v):
    """-> the pen of the wall behind"""
    du, wu = (w[0] - u, g[0]) if u < w[0] else (u - w[1], g[1]) if u > w[1] else (0, 0)
    dv, wv = (w[2] - v, g[2]) if v < w[2] else (v - w[3], g[3]) if v > w[3] else (0, 0)
    return WALLS["z"] if not du and not dv else WALLS["y"] if not du else WALLS["x"] if not dv else WALLS["x" if mu(du, wv) > mu(dv, wu) else "y"]


def spots(): return [((94 + 30 * u) // 8, (94 + 30 * v) // 8) for u, v in data()[1][::5][:HOLES]]


@functools.lru_cache(None)
def holes(k):
    if not holed(k):
        return []
    p, w, g = params(k); return [(*place(p, u, v), wall(w, g, u, v)) for u, v in spots()]


@functools.lru_cache(None)
def solid(k):
    """-> 88 lines of 100 pens: the cube of angle k without holes, exactly as drawn"""
    P = corners(k); edges, bands, y = topology(P); X = []; o = [[0] * 100 for _ in range(88)]
    for a, b in edges:
        (xa, ya), (xb, yb) = P[a], P[b]; d = {}
        if yb > ya:
            r = 65535 if yb - ya == 1 else 65536 // (yb - ya); sl = (abs(xb - xa) * r >> 8) * (1 if xb >= xa else -1); v = xa * 256 + 128
            for l in range(ya, yb):
                d[l] = v >> 8 & 255; v += sl
        X.append(d)
    for v, bs in bands:
        while y < P[v][1]:
            for x in range(100):
                for i, _, c in bs:
                    if x >= X[i][y]:
                        o[y][x] = c
            y += 1
    return o


@functools.lru_cache(None)
def borders(k):
    """-> per line the bytes of the first and the last border, None without"""
    P = corners(k); edges, bands, y = topology(P); o = [None] * 88
    def x(i, l):
        (xa, ya), (xb, yb) = (P[j] for j in edges[i]); r = 65535 if yb - ya == 1 else 65536 // (yb - ya); sl = (abs(xb - xa) * r >> 8) * (1 if xb >= xa else -1)
        return (xa * 256 + 128 + (l - ya) * sl >> 8 & 255) >> 2
    for v, bs in bands:
        for y in range(y, max(y, P[v][1])):
            o[y] = x(bs[0][0], y), x(bs[-1][0], y)
        y = max(y, P[v][1])
    return o


def cube(t):
    """-> 88 lines of 100 pens, the picture that comes on at t (odd)"""
    k = pose(t); o = [list(r) for r in solid(k)]
    for x, y, c in holes(k)[:min(HOLES, (launched(t) + 4) // 5)]:
        if o[y][x] == 3 or c == 0:
            o[y][x] = c
        elif o[y][x] != c:
            o[y][x] = 0
    return o


def targets(): l = data()[0]; return [(LOGO[0] + 8 * (i % 20) + b, LOGO[1] + i // 20) for i in range(800) for b in range(8) if l[i] >> 7 - b & 1]


@functools.lru_cache(None)
def starts():
    o = []
    for i, (u, v) in enumerate(data()[1]):
        x, y = project(((31 - u) * 30, (31 - v) * 30, 1024), pose(ONE if not i else DOTS + i - 1)); o.append((math.floor(x + .5) - 20, math.floor(y + .5) - 21))
    return o


def dots(t):
    """-> the strip's lit pixels in frame t: what has landed, what flies"""
    T, S = targets(), starts(); o = set()
    for i in range(launched(t)):
        n = min(32, t - (ONE if not i else DOTS + i - 1) + 1); x, y = (256 * s + 128 + 8 * n * (e - s) >> 8 for s, e in zip(S[i], T[i]))
        if y < 96:
            o.add((x, y))
    return o


@functools.lru_cache(8)
def sprites(t):
    """-> the dots below the strip in frame t, one of the 16 sprites each: (x, line).  A dot's first frame is not shown (the
    sprites are set a frame ahead), after 16 frames its sprite is a younger dot's"""
    T, S = targets(), starts(); o = set()
    for i in range(max(0, launched(t) - 17), launched(t)):
        n = t - (ONE if not i else DOTS + i - 1) + 1; x, y = (256 * s + 128 + 8 * n * (e - s) >> 8 for s, e in zip(S[i], T[i]))
        if 2 <= n <= 17 and y >= 96:
            o.add((x, y + 8))
    return o


def check():
    import numpy as np
    R = np.load(ROOT / "cache/ref/cu.npy", mmap_mode="r"); near = every = off = 0; box = []
    for t in range(9301, 10700, 98):
        a = R[t + 4304 - 13490]; W = {(int(x), int(y)) for y, x in zip(*np.nonzero(a[21:117, 20:340] == 0xFFF))}; d = {p for p in dots(t) if p[1] < 90}; every += len(d); off += len(d - W)
        near += sum(any((x + i, y + j) in W for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in d); c = cube(t); w = a[YO:YO + 88, XO:XO + 100]
        box.append(sum(((0x104, *SHADES)[c[y][x]]) != int(w[y, x]) for y in range(88) for x in range(100)))
    print(f"  dots: {every}, {off} not at the very pixel, {every - near} more than one off; the cube's 8800 pixels: other than the original's {box}")
    return near >= every - 12


def lines(n):
    """The code for the lines of a band with n borders: colour up to a border, its byte's pattern; two borders in a byte: cp_s"""
    p = f"L{n}"; o = [f"{p}_l: ld l,e\n{p}_t: ld h,0\n ld a,(hl)\n inc h\n ld h,(hl)\n ld ixl,a\n{p}_x: add a,0\n ld l,a"]; tail = []
    for k in range(n):
        b = f"{p}b{k}"; o.append(f"{b}_d: ld d,0\n ld a,(de)\n ld c,a\n ld a,(bc)\n sub ixl\n add a,l\n dec a" + (f"\n jp p,{b}_s" if k else ""))
        o.append(f" add a,a\n add a,50\n ld ({b}_j+1),a\n{b}_c: ld a,0\n{b}_j: jr {b}_f\n{b}_f:\n dup 24\n ld (hl),a\n inc l\n edup\n{b}_p: ld b,0\n ld a,(bc)\n ld (hl),a\n{b}_b: inc l\n ld b,CP_XB")
        if k:
            tail.append(f"{b}_s: dec l\n{b}_q: ld b,0\n ld a,(bc)\n xor (hl)\n ld ({b}_m+1),a\n ld b,CP_KEEP\n ld a,(bc)\n{b}_m: and 0\n xor (hl)\n ld (hl),a\n jp {b}_b")
    o.append(f" ld a,l\n sub ixl\n{p}_y: add a,0\n add a,a\n ld ({p}_r+1),a\n xor a\n{p}_r: jr {p}_f\n{p}_f:\n dup 25\n ld (hl),a\n inc l\n edup\n inc e\n ld a,e\n{p}_e: cp 0\n jp nz,{p}_l\n jp band"); o += tail
    o.append(f"{p}_set: ld ({p}_e+1),a\n ld a,(hl)\n inc hl\n ld ({p}_x+1),a\n ld a,(hl)\n inc hl\n ld ({p}_y+1),a")
    for k in range(n):
        b = f"{p}b{k}"; o.append((f" ld a,(hl)\n inc hl\n ld ({b}_c+1),a\n" if k else "") + f" ld a,(hl)\n inc hl\n ld ({b}_d+1),a\n ld a,(hl)\n inc hl\n ld ({b}_p+1),a" + (f"\n ld ({b}_q+1),a" if k else ""))
    return "\n".join(o + [f" ld (b_sc+1),hl\n ld b,CP_XB\n jp {p}_l\n"])


def main():
    # cube.asm counts on it: a dot's first three places are below the strip
    assert all(256 * s[1] + 128 + 24 * (e[1] - s[1]) >> 8 >= 96 for s, e in zip(starts(), targets()))
    if "check" in sys.argv:
        ok = check(); print("[hwcube]", "VERIFIED" if ok else "DIVERGED"); return not ok
    logo, _ = data(); pairs = {}; recs = []; par = []; at = [0]; free = [(0xC6, 0x40 + 3 * i) for i in range(21)] + [(0xC7, LIST + 3 * i) for i in range((0x80 - LIST) // 3)] + [(0, 0xAA + 3 * i) for i in range(4)]
    assert sum(bin(v).count("1") for v in logo) == 1335
    for n in range(POSES):
        k = STEP * n; P = corners(k); edges, bands, _ = topology(P); old = corners((k - 3 * STEP) % 90); b = []; y = lambda q: (min(v for _, v in q) + 128, max(v for _, v in q) + 128)
        A, O = borders(k), borders((k - 3 * STEP) % 90); y0 = min(v for _, v in P)
        for v, bs in bands:
            w = [q for q in A[y0:P[v][1]] + O[y0:P[v][1]] if q]; y0 = max(y0, P[v][1])      # (from the first byte that changes to the last)
            b += [2 * v + 1, len(bs), min((q[0] for q in w), default=0), 24 - max((q[1] for q in w), default=24)]
            for m, (i, p, q) in enumerate(bs):
                b += ([BYTE[p]] if m else []) + [EDG + i, C7 + pairs.setdefault((p, q), len(pairs))]
        bank, page = free.pop(0) if holed(k) else (0, 0)
        if page:
            f, w, g = params(k); par.append(bytes(v & 255 for v in f) + bytes(w) + bytes(g) + bytes((bank or 0xC7, page, (0, 4, 0x40)[n % 3])))
        recs.append(bytes([v for x, l in P for v in (x, l + 128)] + [*y(P), *y(old), bank or 0xC7, page, len(b) + 1] + b + [255, len(edges)] + [v for a, e in edges for v in (2 * a, 2 * e)])); at.append(at[-1] + len(recs[-1]))
    assert len(pairs) <= 14 and max(len(r) for r in recs) < 120, (len(pairs), max(map(len, recs)))
    pens = [v for p, _ in sorted(pairs.items(), key=lambda q: q[1]) for v in (BYTE[p[0]], BYTE[p[1]])]
    parts = dict(CD_POSE=b"".join(recs), CD_PAR=b"".join(par), CD_PENS=bytes(pens), CD_SPOT=bytes(v for q in spots() for v in q), CD_FADE=b"".join(ink(c) for n in range(FADE + 1) for c in inks(n)),
                 CD_LOGO=logo, CD_DOT=bytes(v for q in starts() for v in q)); d = b""; n = {}
    for a, v in parts.items():
        n[a + "_O"] = len(d); d += v
    first = (pose(T_IN) // 2) % POSES; slo = [sum(corners(STEP * n)[a][1] != corners(STEP * n)[b][1] for a, b in topology(corners(STEP * n))[0]) for n in range(POSES)]; assert sum(slo) <= 384, sum(slo)
    n |= dict(CUB_PAGE=PAGE, BLR_PAGE=72, CUB_IN=T_IN, CUB_OFF=T_OFF, CUB_END=T_END, CUB_ONE=ONE, CUB_DOTS=DOTS, CUB_F_IN=F_IN, CUB_F_OUT=F_OUT, CUB_FADE=FADE, CUB_HOLES=HOLES, CUB_POSES=POSES,
        CUB_REC0=at[first], CUB_LEFT=POSES - first, CUB_SL0=2 * sum(slo[:first]), CUB_BUF0=first % 3, CUB_NPAR=len(par), CUB_NPAIR=len(pairs), CP_C7=C7, CP_EDG=EDG, CP_LLO=LLO, CP_XB=XB, CP_KEEP=KEEPN, CP_REC=REC, CP_SLO=S_LO, CP_SX=S_X, CUB_LX=LOGO[0], CUB_LY=LOGO[1])
    (B / "cub_n.inc").write_text("; tools/hwcube.py\n" + "".join(f"{k} equ {v}\n" for k, v in n.items())); (B / "cub_d.bin").write_bytes(d)
    (B / "cub_l.inc").write_text("; tools/hwcube.py\n" + "".join(map(lines, (2, 3, 4))))
    print(f"  the cube: {POSES} poses {len(parts['CD_POSE'])} bytes, {len(par)} with holes, {len(pairs)} pairs of pens, {sum(slo)} steps of edges; all data {len(d)} bytes")


if __name__ == "__main__":
    sys.exit(main())
