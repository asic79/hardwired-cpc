#!/usr/bin/env python3
"""[hwtwist]: Hardwired's twist scroller: the statue's sprites, the ribbons' lines and
tables for src/hw/twist.asm, and a model.
    hwtwist.py          write build/twi_n.inc, twi_d.bin (before the assembly)
    hwtwist.py check    the assembled player in a Z80 emulator against the model: the address it gives
                        each of the 200 lines, every frame, and that a line takes 64 NOPs
Nothing is drawn: in the original's rule (tools/amiga/twist_data.py) all that a line shows
follows from its phase, the sum of two sines, and the letters' row there.  So each different
line is in RAM once, 80 bytes with the black at both ends shared between neighbours, and the
Plus's split screen gives every line of the field its own address.  The statue is 16 hardware
sprites, pixels 2 x 4, so it is in front of the ribbons, not behind them as the original's;
but only every other pixel of it, and in every other frame the sprites are a pixel to the right,
where the gaps were: half transparent."""
import functools
import itertools
import lzma
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hwtorus  # noqa: E402
import zxpack  # noqa: E402
from hwtoilet import mode0, plus  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE_D, CODE = 71, 0x700                  # the cart page, first the program
BG = 0x104
GAP, FULL, PLAIN, PH = 8, 1, 9, 22        # patterns: none, the whole width; the plain ribbon's tables
X = dict(L=28, R=70, S=52)                # the ribbons' first pixel at phase 0: left, right, the plain one
T0, T1, T2, T3 = 6540, 7512, 8178, 8286   # the first picture, the first plain ribbon's, it turns round, the end
FADE_IN, FADE_OUT = 6508, 8247            # level 0; 32 frames (the statue is there before the ribbons: it hides them)
STRIDE, FIRST, WIDTH = 66, 14, 52         # a line's bytes that are not black; so far apart in a block of 2 KB
LEAVE = 7460, 7949, 8276                  # the captions go
CAP_TIME = 4000                           # NOPs a frame for the captions
PAD = 102                                 # rows before the text's first


@functools.lru_cache(None)
def data():
    d = lzma.open(ROOT / "data/twist/twist.xz").read(); assert d[:4] == b"HWS1"; p = 4; r = {}
    r["statue"] = struct.unpack_from("<64000H", d, p); p += 128000; r["sine"] = struct.unpack_from("<512H", d, p); p += 1024
    r["strip"] = d[p:p + 8 * 719 * 32]; p += 8 * 719 * 32; r["col"] = struct.unpack_from("<2876H", d, p); p += 5752
    r["rows"] = d[p:p + 3680]; p += 3680; n, = struct.unpack_from("<H", d, p); p += 2; r["cap"] = []
    for _ in range(n):
        t, y, x, w = struct.unpack_from("<HBBB", d, p); p += 5; r["cap"].append((t, y, x, w, d[p:p + 36 * w])); p += 36 * w
    assert p == len(d); r["cap"] = leave(numbers(settle(r["cap"]))); return r


def leave(cap):
    """The original pushes a caption out downwards, a row every 4th frame.  Written letter by letter that is text nobody
    can read: here its rows go one after the other, each at once and nothing is written"""
    for s in LEAVE:
        rows = {}
        for t, y, x, w, px in cap:
            if t < s:
                r = rows.setdefault(y, [[0] * 320 for _ in range(9)])
                for i in range(9):
                    r[i][4 * x:4 * (x + w)] = px[4 * w * i:4 * w * (i + 1)]
        new = []
        for y, r in sorted(rows.items()):
            lit = [i // 4 for q in r for i in range(320) if q[i]]
            if lit:
                w = (max(lit) - min(lit) + 8) // 8 * 8; x = min(min(lit), 80 - w); assert w >= 32
                new.append((s + 4 * len(new), y, x, w, bytes(36 * w)))
        cap = sorted([e for e in cap if not s <= e[0] < s + 9] + new, key=lambda e: e[0])
    return cap


def settle(cap, at=6479, end=6480):
    """The original's first caption is typed a pixel too far right and a line too low (its last line is not even in our cells)
    and is put in its place at once, at `at`.  Ours would take 8 frames for that: it is typed in its place"""
    old, new, fin = {}, {}, {}; out = []
    row = lambda c, y: c.setdefault(y, [[0] * 324 for _ in range(9)])
    def put(c, e):
        for i in range(9):
            row(c, e[1])[i][4 * e[2]:4 * (e[2] + e[3])] = e[4][4 * e[3] * i:4 * e[3] * (i + 1)]
    for e in cap:
        if e[0] <= end:
            put(fin, e)
    for e in [e for e in cap if e[0] < at]:
        t, y, x, w, _ = e; put(old, e); r = [q[1:] + [0] for q in row(old, y)[1:]]; last = []
        for a in range(324):                          # the last line: of what is there, white where the letter is
            near = [q[b] for q in r for b in range(max(0, a - 2), min(324, a + 3)) if q[b]]; last.append(0 if not near else 3 if min(near) == 3 and row(fin, y)[8][a] else row(fin, y)[8][a])
        r.append(last)
        if any(q[4 * x - 1] != b[4 * x - 1] for q, b in zip(r, row(new, y))):
            x -= 1; w += 1                            # (a letter's first pixel is in the byte before now)
        e = t, y, x, w, bytes(v for q in r for v in q[4 * x:4 * (x + w)]); put(new, e); out.append(e)
    for y in sorted(fin):
        d = [i // 4 for a, b in zip(fin[y], row(new, y)) for i in range(320) if a[i] != b[i]]
        if d:
            x, w = min(d), max(d) - min(d) + 1; e = end, y, x, w, bytes(v for q in fin[y] for v in q[4 * x:4 * (x + w)]); out.append(e)
    return out + [e for e in cap if e[0] > end]


def numbers(cap):
    """The torus' first line is "2880 X 5 (14400)": ours has our numbers, made of the same letters (a 6 of the 5 and
    the 8, a 7 of the T); typed as the original does, a letter every second frame, white before it is grey"""
    y0, a, b = 220, 7960, 7996; old = [e for e in cap if e[1] == y0 and a < e[0] < b]; img = [[0] * 320 for _ in range(9)]
    def put(img, e):
        for r in range(9):
            img[r][4 * e[2]:4 * (e[2] + e[3])] = e[4][4 * r * e[3]:4 * (r + 1) * e[3]]
    for e in old:
        put(img, e)
    at = lambda k: 8 + 19 * k; get = lambda img, k: [r[at(k):at(k) + 19] for r in img]
    f = {c: get(img, k) for k, c in enumerate("2880 X 5 (14400)")}; title = [[0] * 320 for _ in range(9)]
    for e in cap:
        if e[0] < 6500 and e[1] == cap[0][1]:
            put(title, e)
    f["6"] = f["5"][:6] + f["8"][6:]; f["7"] = get(title, 4)
    ev = []; now = [[0] * 320 for _ in range(9)]
    for k in range(len(hwtorus.TEXT) + 1):
        new = [[0] * 320 for _ in range(9)]
        for i, c in enumerate(hwtorus.TEXT[:k + 1]):
            for r in range(9):
                new[r][at(i):at(i) + 19] = [3 if v and i == k else v for v in f[c][r]]
        x = [i // 4 for r in range(9) for i in range(320) if new[r][i] != now[r][i]]
        if x:
            u, v = min(x), max(x) + 1; ev.append((7965 + 2 * k, y0, u, v - u, bytes(q for r in new for q in r[4 * u:4 * v])))
        now = new
    return sorted([e for e in cap if e not in old] + ev, key=lambda e: e[0])


def rgb(c): return c >> 8, c >> 4 & 15, c & 15
def dist(a, b): return 3 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 2 * (a[2] - b[2]) ** 2


def means(n, start):
    """k-means over {colour: how often}, the first of `start` stays"""
    c = list(start)
    for _ in range(25):
        s = [[0] * 4 for _ in c]
        for v, m in n.items():
            q = s[min(range(len(c)), key=lambda i: dist(c[i], v))]
            for i in range(3):
                q[i] += m * v[i]
            q[3] += m
        c = [c[0]] + [tuple(q[i] / q[3] for i in range(3)) if q[3] else o for q, o in zip(s[1:], c[1:])]
    return c


def phase(h): return min(2 * h * 5744 // 88 // 8, 718)


@functools.lru_cache(None)
def pens():
    """-> 16 inks 0xRGB: black, 7 greens, 8 oranges"""
    def ramp(k, n):
        c = {}
        for h in range(45):
            for v in data()["col"][4 * phase(h) + k:][:2]:
                c[rgb(v)] = c.get(rgb(v), 0) + 1
        m = sorted(c, key=sum); return means(c, [m[0]] + [m[i * (len(m) - 1) // (n - 1)] for i in range(n)])[1:]
    return [0] + [int(round(r)) << 8 | int(round(g)) << 4 | int(round(b)) for r, g, b in ramp(0, 7) + ramp(2, 8)]


# ---- the statue
@functools.lru_cache(None)
def small():
    """-> the statue in pixels of 2 x 4: 50 rows of 160 colours"""
    st = data()["statue"]; o = []
    for y in range(50):
        o.append([tuple(sum(rgb(st[320 * (4 * y + j) + 2 * x + i])[k] for j in range(4) for i in (0, 1)) / 8 for k in range(3)) for x in range(160)])
    return o


@functools.lru_cache(None)
def cells():
    """-> the 16 sprites' places (pixel, row) in a grid that lets them show the most light"""
    s = small(); best = None
    for ox in range(-15, 1):
        for oy in range(-15, 1):
            c = sorted(((sum(sum(s[v][u]) for v in range(max(0, y), min(50, y + 16)) for u in range(max(0, x), min(160, x + 16))), -y, -x) for x in range(ox, 160, 16) for y in range(oy, 50, 16)), reverse=True)[:16]
            t = sum(v[0] for v in c)
            if best is None or t > best[0]:
                best = t, sorted((-x, -y) for _, y, x in c)
    return best[1]


@functools.lru_cache(None)
def sprites():
    """-> 15 inks; 16 x 256 pens, 0: the field shows.  Dark places count as holes only when they are large"""
    s = small(); dark = {(x, y) for y in range(50) for x in range(160) if sum(s[y][x]) < 6.5}; holes = set(); left = set(dark)
    while left:
        q = [left.pop()]; g = set(q)
        while q:
            x, y = q.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in left:
                    left.remove(n); g.add(n); q.append(n)
        if len(g) >= 24:
            holes |= g
    n = {}
    for a, b in cells():
        for y in range(max(0, b), min(50, b + 16)):
            for x in range(max(0, a), min(160, a + 16)):
                if (x, y) not in holes:
                    n[s[y][x]] = n.get(s[y][x], 0) + 1
    m = sorted(n, key=sum); k = means(n, [m[0]] + [m[(2 * i + 1) * len(m) // 30] for i in range(15)])[1:]
    inks = [int(round(r)) << 8 | int(round(g)) << 4 | int(round(b)) for r, g, b in k]; out = []
    there = {(x, y) for a, b in cells() for x in range(max(0, a), min(160, a + 16)) for y in range(max(0, b), min(50, b + 16))} - holes
    for a, b in cells():
        o = bytearray(256)
        for i in range(256):
            x, y = a + i % 16, b + i // 16; q = [c for c in ((x, y), (x + 1, y)) if c in there]      # it is seen in these two places
            if (x + y) % 2 == 0 and q:
                c = tuple(sum(s[v][u][k] for u, v in q) / len(q) for k in range(3)); o[i] = 1 + min(range(15), key=lambda i: dist(rgb(inks[i]), c))
        out.append(bytes(o))
    return [sum(int(round(15 * (v / 15) ** .7)) << z for v, z in zip(rgb(c), (8, 4, 0))) for c in inks], out      # brighter: half of its light is gone


@functools.lru_cache(None)
def statue(t):
    """-> 200 lines of 160 sprite pens; t: 1 in the even frames, a pixel to the right"""
    o = [[0] * 160 for _ in range(50)]
    for (a, b), p in zip(cells(), sprites()[1]):
        for i, v in enumerate(p):
            if v and a + i % 16 + t < 160:
                o[b + i // 16][a + i % 16 + t] = v
    return [bytes(o[y // 4]) for y in range(200)]


def level(k):
    """-> pen 0 (the border too) and the sprites' 15 inks, k / 32 of the way from the field's blue"""
    return [sum((lambda a, b: int(a + (b - a) * k / 32))(BG >> s & 15, c >> s & 15) << s for s in (8, 4, 0)) for c in [0] + sprites()[0]]


# ---- the ribbons
@functools.lru_cache(None)
def sine():
    """256 steps of a turn, half pixels: two of them are 0-176 together"""
    return bytes(int(data()["sine"][2 * i] * 88 / 2872 + .5) for i in range(256))


@functools.lru_cache(None)
def look(pat, h):
    """-> a line of the field at phase h (0-44): 160 pens"""
    o = bytearray(160)
    if pat != GAP:
        for n in "S" if pat == PLAIN else "LR":      # (the right one is always in front)
            g = 44 - h if n == "R" else h; s = data()["strip"][((FULL if pat == PLAIN else pat) * 719 + phase(g % PH)) * 32:][:32]; r = range(1, 8) if n == "L" else range(8, 16)
            c = [min(r, key=lambda i: dist(rgb(pens()[i]), rgb(v))) for v in data()["col"][4 * phase(h) + 2 * (n != "L"):][:2]]
            for i in range(16):
                if s[2 * i]:
                    o[X[n] + g + i] = c[s[2 * i] - 1]
    return bytes(o)


@functools.lru_cache(None)
def lines():
    """-> the different lines; tables, a page for each pattern: 45 phases' address, high; from 64 low; from 192 the
    block of 2 KB << 4"""
    at = {bytes(160): 0}; tab = bytearray(10 * 256)
    for q in range(10):
        for h in range(45):
            n = at.setdefault(look(q, h), len(at)); k, b = n % 31, n // 31; a = (0x3000 if b < 8 else 0) + STRIDE // 2 * k; assert b < 16
            tab[q * 256 + h] = a >> 8; tab[q * 256 + 64 + h] = a & 255; tab[q * 256 + 192 + h] = (b & 7) << 4
    for l in at:
        assert not any(l[:2 * FIRST]) and not any(l[2 * (FIRST + WIDTH):])
    return list(at), bytes(tab)


@functools.lru_cache(None)
def rows():
    """The text: for each row (two lines) its pattern's page in RAM; the plain ribbon's own from its beginning on"""
    r = data()["rows"]; o = bytearray([0xA0 + GAP]) * PAD + bytes(0xA0 + (GAP if r[2 * j] == 255 else r[2 * j]) for j in range(1840))
    a = T1 - 6556 + PAD; assert set(o[a:a + 100]) == {0xA0 + GAP} and set(o[a:]) == {0xA0 + GAP, 0xA0 + FULL}
    o[a:] = o[a:].replace(bytes([0xA0 + FULL]), bytes([0xA0 + PLAIN])); return bytes(o)


def tables(): return lines()[1] + sine() + bytes(s + 2 >> 2 if s < 177 else 0 for s in range(256)) + rows()


def shown(t):
    """-> the field's 200 lines of ribbons at frame t, 160 pens each"""
    if not T0 <= t < T3:
        return [bytes(160)] * 200
    j0 = t - 6556 + PAD; s = sine(); r = rows()
    if t < T1:
        a, da, b = 37 - (t - 6698), 1, 227 + (t - 6698) >> 1
    elif t < T2:
        a, da, b = 2 * (t - 7532) + 8, 2, 4 - (t - 7532) >> 1
    else:
        a, da, b = 18 - (t - 8177), 2, 383 + (t - 8177) >> 1
    return [look(r[j0 + y // 2] - 0xA0, s[a + da * y & 255] + s[b + y // 2 & 255] + 2 >> 2) for y in range(200)]


# ---- the captions
@functools.lru_cache(None)
def captions():
    """-> the changes: [(time, [(line, byte, bytes, cell, white)])], the cells (9 lines x bytes, mode 1)"""
    cells = {}; ev = {}
    for t, y, x, w, px in data()["cap"]:
        by = [[sum((px[4 * (r * w + i) + j] & 1) << 7 - j | (px[4 * (r * w + i) + j] >> 1) << 3 - j for j in range(4)) for r in range(9)] for i in range(w)]
        for on, g in itertools.groupby(range(w), lambda i: (any(by[i]), i // 14 if any(px) else 0)):    # (what is cleared apart; 14 bytes at most, but a row that goes)
            g = list(g); ev.setdefault(t, []).append((y, x + g[0], len(g), bytes(by[i][r] for r in range(9) for i in g)))
    white = lambda b: bytes(((v | v >> 4) & 15) * 17 for v in b); fin = [e[3] for v in ev.values() for e in v]
    for b in filter(any, fin):                                                          # a white cell is made from the same one in greys
        if not any(b != c and len(b) == len(c) and white(c) == b for c in fin):
            cells.setdefault(b, len(cells))
    out = []; todo = []
    for t in sorted(ev):
        r = []
        for y, x, w, b in ev[t]:
            c = cells.get(b); r.append((y, x, w, c, 0) if c is not None else (y, x, w, None, 0) if not any(b) else (y, x, w, next(i for a, i in cells.items() if len(a) == len(b) and white(a) == b), 1))
        todo += [(t, e) for e in r]
    t = left = 0
    for u, e in todo:                                                      # what comes at once is spread over some frames
        c = 250 + 9 * (40 + (24 if e[4] else 12) * e[2]) if e[2] < 32 else 3900
        if u > t or left < c:
            t = max(u, t + 1); left = CAP_TIME; out.append((t, []))
        out[-1][1].append(e); left -= c
    return out, list(cells)


def cap_list():
    """each change's time, how many, for each: the line's address, bytes | 0x80 white, the cell's in its RAM bank, 0: clear; 0xFFFF"""
    ev, cells = captions(); at = [sum(map(len, cells[:i])) for i in range(len(cells))]; o = bytearray()
    for t, r in ev:
        o += struct.pack("<HB", t, len(r))
        for y, x, w, c, f in r:
            l = y - 216; o += struct.pack("<HBH", 0x40A0 + (l & 7) * 0x800 + (l >> 3) * 80 + x, w | f << 7, 0 if c is None else 0x4000 + at[c])
    return bytes(o + b"\xFF\xFF")


def main():
    raw = [bytes(mode0(l[2 * i], l[2 * i + 1]) for i in range(FIRST, FIRST + WIDTH)) for l in lines()[0]]; N = 8 * 31
    px = b"".join(sprites()[1]); nib = bytes(px[i] << 4 | px[i + 1] for i in range(0, 4096, 2)); ev, cel = captions()
    assert all(x % 2 == 0 for x, y in cells())      # (w_flip sets the bit)
    att = b"".join(struct.pack("<hhB", 4 * x & 0xFFFF if x >= 0 else 4 * x, 8 + 4 * y, 3 << 2 | 3) for x, y in cells())
    # the flip: each sprite's x, low byte, | C (0 / 4): no loop, there is no time to spare
    by = {}
    for k in range(16):
        by.setdefault(att[5 * k], []).append(k)
    (B / "twi_f.inc").write_text("".join(f"        ld    a,{x}\n        or    c\n" + "".join(f"        ld    (ASIC_SPR + {8 * k}),a\n" for k in ks) for x, ks in by.items()))
    d = bytearray(); at = {}
    for n, f in (("ATT", att), ("INK", struct.pack("<16H", plus(BG), *map(plus, pens()[1:]))), ("FAD", b"".join(struct.pack("<16H", *map(plus, level(k))) for k in range(33))), ("CAP", cap_list()),
                 ("CEL", zxpack.encode(b"".join(cel))), ("L0", zxpack.encode(b"".join(raw[:N]))), ("L1", zxpack.encode(b"".join(raw[N:]))), ("STA", zxpack.encode(nib)), ("TAB", zxpack.encode(tables()))):
        at["TWI_" + n] = 0xC000 + CODE + len(d); d += f
    assert CODE + len(d) <= 0x4000, CODE + len(d); (B / "twi_d.bin").write_bytes(d)
    k = dict(TWI_D=PAGE_D, TWI_CODE=CODE, **at, TWI_W=max(map(len, cel)) // 9, TWI_TABN=len(tables()), TWI_N0=N, TWI_N1=len(raw) - N, TWI_PAD=PAD, TWI_T0=T0, TWI_T1=T1, TWI_T2=T2, TWI_T3=T3, TWI_FI=FADE_IN, TWI_FO=FADE_OUT)
    (B / "twi_n.inc").write_text("; tools/hwtwist.py\n" + "".join(f"{a} equ {v}\n" for a, v in k.items()))
    print(f"  the twist scroller: {len(raw)} different lines, packed {at['TWI_STA'] - at['TWI_L0']} bytes; the statue {at['TWI_TAB'] - at['TWI_STA']}; its page {0x4000 - CODE - len(d)} bytes free")
    print("  inks", " ".join("%03X" % c for c in pens()), "/", " ".join("%03X" % c for c in sprites()[0]))


def check():
    """The player on the z80 module"""
    import re
    import z80
    s = {m[1]: int(m[2], 16) & 0xFFFF for f in ("kern.inc", "twist_o.sym") for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
    m = z80.Z80Machine(); put, mem = m.set_memory_block, m.memory; code = (B / "twist_o.bin").read_bytes(); a = s["wi_p"] - 0xC000
    put(s["W_TAB"], tables()); put(s["W_ORG"], code[a:a + s["wp_end"] - s["W_ORG"]]); ram = lines()[0]; bad = 0; log = []
    m.mark_addrs(0x6800, 8, m.WRITE_MARK); now = [0]; m.set_write_callback(lambda a, v: log.append((now[0], a, v)))
    def run(pc, stop):
        k = 0; m.pc = pc
        while m.pc != stop:
            now[0] = k; o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); q = (m.frame_tick - q) % 100000; k += (q + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and q == 11 or o == 0x10 and q == 8)
    for t in range(T0 - 40, T3 + 40):
        m.sp = 0x9F00; put(0x9F00, b"\0\1"); put(s["G_T"], struct.pack("<H", t - 2)); run(s["w_par"], 0x100); log.clear(); m.sp = 0x9F00; run(s["fld"], s["fl_9"])
        w = {}; at = []
        for k, a, v in log:
            w[a - 0x6800] = v
            if a == 0x6804:
                at.append(k); y = w[1] + 1; r = (v >> 4) + y & 7; p = w[2] << 8 | w[3]; n = (p & 0x3FF) * 2; b = r + (0 if p & 0x3000 else 8)
                got = ram[b * 31 + n // STRIDE] if n % STRIDE == 0 and b * 31 + n // STRIDE < len(ram) else None; f = shown(t) if len(at) == 1 else f
                bad += y != 7 + len(at) or got != f[y - 8]
        bad += len(at) != 200 or {b - a for a, b in zip(at, at[1:])} != {64}
    print(f"  {T3 - T0 + 80} frames x 200 lines, {bad} wrong"); print("[hwtwist]", "DIVERGED" if bad else "VERIFIED"); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(check() if sys.argv[1:2] == ["check"] else main())
