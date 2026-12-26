#!/usr/bin/env python3
"""[hwblur]: Hardwired's motion-blur vectors: the numbers for src/hw/blur.asm, and a model of its pictures.
    hwblur.py           write build/blr_n.inc, blr_l.asm (the line code), blr_d.bin
    hwblur.py check     the turning against the Amiga's own numbers, the lines' ends against the corners
Five objects, each 100 pictures (the last one until the part ends), before each a morph of 25: DOTS dots go straight
from the last shape's lines to the next one's.  A picture stays on for two, each in its own bit of mode 1's pixels.
The corners are stored for every second picture; the others are halfway between them.
data/blur/blur.xz (taken from the original's memory in FS-UAE): sine table, points, lines, first angles, steps a frame."""
import functools
import json
import lzma
import math
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import zxpack  # noqa: E402
from hwbobs import ink  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE = 72
CX, CY = 164, 110                              # the centre
T_TAKE, T0 = 10814, 11006                      # it takes over; the first picture that moves
MORPH, TURN, DOTS = 25, 100, 224               # pictures of a morph, of an object
F_OUT, FADE, T_END = 12332, 24, 12360          # the inks go; the field stays
NAMES = "box ship star fan cylinder".split()
SIZE = dict(box=.77, ship=.735, star=.86, fan=.78, cylinder=.61)   # what 25 Hz leaves (hwblurz time: 27,300 NOPs a picture)
SHADES = 0x779, 0x779, 0xEEF                   # one picture there, the other one, both
s16 = lambda v: (v + 32768 & 65535) - 32768


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/blur/blur.xz").read_bytes()))


@functools.lru_cache(None)
def shape(n):
    """-> points, lines: the original's, or fewer"""
    o = data()["objects"][n]; p, e = [tuple(q) for q in o["points"]], [tuple(q) for q in o["lines"]]
    if n == "star":
        e = [e[4 * k + i] for k in range(6) for i in (0, 3)] + e[36:]
    elif n == "fan":
        k = [*range(1, 24, 3), 23]; e = [(0, i) for i in k] + list(zip(k, k[1:]))
    elif n == "cylinder":
        p = [(round(600 * math.cos(math.pi * i / 4)), round(600 * math.sin(math.pi * i / 4)), z) for z in (950, -950) for i in range(8)]
        e = [(i + k, (i + 1) % 8 + k) for k in (0, 8) for i in range(8)] + [(i, i + 8) for i in range(8)]
    u = sorted({i for x in e for i in x}); return [p[i] for i in u], [(u.index(a), u.index(b)) for a, b in e]


def matrix(a):
    S = data()["sin"]; q = lambda x: (S[(x + 0x800 & 0x1FFE) // 2], S[(x & 0x1FFE) // 2]); r = lambda v: s16((v + 0x4000) * 2 >> 16); out = []
    for v in ((0x4000, 0, 0), (0, 0x4000, 0), (0, 0, 0x4000)):
        x, y, z = v; c, s = q(a[0]); y, z = r(c * y - s * z), r(s * y + c * z); c, s = q(a[1]); x, z = r(c * x - s * z), r(s * x + c * z)
        c, s = q(a[2]); x, y = r(c * x - s * y), r(s * x + c * y); out.append((x, y, z))
    return out


def pictures(k): return TURN if k < 4 else (T_END - T0) // 2 - 4 * (MORPH + TURN) - MORPH


@functools.lru_cache(None)
def key(k, i):
    """The corners of object k's picture 2 i, whole pixels"""
    n = NAMES[k]; o = data()["objects"][n]; m = matrix([(f + 4 * i * s) & 0x1FFF for f, s in zip(o["first"], o["step"])]); out = []
    for v in shape(n)[0]:
        x, y, z = (sum(v[a] * m[a][b] for a in range(3)) / 65536 for b in range(3)); f = 200 / (800 - z) * SIZE[n]; out.append((math.floor(CX + x * f + .5), math.floor(CY + y * f + .5)))
    return out


def corners(k, i):
    a = key(k, i // 2)
    return a if not i & 1 else [((p[0] + q[0]) >> 1, (p[1] + q[1]) >> 1) for p, q in zip(a, key(k, i // 2 + 1))]


REC = [0, 255] + [min(255, round(65536 / n) >> 8 - (n.bit_length() - 1)) for n in range(2, 256)]


def line(p, q):
    """-> the pixels in the order they are drawn: exactly the Z80's"""
    (x0, y0), (x1, y1) = (p, q) if p[1] <= q[1] else (q, p); dx, dy = abs(x1 - x0), y1 - y0; steep = dy >= dx; n, m = (dy, dx) if steep else (dx, dy)
    if not n:
        return []
    c = min(255, m * REC[n] >> n.bit_length() - 1); left = x1 < x0; par = (y0 if steep else x0) & 1; o = []; e = 128; x, y = x0, y0
    for _ in range(2 * (n + 1 + par >> 1) - par):
        o.append((x, y)); e += c; cy = e >> 8; e &= 255
        if steep: y += 1; x += (-1 if left else 1) * cy
        else: x += -1 if left else 1; y += cy
    return o


def solid(k, i):
    c = corners(k, i); return set().union(*(line(c[a], c[b]) for a, b in shape(NAMES[k])[1]))


def logo():
    d = lzma.decompress((ROOT / "data/cube/cube.xz").read_bytes()); return [(80 + 8 * (i % 20) + b, 27 + i // 20) for i in range(800) for b in range(8) if d[4 + i] >> 7 - b & 1]


@functools.lru_cache(None)
def morph(k):
    """-> [(from, to)]: the DOTS dots of the morph into object k: both shapes' pixels in the order of the lines, as the
    original's; in every 16 of them left goes to left, so that none has far to go"""
    a = sorted(logo() if not k else solid(k - 1, pictures(k - 1) - 1), key=lambda p: p[::-1]); b = sorted(solid(k, 0), key=lambda p: p[::-1]); o = []
    pick = lambda s: [s[(2 * i + 1) * len(s) // (2 * DOTS)] for i in range(DOTS)]; a, b = pick(a), pick(b)
    for g in range(0, DOTS, 16):
        o += zip(sorted(a[g:g + 16]), sorted(b[g:g + 16]))
    assert all(abs(p[j] - q[j]) < 128 for p, q in o for j in (0, 1)); return o


def share(d, j):
    """d * j / MORPH as the Z80's table has it: |d| times j / 25, added up in 8.8"""
    v = abs(d) * (j * 256 // MORPH if j < MORPH else 256) + 128 >> 8; return -v if d < 0 else v


def dots(k, j): return {(p[0] + share(q[0] - p[0], j), p[1] + share(q[1] - p[1], j)) for p, q in morph(k)}


def picture(n):
    """Picture n (0: the first that moves, on from T0 + 2 n) -> its pixels"""
    if n < 0: return set()
    k = min(4, n // (MORPH + TURN)); i = n - k * (MORPH + TURN); return dots(k, i + 1) if i < MORPH else solid(k, i - MORPH)


def count(): return (T_END - T0) // 2
def level(t): return max(0, min(FADE, FADE - (t - F_OUT)))
def inks(n): return [sum((b + (((c >> s & 15) - b) * n // FADE)) << s for s, b in ((8, 1), (4, 0), (0, 4))) for c in SHADES]


GAP = 6                                        # so many empty words are worth a second span


def spans(p):
    """What goes from screen p + 1 before picture p: the words of p - 2, p - 3 -> [(row, first, last)] (dots go one by one)"""
    w = {}
    for q in (p - 2, p - 3):
        if q == -1 or q >= 0 and (q >= 4 * (MORPH + TURN) and q - 4 * (MORPH + TURN) >= MORPH or q < 4 * (MORPH + TURN) and q % (MORPH + TURN) >= MORPH):
            for x, y in logo() if q < 0 else picture(q): w.setdefault(y - 24 >> 3, set()).add(x >> 3)
    o = []
    for r in sorted(w):
        v = sorted(w[r]); a = v[0]
        for i, b in enumerate(v):
            if i + 1 == len(v) or v[i + 1] - b > GAP:
                o.append((r, a, b))
                if i + 1 < len(v): a = v[i + 1]
    return o


W0, WN = 10, 21                                # the words that are used
SPAN = [(a, b) for a in range(W0, W0 + WN) for b in range(a, W0 + WN)]


def stream():
    o = bytearray()
    for p in range(count()):
        l = spans(p); o.append(24 + 8 * l[0][0] if l else 0); r = l[0][0] if l else 0
        for q, a, b in l:
            if q < r: o.append(253); r -= 1
            while r < q: o.append(252); r += 1
            o.append(SPAN.index((a, b))); r += 1
        if l: o.append(254)
    return bytes(o)


def code():
    """The line code (at 0xA000): a line into two screens at once, bit 0 of the pixels in screen p, bit 1 in screen p + 1.
    Two kinds (0: they are one address bit apart, patched at vf_; 1: 0xC000 and 0) x steep / flat x right / left, each 32
    pieces: x & 3, y & 7.  HL the address, A the fraction, B how many pairs of pixels, C the slope, DE 0x800"""
    o = []; at = {0: [], 1: []}
    for kind in (0, 1):
        for steep in (1, 0):
            for left in (0, 1):
                n = f"v{kind}{'fs'[steep]}{'rl'[left]}"; nx = lambda p: (p - 1 if left else p + 1) & 3; wrap = lambda p: p == (0 if left else 3); go = "dec hl" if left else "inc hl"
                for p in range(4):
                    for j in range(8):
                        par = (j if steep else p) & 1; b0, b1 = (3 - p, 7 - p) if par else (7 - p, 3 - p)
                        if kind: flip = " set 6,h\n set 7,h" if par else " res 6,h\n res 7,h"
                        else: f = f"vf{par}_{len(at[par])}"; at[par].append(f); flip = f"{f}: {'res' if par else 'set'} 6,h"
                        o.append(f"{n}{p}{j}: set {b0},(hl)\n{flip}\n set {b1},(hl)" + ("\n dec b\n ret z" if par else ""))
                        down = " set 3,h" if not j & 1 else " add hl,de" if j < 7 else " push de\n ld de,0xC850\n add hl,de\n pop de"; j1 = j + 1 & 7
                        if steep:
                            o.append(f"{down}\n add a,c\n jp c,{n}{'w' if wrap(p) else ''}{nx(p)}{j1}" + (f"\n jp {n}{p}0" if j == 7 else ""))
                        else:
                            o.append((f" {go}\n" if wrap(p) else "") + f" add a,c\n jp nc,{n}{nx(p)}{j}\n{down}\n jp {n}{nx(p)}{j1}")
                if steep:
                    o += [f"{n}w{3 if left else 0}{j}: {go}\n jp {n}{3 if left else 0}{j}" for j in range(8)]
    return "\n".join(o) + "\n", at


def main():
    if "check" in sys.argv:
        m = matrix((0x5E8, 0x1A6C, 0x7E0)); ok = [v & 65535 for r in m for v in r] == [0xB8, 0x1D4A, 0xC71A, 0xE7B7, 0x34C4, 0x1ADC, 0x3B34, 0x154B, 0xBB5]; far = n = 0; box = [255, 0, 255, 0]
        for k in range(5):
            for i in range(pictures(k)):
                c = corners(k, i)
                for a, b in shape(NAMES[k])[1]:
                    l = line(c[a], c[b]); n += 1
                    if l:
                        e = max((c[a], c[b]), key=lambda p: p[1]) if c[a][1] != c[b][1] else c[b]; far += max(abs(l[-1][0] - e[0]), abs(l[-1][1] - e[1])) > 1
        for p in range(count()):
            for x, y in picture(p): box = [min(box[0], x), max(box[1], x), min(box[2], y), max(box[3], y)]
        print(f"  the turning as in the Amiga's memory: {ok}; {n} lines, {far} end more than a pixel off their corner; x {box[:2]}, y {box[2:]}"); ok &= far * 200 <= n and box[2] >= 24 and box[3] < 200
        print("[hwblur]", "VERIFIED" if ok else "DIVERGED"); return not ok
    asm, at = code(); (B / "blr_l.asm").write_text("; tools/hwblur.py\n        org   0xA000\n" + asm)
    subprocess.run([os.environ.get("SJASMPLUS", ROOT / "tools/sjasmplus"), "--nologo", f"--raw={B / 'blr_l.bin'}", f"--sym={B / 'blr_l.sym'}", str(B / "blr_l.asm")], check=True, stdout=subprocess.DEVNULL)
    sym = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^(\w+): EQU 0x(\w+)", (B / "blr_l.sym").read_text(), re.M)}; raw = (B / "blr_l.bin").read_bytes(); assert len(raw) <= 0x1200, len(raw)
    ways = [sym[f"v{i >> 7}{'sf'[i >> 6 & 1]}{'rl'[i >> 5 & 1]}{i >> 3 & 3}{i & 7}"] for i in range(256)]; (B / "blr_c.bin").write_bytes(bytes(v & 255 for v in ways) + bytes(v >> 8 for v in ways))
    q = [i * i // 4 for i in range(512)]; (B / "blr_q.bin").write_bytes(bytes(v & 255 for v in q) + bytes(v >> 8 for v in q)); (B / "blr_r.bin").write_bytes(bytes(REC)); z = zxpack.encode(raw); (B / "blr_l.zx").write_bytes(z)
    o = []                             # the way to the second screen: SET, back: RES
    for par, reg in ((0, "d"), (1, "e")): o += [f" ld a,{reg}"] + [f" ld ({sym[f] + 1}),a" for f in at[par]]
    (B / "blr_f.inc").write_text("\n".join(o) + "\n")
    rec = b""; keys = b""; dot = b""; objs = []
    for k, nm in enumerate(NAMES):
        p, e = shape(nm); n = pictures(k) // 2 + 1; objs.append((len(p), len(e), len(rec), len(keys))); rec += bytes(2 * v for q in e for v in q); keys += bytes(v for i in range(n) for q in key(k, i) for v in q)
        m = morph(k); h = DOTS // 2; m = [((0, 0), (0, 0))] * (128 - h) + m[:h] + [((0, 0), (0, 0))] * (128 - h) + m[h:]; dot += b"".join(bytes(f(p, q) & 255 for p, q in m) for f in (lambda p, q: p[0], lambda p, q: q[0] - p[0], lambda p, q: p[1], lambda p, q: q[1] - p[1]))
    (B / "blr_k.bin").write_bytes(keys); sp = bytes(2 * b + 2 for _, b in SPAN); wip = stream(); page = (dot + sp.ljust(256, b"\0") + bytes(a - b - 1 & 255 for a, b in SPAN).ljust(256, b"\0") + wip); assert len(page) <= 16384, len(page); (B / "blr_d.bin").write_bytes(page); (B / "blr_m.inc").write_text("        defb  " + ",".join(str(max(abs(q[i] - p[i]) for p, q in morph(k) for i in (0, 1)) + 1) for k in range(5)) + "\n"); db = lambda b: "".join("        defb  " + ",".join(map(str, b[i:i + 16])) + "\n" for i in range(0, len(b), 16))
    (B / "blr_t.inc").write_text("v_share:\n" + db([(j * 256 // MORPH if j < MORPH else 256) & 255 for j in range(1, MORPH + 1)]) + "BLR_REC:\n" + "".join(f"        defb  {2 * a},{b}\n        defw  blr_ln + {c},BLR_KEY + {d}\n        defs  4,0\n" for a, b, c, d in objs)
        + "blr_ln:\n" + db(rec) + "v_ink:\n" + db(b"".join(ink(c) for n in range(FADE + 1) for c in inks(n))))
    white = ink(0xEEF); (B / "blr_n.inc").write_text("".join(f"{a:9}equ   {b}\n" for a, b in dict(BLR_PAGE=PAGE, BLR_N=count(), BLR_DOTS=DOTS, BLR_M=MORPH, BLR_T=TURN, BLR_T0=T0, BLR_OUT=F_OUT, BLR_FADE=FADE, BLR_DOT=0xC000, BLR_SPA=0xC000 + len(dot), BLR_WIP=0xC200 + len(dot), BLR_LOG0=white[0], BLR_LOG1=white[1], C_LOWB=0x9B30).items()))
    print("  objects (corners, lines):", [(a, b) for a, b, *_ in objs], "lines", len(rec), "corners", len(keys), "dots", len(dot), "line code", len(raw), "->", len(z), "wiping", len(wip), "bytes; pictures", count())
    return False


if __name__ == "__main__":
    sys.exit(main())
