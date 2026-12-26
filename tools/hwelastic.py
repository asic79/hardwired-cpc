#!/usr/bin/env python3
"""[hwelastic]: Hardwired's elastic vector spline: the data for src/hw/elastic.asm
and a model of its pictures, pixel for pixel.

data/elastic/elastic.xz (tools/amiga/elastic_data.py) holds the original's three
points a frame.  All else is made live: the closed cubic through them (24 points
by forward differences), its left and right edge on every line, the shade (the
same shape 2 pixels right, a row down, behind it), the triangle.  Mode 1, rows
of two lines, the triangle in all; of a line only the bytes around its edges are written, old and new.
    hwelastic.py          the data;  hwelastic.py check  runs the built code"""
import lzma
import math
import multiprocessing
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
B = ROOT / "build"
sys.path.insert(0, str(ROOT / "tools"))
from hwbobs import Bobs, ink, leave  # noqa: E402

PAGE, ORG, RAM, OVL = 28, 0xA410, 0x1180, 0x1180    # the cart page; where the code goes, its room there, in the page
LAG = 3                                   # the original shows a frame's points so much later
START, TRI, END = 4509, 4642, 5100        # the first picture; the first with a triangle; then nothing
HIGH, UP, LOW = 180, 13, 201              # while the original is larger than the field: so high, within these lines
INKS = [0x104, 0x9AC, 0x568, 0x282]


def load():
    d = lzma.decompress((ROOT / "data/elastic/elastic.xz").read_bytes()); f0, n = struct.unpack_from("<HH", d, 4); p = 8
    P = [struct.unpack_from("<6h", d, p + 12 * i) for i in range(n)]; p += 12 * n; k, = struct.unpack_from("<H", d, p); p += 2; text = []
    for _ in range(k):
        t, x, y, w, h = struct.unpack_from("<H4B", d, p); p += 6; q = d[p:p + w * 2 * h]; p += w * 2 * h
        text.append((t, x, y + 218, w, q))
    return f0, fit([[v - 8 * (i & 1) for i, v in enumerate(q)] for q in P], START + 140 - f0), leave(text, 5084, 5092)


s16 = lambda v: (v + 32768 & 65535) - 32768


def points(q, few=False):
    """The three points -> 24 on the curve (12 when it is small): x in 1/64 (within -512..511), y in rows of two lines."""
    out = []
    for i in range(3):
        c = []
        for k in (0, 1):
            a, b, e = q[2 * i + k], q[(2 * i + 2 + k) % 6], q[(2 * i + 4 + k) % 6]; u, v = a - e >> 1, b - e >> 1
            d3 = 6 * (u - v); d2 = -26 * u + 10 * v; d1 = -15 * u + 71 * v; p = a * 256 + 128; r = []
            assert all(-32768 <= z < 32768 for z in (d3, d2, d1)), q
            for _ in range(8):
                r.append(p); p += d1; d1 = s16(d1 + d2); d2 = s16(d2 + d3)
            c.append(r)
        out += [(max(-32768, min(32767, x >> 2)), y >> 9) for x, y in zip(*c)]
    return out[::2] if few else out


def fit(P, n):
    """The first n frames' points nearer to their middle, so that the curve stays between the
    two rules (the original goes over them, which flickered here)."""
    def smooth(v):
        w = [math.exp(-(i / 3) ** 2 / 2) for i in range(-9, 10)]
        return [sum(a * v[min(max(k + i - 9, 0), n - 1)] for i, a in enumerate(w)) / sum(w) for k in range(n)]

    def span(q):
        y = [2 * y for _, y in points(q)]; return min(y), max(y)
    k = [min(1, HIGH / (b - a)) for a, b in map(span, P[:n])]; k = smooth([min(k[max(i - 3, 0):i + 4]) for i in range(n)]); Q = []
    mid = [(sum(q[::2]) / 3, sum(q[1::2]) / 3) for q in P[:n]]
    for q, f, m in zip(P, k, mid):
        Q.append([round(m[i & 1] + (v - m[i & 1]) * f) for i, v in enumerate(q)])
    at = lambda d: [[v + round(e) * (i & 1) for i, v in enumerate(q)] for q, e in zip(Q, d)]; d = [0] * n
    for _ in range(4):
        d = [e + g for e, g in zip(d, smooth([max(0, UP - a) - max(0, b - LOW) for a, b in map(span, at(d))]))]
    return at(d) + P[n:]


def slope(dx, dy):
    q = min(abs(dx), 32767) // dy
    return q if dx >= 0 else -q


def edges(pt):
    """-> first row, row after the last, left x, right x a row (1/64)"""
    n = len(pt); ys = [y for _, y in pt]; t = ys.index(min(ys)); e = ys.index(max(ys)); side = []
    for d in (1, -1):
        i, row = t, {}
        while i != e:
            j = (i + d) % n; (x0, y0), (x1, y1) = pt[i], pt[j]; i = j; h = y1 - y0
            if h <= 0 or y1 <= 0 or y0 >= 128:
                continue
            s = slope(x1 - x0, h) if h > 1 else 0
            if y0 < 0:
                x0 += s * -y0; y0 = 0
            for y in range(y0, min(y1, 128)):
                row[y] = s16(x0); x0 += s
        side.append(row)
    if pt[(t + 1) % n][0] >= pt[t - 1][0]:
        side.reverse()
    return max(ys[t], 0), min(ys[e], 128), side[0], side[1]


def lines(q):
    """The triangle's sides: (x in 1/64, first line, slope, lines)"""
    out = []
    for i in range(3):
        a, b = (q[2 * i], q[2 * i + 1]), (q[(2 * i + 2) % 6], q[(2 * i + 3) % 6])
        if a[1] > b[1]:
            a, b = b, a
        h = b[1] - a[1] + 1; x = a[0] * 64 + 32; out.append((x, a[1], slope((b[0] - a[0]) * 64, h), h))
    return out


def picture(q, tri):
    """-> 256 lines of 320 pens (the rules' lines: 3 where nothing is), only the blob's part.
    The shade goes from the curve (or its own beginning) to its end; an edge beside the screen
    counts as the screen's; a line wholly beside it stays empty; so does the triangle where a
    line's run is not all on it."""
    top, bot, L, R = edges(points(q, tri)); out = []; p = None
    for y in range(128):
        r = [0] * 320; c = None
        if top <= y < bot:
            l, m = L[y], R[y]; l, m = 0x4FFF if l >= 0x5000 else max(l, 0), 0x4FFF if m >= 0x5000 else max(m, 0); c = l >> 6, m >> 6
            if l != 0x4FFF and m:
                u, s = (min(c[0], p[0] + 2), max(c[1], min(p[1] + 2, 319))) if p else c
                r[u:s + 1] = [2] * (s + 1 - u); r[c[0]:c[1] + 1] = [1] * (c[1] + 1 - c[0])
        elif p:
            u, s = p[0] + 2, min(p[1] + 2, 319); r[u:s + 1] = [2] * max(0, s + 1 - u)
        p = c; out += [r[:320], r[:320]]
    if tri:
        for x, y, s, h in lines(q):
            for k in range(h):
                if 0 <= y + k < 256 and 0 <= x < 0x5000 and 0 <= x + s < 0x5000:
                    a, b = x >> 6, (x + s >> 6); lo, hi = (a, max(a, b - 1)) if s >= 0 else (min(a, b + 1), a)
                    for z in range(lo, hi + 1):
                        out[y + k][z] |= 2
                x += s
    return out


def table():
    """E_TAB: a byte's part by a pixel (bits 6-7) and what it is for."""
    t = bytearray(256); px = lambda c, i: (c & 1) << 7 - i | (c >> 1) << 3 - i; by = lambda f: sum(px(f(i), i) for i in range(4))
    for p in range(4):
        for k, f in enumerate((lambda i: i >= p, lambda i: 1 if i <= p else 2, lambda i: 2 * (i <= p), lambda i: 3 * (i >= p), lambda i: 0, lambda i: 0, lambda i: 2 * (i == p), lambda i: 3 * (i <= p))):
            t[p << 6 | k] = by(f)
        for q in range(4):
            t[p << 6 | q << 4 | 15] = by(lambda i: 1 if i <= p else 2 * (i <= q))
    return bytes(t)


def data():
    f0, P, text = load(); o = START - LAG - f0; Q = P[o:o + END - START + 8]
    mv = b"".join(bytes(b - a & 255 for a, b in zip(p, q)) for p, q in zip(Q, Q[1:]))
    for t in range(START, 4940):          # between the rules (it leaves at the bottom after that)
        top, bot = edges(points(P[t - LAG - f0], t >= TRI))[:2]; assert 4 <= top and bot < 104, (t, top, bot)
    assert all(abs(b - a) < 128 for p, q in zip(Q, Q[1:]) for a, b in zip(p, q))
    txt = b""
    for t, x, y, w, px in text:
        d = b"".join(Bobs.mode1(px[2 * w * i:2 * w * (i + 1)]) for i in range(8)); e = not any(d)
        assert y >= 218 and w < 128
        txt += struct.pack("<HHB", t, 0x4050 + (y & 7) * 0x800 + (y - 208 >> 3) * 80 + x, w | 0x80 * e) + (b"" if e else d)
    return struct.pack("<6h", *Q[0]) + mv + txt + b"\xFF\xFF", 12 + len(mv)


class Cpu:
    """The built code on the z80 module: el_go's work, the waits left out.  ROMs are not
    there; a picture on each screen in turns, the interrupt's lines after it."""
    def __init__(self):
        import z80
        self.s = s = {m[1]: int(m[2], 16) for m in re.finditer(r"^(\w+): EQU 0x(\w+)", (B / "elastic_o.sym").read_text(), re.M)}
        m = self.m = z80.Z80Machine(); m.set_memory_block(0, bytes(65536)); o = (B / "elastic_o.bin").read_bytes()
        put = m.set_memory_block; put(ORG, o[:RAM]); put(s["E_TAB"], table()); put(s["E_PUSH"], b"\xE5\x09" * 128 + b"\xC3" + struct.pack("<H", s["ec_s"])); put(s["E_FILL"], b"\x77\x23" * 80 + b"\xC9")
        t = table()
        for i, k in enumerate(("T_L", "T_R", "T_S")):
            put(s[k], bytes(t[v & 0xC0 | i] for v in range(256)))
        put(s["E_LST"], struct.pack("<6H", *[s[k] for k in ("E_LT0", "E_LT1", "E_LT2") for _ in (0, 1)])); put(s["E_OLD"], struct.pack("<6H", *[1000] * 6))
        for y in (3, 217):
            put(self.addr(y, 0), b"\xFF" * 80)
        self.lb = self.lists = self.odd = self.sh = 0; self.hits = {}

    @staticmethod
    def addr(y, scr):
        if 8 <= y < 208:
            return scr + (y & 7) * 0x800 + (y - 8 >> 3) * 80
        return 0x4000 + (y & 7) * 0x800 + (560 if y < 8 else (y - 208 >> 3) * 80 + 80 * (y >= 216))

    def call(self, at, **r):
        m, mem, n = self.m, self.m.memory, 0
        for k, v in r.items():
            setattr(m, k, v)
        m.set_memory_block(0xBFEE, b"\x00\x3F"); m.sp = 0xBFEE; m.pc = self.s[at]
        for i in range(400000):
            pc = m.pc
            if not i % 23:                # an interrupt's return address and AF
                m.set_memory_block(m.sp - 4 & 65535, b"\xEE" * 4)
            if pc == 0x3F00:
                return n
            o = mem[pc]; t = m.frame_tick; m.ticks_to_stop = 1; m.run(); t = (m.frame_tick - t) % 100000; k = t + 3 >> 2
            if o & 0xCF == 0xC5 or o in (0xDD, 0xFD) and mem[pc + 1] == 0xE5 or o & 0xC7 == 0xC0 and t == 11 or o == 0x10 and t == 8:
                k += 1
            n += k; self.hits[pc] = self.hits.get(pc, 0) + k
        raise RuntimeError(f"no end: {at}, pc {m.pc:04x}")

    def picture(self, q, tri, scr):
        """-> NOPs (edges, erasing, lines, triangle; the interrupt's), the 256 lines as shown then"""
        s, m, put = self.s, self.m, self.m.set_memory_block; self.lb ^= 1; T = []; w = lambda a: bytes(m.memory[a:a + 2])
        put(s["E_P"], struct.pack("<6h", *[v & 65535 if v > 32767 else v for v in q])); put(s["E_LB"], bytes((self.lb,)))
        if tri:
            self.call("e_few")
        T.append(self.call("e_edges")); put(s["E_NEW"], bytes((self.lb,)) + w(s["E_TOP"]) + w(s["E_BOT"]))
        base, i = (0xC000, 0) if scr else (0, 1); lst, sides = s["E_LST"] + 4 * i, s["E_TR"] + i * s["T_ALL"]; put(sides + s["T_ALL"] - 1, b"\0")
        T.append(self.call("t_erase", ix=lst)); put(s["W_BASE"], struct.pack("<H", base)); put(s["W_L0"], b"\x04"); put(s["W_A"], struct.pack("<2H", 4, 104))
        T.append(self.call("e_with", a=s["S_U0" if scr else "S_U1"] >> 8, hl=s["E_OLD"] + 4 * i) + self.call("e_rows"))
        T.append(self.call("t_sides", ix=sides) + self.call("t_draw", iy=sides, ix=lst, de=base, bc=8 * 256 + 208) if tri else 0)
        self.lists = max(self.lists, s["E_LT1" if i else "E_LT0"] - struct.unpack("<H", w(lst + 2))[0]); self.odd = max(self.odd, struct.unpack("<H", w(s["er_q"] + 1))[0]); self.sh = max(self.sh, struct.unpack("<H", w(s["el_q"] + 1))[0])
        put(0x97D7, bytes((0 if scr else 1,))); T.append(self.call("e_other"))
        return T, [bytes(m.memory[self.addr(y, base):][:80]) for y in range(256)]


def lines_of(q, tri):
    """picture() as bytes, with the rules, cut as the cart cuts it"""
    out = []
    for y, r in enumerate(picture(q, tri)):
        if not 8 <= y < 216:
            r = [0] * 320
        if y in (3, 217):
            r = [v or 3 for v in r]
        out.append(b"".join(bytes((sum((v & 1) << 7 - i | (v >> 1) << 3 - i for i, v in enumerate(r[x:x + 4])),)) for x in range(0, 320, 4)))
    return out


def part(r):
    f0, P, _ = load(); cpu = Cpu(); T, say = [], []
    for i, t in enumerate(r):
        q = P[t - LAG - f0]; tri = t >= TRI
        try:
            n, got = cpu.picture(q, tri, i & 1)
        except RuntimeError as e:
            say.append(f"  {t}: {e}"); break
        T.append((t, n)); w = lines_of(q, tri); bad = [y for y in range(256) if got[y] != w[y]]
        if bad:
            y = bad[0]; x = next(x for x in range(80) if got[y][x] != w[y][x]); say.append(f"  frame {t}: {len(bad)} lines wrong {bad[:8]}; line {y} byte {x}: {got[y][x:x + 6].hex()} not {w[y][x:x + 6].hex()}")
    return T, say, cpu.hits


def check():
    with multiprocessing.Pool(2) as pool:
        R = pool.map(part, [range(START, 4650, 3), range(4510, 4650, 4), range(4640, 4870, 3), range(4850, END, 4), range(4641, END, 5)], 1)
    say = [x for r in R for x in r[1]]; print(*say[:12], sep="\n", end="\n" if say else "")
    for name, a, b in (("before the triangle", START, TRI), ("with the triangle", TRI, END)):
        T = [n for r in R for t, n in r[0] if a <= t < b]
        if T:
            tot = sorted(sum(n) for n in T); print(f"  {name}: {len(T)} pictures, NOPs edges {sum(n[0] for n in T) // len(T)}, triangle off {sum(n[1] for n in T) // len(T)}, lines {sum(n[2] for n in T) // len(T)}, triangle {sum(n[3] for n in T) // len(T)}, the others {sum(n[4] for n in T) // len(T)}; together median {tot[len(tot) // 2]}, most {tot[-1]}")
    print("[hwelastic] VERIFIED" if not say else "[hwelastic] DIVERGED"); return bool(say)


def main():
    d, txt = data(); at = 0xC000 + OVL; assert OVL + len(d) <= 0x4000
    (B / "elad.bin").write_bytes(d); (B / "ela_tab.bin").write_bytes(table()); (B / "ela_inks.bin").write_bytes(b"".join(map(ink, INKS)))
    (B / "ela_n.inc").write_text("; tools/hwelastic.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        ELA_PAGE=PAGE, ELA_ORG=ORG, ELA_N=RAM, ELA_ALL=OVL, ELA_P0=at, ELA_TXT=at + txt, ELA_T=START, ELA_TRI=TRI, ELA_END=END).items()))
    print("  the elastic page:", OVL + len(d), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(check() if "check" in sys.argv else main())
