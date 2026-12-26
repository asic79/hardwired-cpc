#!/usr/bin/env python3
"""[hwstars]: Hardwired's stars: the numbers for src/hw/stars.asm, and a model of its pictures.
    hwstars.py check     the model against the original's formulas, and how much a picture has to draw
A  50 stars, each at its own depth, go sideways, 50 Hz; B from T_TURN on the camera turns and moves back, 25 Hz: they are in a
   box; C after a white flash 177 others, three shades, 25 Hz, that fade from below: a step darker every 32 lines, a line higher a frame.
C: x * r >> 8, r = 262144 / (z + 10) from z = 1024 on, else a quarter of it and x * r >> 6 (its own table of squares); coordinates of 8 bits.
A star's x is one of 45 places (180 apart, one on a frame), its y and z one of 32 each: a turned picture's coordinates are
sums of three table entries, the tables made by adding.  Then a reciprocal in ranges (RN / 2^k) and two 8 x 8 bit products.
The box's edges are stored: cut to the screen, at line 200 (another part of the RAM), hidden ones left out.
data/stars/stars.xz (taken from the original's memory in FS-UAE): points, the camera's angles and distance frame by frame."""
import functools
import json
import lzma
import os
import pathlib
import re
import subprocess
import sys

import hwvalley
import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE = 74
A2T = 1 - 4304                                 # the original's frame -> ours
T_IN, T_TURN, T_BOX = 12386, 12663, 12808      # the first star; the camera moves; the box's last frame
T_C, T_BAND, T_CE = 12814, 12966, hwvalley.T_BALLS  # the flash and the third field; it fades from below, the valley comes up; the balls' part
U, RN = 20, 20 * 512                           # a product's unit; the reciprocal's largest range
PLACES, LEVELS = 45, 32
SHADES = 0xAAC, 0x779, 0x446; BAND0 = 13212     # near, middle, far; frame BAND0: the first band begins at line 0
s16 = lambda v: (v + 32768 & 65535) - 32768


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/stars/stars.xz").read_bytes()))


def cam(t):
    """-> angles, distance in frame t"""
    i = t - A2T - data()["cam0"]; return data()["cams"][max(0, min(i, len(data()["cams"]) - 1))]


@functools.lru_cache(None)
def turn(a):
    """-> rows for X, Y, Z: what x, y, z add"""
    S, C = data()["sin"], data()["cos"]; (s0, c0), (s1, c1), (s2, c2) = ((S[q // 2] / 32768, C[q // 2] / 32768) for q in a)
    return ((c0 * s1 + s0 * s2 * c1, -s0 * s1 + c0 * s2 * c1, c2 * c1), (s0 * c2, c0 * c2, -s2), (s0 * s2 * s1 - c0 * c1, c0 * s2 * s1 + s0 * c1, c2 * s1))


@functools.lru_cache(None)
def levels(axis):
    """-> the 50 stars' levels, the lowest, a step"""
    v = [p[axis] for p in data()["points"]]; a = min(v); q = (max(v) - a) / (LEVELS - 1); return [round((x - a) / q) for x in v], a, q


def place(i, t): return ((data()["points"][i][0] + 4100) // 180 - (t - A2T - data()["at"])) % PLACES


@functools.lru_cache(4)
def tables(t):
    """Picture of frame t: for X, Y (of 128 / U) and the distance (of 2): start, steps of a place, a level of y, of z -> the sums' tables"""
    a, dist = cam(t); m = turn(tuple(a)); _, y0, yq = levels(1); _, z0, zq = levels(2); o = []
    for r, k, c in ((0, 128 / U, 0), (1, 128 / U, 0), (2, -2, 2 * dist)):
        st = round(c + k * (m[r][0] * -4100 + m[r][1] * y0 + m[r][2] * z0)); o.append((st, round(k * m[r][0] * 180), round(k * m[r][1] * yq), round(k * m[r][2] * zq)))
    return o


def recip(i):
    """Distance i * 32 .. -> 8 bits, k: a product is to go k places down after its low byte (-1: one up)"""
    T = i * 32 + 16; k = 2; N = RN
    while N > T and k > -2: N /= 2; k -= 1
    return min(255, round(N * 256 / T)), k


def scale(v, r, k):
    n = abs(v); u = min(255, 2 * n + 128 >> 8); p = u * r; q = p + (0x80 << k if k >= 0 else 0x40 if k == -1 else 0x20) >> 8 + k; return -q if v < 0 else q


def star(i, t):
    """-> x, y of star i in the turning picture of frame t"""
    p = place(i, t); T = tables(t); X, Y, D = (s16(a + p * b + levels(1)[0][i] * c + levels(2)[0][i] * d) for a, b, c, d in T)
    if D < 1024: return None
    r, k = recip(D >> 6); return 160 - scale(s16(X), r, k), 110 - scale(s16(Y), r, k)


def exact(p, t):
    a, dist = cam(t); m = turn(tuple(a)); X, Y, Z = (sum(m[r][j] * p[j] for j in range(3)) for r in range(3)); return 160 - X * 128 / (dist - Z), 110 - Y * 128 / (dist - Z)


@functools.lru_cache(None)
def slide(i):
    """Star i of part A -> its line, x at place 0 (of 64), a step (of 64), all whole numbers"""
    _, y0, yq = levels(1); _, z0, zq = levels(2); y, z = y0 + yq * levels(1)[0][i], z0 + zq * levels(2)[0][i]; (x, l), (x1, _) = exact((-4100, y, z), T_IN), exact((-3920, y, z), T_IN); return int(l + .5), round(64 * x), round(64 * (x1 - x))


def side(i, t): l, x, d = slide(i); return (x + d * place(i, t) + 32) >> 6, l


def stars(t): return {q for i in range(50) if (q := side(i, t) if t < T_TURN else star(i, t)) and 0 <= q[0] < 320 and 0 <= q[1] < 256}


def edges(t):
    """The box in frame t -> its visible edges, cut to the screen and at line 200: [(x0, y0, x1, y1)], from top to bottom"""
    q = [exact(p, t) for p in data()["box"]]; e = set(); o = []
    for f in data()["faces"]:
        (a, b), (c, d), (g, h) = q[f[0]], q[f[1]], q[f[2]]
        if (b - d) * (c - g) >= (d - h) * (a - c): e |= {tuple(sorted(p)) for p in zip(f, f[1:])}
    for i, j in sorted(e):
        (x0, y0), (x1, y1) = sorted((q[i], q[j]), key=lambda p: p[1]); u, v = 0., 1.
        for d, lo, hi, s in ((x1 - x0, 0, 319, x0), (y1 - y0, 0, 255, y0)):
            if abs(d) < 1e-9:
                if not lo <= s <= hi: u, v = 1., 0.
            else: l, r = sorted(((lo - s) / d, (hi - s) / d)); u, v = max(u, l), min(v, r)
        if u >= v: continue
        cut = [u, v]
        if y0 + u * (y1 - y0) < 199.5 < y0 + v * (y1 - y0): w = (199.5 - y0) / (y1 - y0); cut = [u, w, None, w, v]
        for a, b in ([(cut[0], cut[1])] if len(cut) == 2 else [(cut[0], cut[1]), (cut[3], cut[4])]):
            at = lambda w, up: (max(0, min(319, round(x0 + w * (x1 - x0)))), (199 if up else 200) if len(cut) > 2 and w == cut[1] else max(0, min(255, round(y0 + w * (y1 - y0)))))
            o.append((*at(a, 0), *at(b, 1)))
    return o


def run(l):
    """A line as the code draws it -> its pixels, its record: address, way, pixel pairs, slope"""
    x0, y0, x1, y1 = l; dx, dy = abs(x1 - x0), y1 - y0; steep = dy >= dx
    if not steep and x1 < x0 and dy == 0: x0, x1 = x1, x0
    left = x1 < x0; n = max(dx, dy); c = min(255, round(256 * min(dx, dy) / n)) if n else 0; o = []; end = 199 if y0 < 200 else 255; f, x, y = 128, x0, y0
    for _ in range(n + 2):
        o.append((x, y)); f += c; s = f >> 8; f &= 255; d = -1 if left else 1
        if steep: y += 1; x += d * s
        else: x += d; y += s
    odd = lambda p: (p[1] if steep else p[0]) & 1
    n += 1
    if not odd(o[n - 1]): n += 1 if 0 <= o[n][0] < 320 and o[n][1] <= end else -1
    while n and not (0 <= o[n - 1][0] < 320 and o[n - 1][1] <= end): n -= 2
    if n <= 0: return [], None
    a = (y0 >> 3) * 80 + (y0 & 7) * 2048 + (x0 >> 2) if y0 < 200 else 0x40F0 + (y0 - 200 >> 3) * 80 + (y0 & 7) * 2048 + (x0 >> 2)
    return o[:n], (a, steep << 6 | left << 5 | (x0 & 3) << 3 | y0 & 7, sum(map(odd, o[:n])), c)


@functools.lru_cache(4)
def box(t): return [r for l in edges(t) if (r := run(l))[0]]


@functools.lru_cache(None)
def moves():
    """C: frame of ours -> what is added to y, z"""
    y = z = 0; vy, v, n = 5, 120, 100; o = {}
    for t in range(T_C, T_CE + 2):
        y -= vy; z -= v >> 1; o[t] = y, z; n -= 1
        if n <= 0 and v: v -= 1; vy = max(-2, vy - 1)
    return o


SQ = [n * n + 512 >> 10 for n in range(512)]
REC = [min(255, max(128, round(262144 / (8 * i + 14)))) if i >= 128 else 0 if i < 31 else min(255, round(65536 / (8 * i + 14))) for i in range(256)]
shade = lambda i: 0 if i < 128 else 1 if i < 212 else 2
FINE = [n * n + 128 >> 8 for n in range(512)]          # the near ones' products; the cart has the low bytes
# near: how far in y (/ 2) a star may be to be seen, in x twice that
LIMN = [min((b for b in range(1, 129) if FINE[b + REC[i]] - FINE[abs(b - REC[i])] > 126), default=128) if REC[i] else 0 for i in range(128)]


def cstar(i, t):
    """-> x, y, shade of star i of C"""
    x, y, z = data()["field"][i]; Y, Z = moves()[t]; z = (z >> 3) + (Z >> 3) & 255; v = (y >> 1) + (Y >> 1) & 255; v -= 128; x = (x & 511) - 256; r = REC[z]; u = min(255, abs(x)); near = z < 128
    if not r: return None
    if near and (t < T_C + 4 or abs(v) >= LIMN[z] or u >> 1 >= LIMN[z]): return None
    q_ = FINE if near else SQ; p = lambda a: q_[a + r] - q_[abs(a - r)]
    q, w = p(abs(v)), p(u)
    if q >= 128 or w >= (161 if x < 0 else 160): return None
    return 159 + (w if x < 0 else -w), 129 + (q if v < 0 else -q), shade(z)


def cpicture(t):
    """-> {(address of 4 pixels, line): byte}: a star writes the whole byte, in the code's order"""
    o = {}
    for i in order():
        if (q := cstar(i, t)) and (q[1] < 200 or t < hwvalley.T_LOW): o[q[0] >> 2, q[1]] = (0x80, 0x08, 0x88)[q[2]] >> (q[0] & 3)
    return o


def order(): return sorted(range(177), key=lambda i: (data()["field"][i][0] & 511) < 256)


def picture(t): return stars(t) | ({p for o, _ in box(t) for p in o} if t >= T_TURN else set())


def code():
    """The lines' code: draw (one bit of a pixel) / wipe (bytes) x steep / flat x right / left, 32 pieces each: x & 3, y & 7.
    HL the address, A the fraction, B pairs of pixels, C the slope, DE 0x800"""
    o = []
    for wipe in (0, 1):
        if wipe: o.append(" align 256")        # (C's tables are laid over the drawing half)
        for steep in (1, 0):
            for left in (0, 1):
                n = f"v{wipe}{'fs'[steep]}{'rl'[left]}"; nx = lambda p: (p - 1 if left else p + 1) & 3; wrap = lambda p: p == (0 if left else 3); go = "dec hl" if left else "inc hl"
                for p in range(4):
                    for j in range(8):
                        par = (j if steep else p) & 1; put = " ld (hl),e" if wipe else f" set {7 - p},(hl)"; late = wipe and not steep and not par
                        o.append(f"{n}{p}{j}:" + ("" if late else put) + ("\n dec b\n ret z" if par else ""))
                        down = " set 3,h" if not j & 1 else " add hl,de" if j < 7 else " push de\n ld de,0xC850\n add hl,de\n pop de"; j1 = j + 1 & 7
                        if steep: o.append(f"{down}\n add a,c\n jp c,{n}{'w' if wrap(p) else ''}{nx(p)}{j1}" + (f"\n jp {n}{p}0" if j == 7 else ""))
                        else:
                            # (the byte is left, or the line: then a wiped one is written)
                            w = f"{put}\n" if late else ""; g = f" {go}\n" if wrap(p) else ""
                            o.append((w if wrap(p) else "") + f" add a,c\n jp nc,{n}{'h' if wrap(p) else ''}{nx(p)}{j}\n" + ("" if wrap(p) else w) + f"{g}{down}\n jp {n}{nx(p)}{j1}")
                if steep: o += [f"{n}w{3 if left else 0}{j}: {go}\n jp {n}{3 if left else 0}{j}" for j in range(8)]
                else: o += [f"{n}h{3 if left else 0}{j}: {go}\n jp {n}{3 if left else 0}{j}" for j in range(8)]
    return "\n".join(o) + "\n"


def build():
    (B / "sta_l.asm").write_text("; tools/hwstars.py\n        org   0xA300\n" + code())
    subprocess.run([os.environ.get("SJASMPLUS", ROOT / "tools/sjasmplus"), "--nologo", f"--raw={B / 'sta_l.bin'}", f"--sym={B / 'sta_l.sym'}", str(B / "sta_l.asm")], check=True, stdout=subprocess.DEVNULL)
    sym = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^(\w+): EQU 0x(\w+)", (B / "sta_l.sym").read_text(), re.M)}; raw = (B / "sta_l.bin").read_bytes(); assert len(raw) <= 0xC00 and sym["v1sr00"] == 0xA900, len(raw)
    lohi = lambda v: bytes(x & 255 for x in v) + bytes(x >> 8 & 255 for x in v); hilo = lambda v: bytes(x >> 8 for x in v) + bytes(x & 255 for x in v); w16 = lambda *v: b"".join((x & 65535).to_bytes(2, "little") for x in v); put = lambda f, b: (B / f).write_bytes(b)
    put("sta_w.bin", lohi([sym[f"v{i >> 7}{'fs'[i >> 6 & 1]}{'rl'[i >> 5 & 1]}{i >> 3 & 3}{i & 7}"] for i in range(256)])); put("sta_l.zx", zxpack.encode(raw))
    adr = [[(y >> 3) * 80 + (y & 7) * 2048 + b if y < 200 else c + (y - 200 >> 3) * 80 + (y & 7) * 2048 for y in range(256)] for b, c in ((0, 0x40F0), (0xC000, 0x4320))]
    put("sta_1.zx", zxpack.encode(hilo(adr[0]) + bytes(x >> 2 for x in range(256)) + bytes(0x80 >> (x & 3) for x in range(256)))); sq = [i * i // 4 for i in range(512)]
    # DOWN's ways in: k = -2, -1, 0, 2, 1
    way = {-2: 0, -1: 6, 0: 12, 2: 22, 1: 31}; rec = [recip(max(i, 1)) for i in range(512)]
    put("sta_2.zx", zxpack.encode(bytes(x & 255 for x in sq) + bytes(r for r, _ in rec) + bytes(x >> 8 for x in sq) + bytes(way[k] for _, k in rec)))
    put("sta_b.zx", zxpack.encode(hilo(adr[1])))
    a = b""
    for i in range(50):
        l, x, d = slide(i); p = place(i, T_IN - 1); a += w16(x + 32 + d * p, -d) + bytes([p + 1]) + w16(x + 32 + d * (PLACES - 1)) + bytes([l])
        for t in range(T_IN, T_TURN): u = x + 32 + d * place(i, t) & 65535; assert (u < 0x5000) == (0 <= side(i, t)[0] < 320), (i, t, side(i, t))
    put("sta_a.bin", a); put("sta_b.bin", b"".join(bytes([8 + 2 * place(i, T_TURN - 2), 106 + 2 * levels(1)[0][i], 178 + 2 * levels(2)[0][i]]) for i in range(50)))
    cof = b""; bx = b""; pics = range(T_TURN, T_BOX + 1, 2)
    for t in pics:
        for st, x, y, z in tables(t): cof += w16(st + (PLACES - 1) * x, -x, (LEVELS - 1) * y, -y, (LEVELS - 1) * z, -z)
        r = [q for _, q in box(t)]; assert 0 < len(r) <= 10; bx += bytes([len(r)]) + b"".join(w16(q[0]) + bytes(q[1:]) for q in r)
    put("sta_c.bin", cof); put("sta_x.bin", bx)
    g = lambda c: (c >> 4 & 15) << 8 | (c >> 8) << 4 | c & 15
    (B / "sta_t.inc").write_text("x_inks:\n" + "".join(f"        defw  {t},{g(f)},{','.join(str(g(c)) for c in s)}\n" for t, f, s in inks()) + "        defw  0xFFFF\n")
    (B / "sta_n.inc").write_text("".join(f"{a:9}equ   {b}\n" for a, b in dict(STA_PAGE=PAGE, STA_N=50, STA_P=PLACES, STA_B=(T_BOX + 2 - T_TURN) // 2, STA_SC=(T_TURN - T_IN ^ 1) & 1, STA_IN=T_IN, STA_TURN=T_TURN, STA_END=T_BOX + 1, STA_CX=160, STA_CY=110, STA_BG=g(0x104)).items()))
    f = data()["field"]; put("sta_f.bin", b"".join(bytes([f[i][2] >> 3 & 255, (f[i][1] >> 1) + 128 & 255, min(255, abs((f[i][0] & 511) - 256)), 0]) for i in order())); pos = sum((f[i][0] & 511) >= 256 for i in range(177))
    put("sta_s.zx", zxpack.encode(bytes(SQ))); put("sta_z.zx", zxpack.encode(bytes(REC) + bytes(0 if i < 128 else (0xF0, 0x0F, 0xFF)[shade(i)] for i in range(256))))
    put("sta_f3.bin", bytes(v & 255 for v in FINE) + bytes(LIMN))
    for n, sg in (("p", -1), ("n", 1)): x = [max(0, min(319, 159 + sg * i)) for i in range(256)]; put(f"sta_{n}.zx", zxpack.encode(bytes(v >> 2 for v in x) + bytes(0x88 >> (v & 3) for v in x)))
    most = max(len(cpicture(t)) for t in range(T_C, T_CE, 2)); (B / "sta_n.inc").open("a").write(f"STA_POS  equ   {pos}\nSTA_NEG  equ   {177 - pos}\nSTA_C    equ   {T_C}\nSTA_CE   equ   {T_CE}\nSTA_BAND equ   {T_BAND + 4}\nSTA_BY   equ   {BAND0}\nSTA_SD   equ   {(T_TURN - T_IN + len(pics) ^ 1) & 1}\n"); assert most + 10 < 164
    dim = lambda c, k: sum(max(0, (c >> b & 15) - k) << b for b in (8, 4, 0)); put("sta_d.bin", b"".join(w16(*(g(dim(c, k)) for c in SHADES)) for k in range(16)))
    print("  the third field:", pos, "+", 177 - pos, "stars,", most, "at most on screen"); print("  line code", len(raw), "->", (B / "sta_l.zx").stat().st_size, "tables", (B / "sta_1.zx").stat().st_size, (B / "sta_2.zx").stat().st_size, "turning", len(cof), "box", len(bx), "pictures", len(pics))


def inks():
    """-> (frame, the field, the stars' three inks), 0x0RGB: as in the recording"""
    A = A2T - 1; A0 = T_IN + 2 - A  # (the stars come 14 frames later than the original's: the tables)
    f = {16682: 0x103, 16694: 0x002, 16706: 0x001, 16718: 0x000}; s = {A0 + 4 * i: c for i, c in enumerate((0x215, 0x326, 0x437, 0x548, 0x659, 0x76A, 0x87B, 0x98C, 0xA9D, 0xBAE, 0xCBF, 0xDCF, 0xEDF, 0xFEF, 0xFFF))} | {17114: 0xDDD, 17115: 0xBBB, 17116: 0x999, 17117: 0}
    a, b, o = 0x104, 0x104, []
    for t in sorted(set(f) | set(s)): a, b = f.get(t, a), s.get(t, b); o.append((t + A, a, (b,) * 3))
    return o + [(T_C + i, 0x111 * (15 - i), SHADES) for i in range(16)]


def main():
    if "check" not in sys.argv: return build()
    err = []; far = 0; P = data()["points"]; big = 0; n = []
    for t in range(T_IN, T_BOX, 2):
        for i in range(50):
            x = -4100 + 180 * place(i, t); e = exact((x, *P[i][1:]), t); g = side(i, t) if t < T_TURN else star(i, t)
            if g and 0 <= e[0] < 320 and 0 <= e[1] < 256: err.append(max(abs(e[0] - g[0]), abs(e[1] - g[1])))
        if t >= T_TURN:
            big = max(big, max(abs(sum(turn(tuple(cam(t)[0]))[r][j] * w[j] for j in range(3))) for i in range(50) for w in [(-4100 + 180 * place(i, t), *P[i][1:])] for r in (0, 1)))
            l = edges(t); n.append((sum(max(abs(a - c), abs(b - d)) + 1 for a, b, c, d in l), len(l)))
    err.sort(); print(f"  a star is {sum(err) / len(err):.2f} pixels off the original's, one in a hundred more than {err[-len(err) // 100]:.1f}, the worst {err[-1]:.1f}; the largest coordinate {big:.0f} of {U * 255}")
    e3 = []; seen = 0
    for t in range(T_C, T_CE, 2):
        Y, Z = moves()[t]
        for i, (x, y, z) in enumerate(data()["field"]):
            z = z + Z & 2047; r = 262144 // (z + 10); a = 159 - (((x & 511) - 256) * r >> 8); b = 129 - (((y + Y & 511) - 256) * r >> 9); q = cstar(i, t); on = 0 <= a < 320 and 0 <= b < 256; seen += on
            if on and q: e3.append(max(abs(a - q[0]), abs(b - q[1])))
    e3.sort(); print(f"  the third field: {len(e3)} of the original's {seen} places, {sum(e3) / len(e3):.2f} pixels off, one in a hundred more than {e3[-len(e3) // 100]}, the worst {e3[-1]}")
    print(f"  the box: {len(n)} pictures, {sum(a for a, _ in n) // len(n)} pixels, {max(a for a, _ in n)} at most, {sum(b for _, b in n)} lines, {max(b for _, b in n)} at most")
    ok = len(e3) > .95 * seen and e3[-len(e3) // 100] < 6 and err[-len(err) // 100] < 6 and big < U * 255; print("[hwstars]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
