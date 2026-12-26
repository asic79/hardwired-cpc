#!/usr/bin/env python3
"""[hwglenz]: Hardwired's glenz vectors, all live: tables and lists for
src/hw/glzcalc.asm and glzdraw.asm, and a model of both, pixel for pixel.

data/glenz/glenz.json (tools/amiga/glenz_data.py) holds the original's own rules:
five target shapes of 26 corners (two tips, rings of 6, 12 and 6), the spring that
turns one into the next (speed += way >> a, speed -= speed >> b, 250 frames each),
48 faces of three kinds, 72 edges.  It turns by 1/720 and 3/720 of a turn a frame.
The corners' own numbers: 8 a shape (two tips, a place and a radius a ring).

Pens: front face t (1-3) + 4 where the face behind it is of an odd kind.
    hwglenz.py          tables, lists;  hwglenz.py check  runs the built code"""
import json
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
import zxpack  # noqa: E402
D = json.loads((ROOT / "data/glenz/glenz.json").read_text())
FACES, EDGES, SHAPES, SPRING = D["faces"], D["edges"], D["shapes"], D["spring"]
K = 33                                    # the size: pixels (2 wide) for 127 at the middle distance
COLS, CX, CY, ROWS, XB = 36, 36, 63, 26, 22     # byte columns; the centre in the box (+ 16 cells); rows + 4; first byte
SC, AMP, DIST = 127 / 1790, 125, 4840
N = 1069                                  # frames
T0, OBJ, STEP = 3244, 3388, 33            # the first title's frame, the object's; a title's frames
PAGE, ORG, OVL = 95, 0xA000, 0x500        # the cart page: the overlay (it goes to ORG), titles, packed banks
INKS = [0x104, 0x9BA, 0x30A, 0xBBF, 0x9BA, 0xBDC, 0x50F, 0xEEE]    # (4: a back face alone, the original never shows it)
FADE = [0xFFF] * 13 + [max(v, 1) << 8 | max(v, 0) << 4 | max(v, 4) for v in range(14, 0, -1)] + [0x104] * 6
A1, A2 = 710 + 720, 690 + 4 * 720         # 1/720ths of a turn at frame 0
BITS = [sum((p >> k & 1) << b for k, b in enumerate((7, 3, 5, 1))) for p in range(16)]     # mode 0's left pixel
PEN = {b: p for p, b in enumerate(BITS)}
s8 = lambda v: (v + 128 & 255) - 128

T_U = [min(127, round((i - 128) ** 2 / 128)) for i in range(256)]
T_S = [min(127, round(s8(i) ** 2 / 128)) for i in range(256)]
SINE = [round(AMP * math.sin(i * math.pi / 128)) for i in range(256)]
PERSP = [min(127, round(2 * K * DIST * 128 / 127 / (DIST + (i - 128) / SC))) for i in range(256)]
T866 = [round((i - 128) * 3 ** .5 / 2) for i in range(256)]
LOGS = [min(127, round(127 * math.log2(abs(s8(i))) / 7) + 1) if i else 0 for i in range(256)]
OCT = 40
S_LOG = [round(OCT * math.log2(i)) if i else 0 for i in range(90)]
S_EXP = [min(0x7FFF, round(256 * 2 ** (k / OCT))) for k in range(-256, 256)]


def mul(a, c):
    return s8(T_U[a + c + 256 >> 1] - T_S[(a - c >> 1) & 255])


def small(shape):
    return [round(v * SC) for v in shape]


def spring():
    """-> [(shape, r)] a frame: g_step."""
    out, seg, left, r, v = [], 1, 251, 0x4000, 0
    for _ in range(N):
        left -= 1
        if not left:
            seg += 1; left, r, v = 250, 0x4000, 0
        a, b = SPRING[seg]
        v += -r >> a; r += v; v -= v >> b
        out.append((seg, r))
    return out


def angle(e):
    return (e % 720) * 91 >> 8 & 255


def corners(n, seg, r):
    C = r * 2 >> 8; P = []
    for t, u in zip(small(SHAPES[seg]), small(SHAPES[seg - 1])):
        d = u - t; P.append(t + (2 * mul(d >> 1, C) if not -128 <= d < 128 else mul(d, C)))
    a1, a2 = angle(A1 - n), angle(A2 - 3 * n)
    s, c, S, Q = SINE[a2], SINE[a2 + 64 & 255], SINE[a1], SINE[a1 + 64 & 255]
    A = mul(c, Q), s, -mul(c, S); U = mul(s, Q), -c, -mul(s, S); W = S, 0, Q
    h, t = lambda v: v >> 1, lambda v: T866[v + 128]
    dirs = list(zip(*[(-u, -t(u) - h(w), -h(u) - t(w), -w, h(u) - t(w), t(u) - h(w)) for u, w in zip(U, W)]))
    V = {}
    def tip(p, v):
        V[v] = [mul(a, P[p]) for a in A]
    def ring(p, pairs):
        O = [mul(a, P[p]) for a in A]
        for d, v, w in pairs:
            R = [mul(a, P[p + 1]) for a in dirs[d]]; V[v] = [o + x for o, x in zip(O, R)]; V[w] = [o - x for o, x in zip(O, R)]
    tip(0, 0); ring(1, [(0, 1, 4), (2, 2, 5), (4, 3, 6)]); ring(3, [(d, 7 + d, 13 + d) for d in range(6)])
    ring(5, [(0, 24, 21), (2, 23, 20), (4, 22, 19)]); tip(7, 25)
    assert all(-128 <= v < 128 for p in V.values() for v in p) and all(-128 <= v < 128 for v in P), (n, P)
    out = []
    for i in range(26):
        x, y, z = V[i]; f = PERSP[z + 128]
        out.append((mul(x, f) + 2 * CX + 1 >> 1, mul(y, f) + 2 * CY + 1 >> 1))
    return out


def front(c, v):
    (x0, y0), (x1, y1), (x2, y2) = (c[i] for i in v)
    a, b, d, e = x1 - x0, y2 - y0, x2 - x0, y1 - y0
    p, q = (a ^ b) < 0, (d ^ e) < 0
    if p != q:
        return p
    l1, l2 = LOGS[a & 255] + LOGS[b & 255], LOGS[d & 255] + LOGS[e & 255]
    return l1 > l2 if p else l1 < l2


def lists():
    """-> the faces and edges for the assembler: (corners, kind, [(edge, direction)])"""
    out = []
    for v, t, es in FACES:
        r = []
        for a, b in zip(v, v[1:] + v[:1]):
            e = next(e for e in es if set(EDGES[e]) == {a, b}); r.append((e, 4 if EDGES[e] == [a, b] else 0))
        out.append((v, t, r))
    return sorted(out, key=lambda f: 1 - f[1] % 2)     # the odd kinds first


def slope(dy, dx):
    if not dy:
        return 0
    v = S_EXP[S_LOG[abs(dy)] - S_LOG[dx] + 256]
    return v if dy > 0 else -v


def edges(c):
    ev = [0] * 72
    for v, t, es in lists():
        f = front(c, v)
        for e, s in es:
            ev[e] ^= BITS[t] | 1 | s if f else BITS[4] if t & 1 else 0
    return ev


def picture(c, ev):
    """-> the cells: {(x, y): pen}, and how many marks the fill does not see: it goes from
    two cells above the outline's marks (an even one) to one below (a whole row of 4)."""
    m, top, bot, wide, xs = {}, {}, {}, 0, []
    for (a, b), v in zip(EDGES, ev):
        if c[a][0] == c[b][0]:
            continue
        (x0, y0), (x1, y1) = sorted((c[a], c[b])); s = slope(y1 - y0, x1 - x0); y = y0 * 256 + 128
        if v & 1:
            wide += x1 - x0; xs += [x0, x1]
        for x in range(x0 + 1, x1 + 1):
            y += s; Y = y >> 8; m[x, Y] = m.get((x, Y), 0) ^ PEN[v & 0xA8]
            if v & 1:
                top[x >> 1] = min(top.get(x >> 1, 255), Y); bot[x >> 1] = max(bot.get(x >> 1, 0), Y)
    if xs and wide > 2 * (max(xs) - min(xs)):       # folded: every column from the first corner to the last
        for x in range(min(xs) + 1 >> 1, (max(xs) >> 1) + 1):
            top[x] = min(y for _, y in c); bot[x] = max(y for _, y in c)
    out = {}
    for x in range(2 * COLS):
        if x >> 1 in top:
            p, a, b = 0, top[x >> 1] - 2 & 254, (bot[x >> 1] + 1 | 3) + 1
            for y in range(a, b):
                p ^= m.pop((x, y), 0)
                if p:
                    out[x, y] = p
    return out, sum(map(bool, m.values()))


def screen(cells):
    """-> 200 lines of 80 bytes"""
    s = bytearray(16000)
    for (x, y), p in cells.items():
        for l in (0, 1):
            s[((y - 12) * 2 + l) * 80 + XB + (x >> 1)] |= BITS[p] >> (x & 1)
    return bytes(s)


def tables():
    by = lambda t: bytes(v & 255 for v in t)
    (B / "glz_tab.bin").write_bytes(by(T_U) + by(T_S) + by(v + 128 for v in T_U) + by(v + 128 for v in SINE) + by(v + 128 for v in PERSP) + by(T866) + by(LOGS))
    (B / "glz_dtab.bin").write_bytes(by(S_LOG).ljust(256, b"\0") + by(S_EXP) + by(v >> 8 for v in S_EXP) + by(-v for v in S_EXP) + by(-v >> 8 for v in S_EXP))
    (B / "glz_shp.bin").write_bytes(b"".join(by(small(s)) + bytes((8 - a, b)) for s, (a, b) in zip(SHAPES, SPRING)))
    t = "; tools/hwglenz.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        T_S=0x41, SINE=0x43, PERSP=0x44, T866=0x45, LOGS=0x46, G_CX=CX, G_CY=CY, G_COLS=COLS, G_ROWS=ROWS, G_XB=XB,
        G_A1=A1, G_A2=A2, G_TOPS=0xB400, G_FP=BITS[1] | 1, G_FR=BITS[2] | 1, G_FQ=BITS[3] | 1, G_BP=BITS[4]).items())
    t += "        macro FACES\n" + "".join("        FACE " + ",".join(map(str, [*v, k] + [x for e in es for x in e])) + "\n" for v, k, es in lists()) + "        endm\n"
    t += "        macro EDGES\n" + "".join(f"        EDGE {i},{a},{b}\n" for i, (a, b) in enumerate(EDGES)) + "        endm\n"
    (B / "glz_n.inc").write_text(t)


def titles():
    """-> [(the field's line, 80 bytes a line: mode 1, ink 1)]: the original's; three of
    them fill the same lines (each covers the one before last), 48 is 2 lines higher (it
    would end below the field)."""
    d = lzma.decompress((ROOT / "data/glenz/titles.xz").read_bytes()); p, t = 4, []
    for _ in range(4):
        y, h = d[p:p + 2]; t.append((min(y - 8, 200 - h), [d[p + 2 + 40 * i:][:40] for i in range(h)])); p += 2 + 40 * h
    small = [x for x in t if len(x[1]) < 100]; a = min(y for y, _ in small); b = max(y + len(r) for y, r in small); out = []
    for y, r in t:
        if len(r) < 100:
            r = [bytes(40)] * (y - a) + r + [bytes(40)] * (b - y - len(r)); y = a
        out.append((y, b"".join(bytes((v & 0xF0, v << 4 & 0xF0)) for l in r for v in l)))
    return out


def pack():
    """The cart page after the overlay."""
    ink = lambda c: bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15)); T = titles(); at = 0xC000 + OVL + 16; tab, out = b"", b""
    for y, d in T:
        z = zxpack.encode(d); assert zxpack.decode(z)[:len(d)] == d
        tab += struct.pack("<BBH", y, len(d) // 80, at + len(out)); out += z
    code = []
    for f in ("glzdraw", "glzcalc"):
        code.append(at + len(out)); out += zxpack.encode((B / f"{f}.bin").read_bytes())
    (B / "glzp.bin").write_bytes(tab + out); assert OVL + 16 + len(out) <= 0x4000
    (B / "glz_fade.bin").write_bytes(b"".join(map(ink, FADE))); (B / "glz_inks.bin").write_bytes(b"".join(map(ink, INKS))); assert len(FADE) == STEP
    (B / "glz_p.inc").write_text("; tools/hwglenz.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        GLZ_PAGE=PAGE, GLZ_ORG=ORG, GLZ_N=OVL, GZ_TTL=0xC000 + OVL, GZ_DRAW=code[0], GZ_CALC=code[1], GZ_T=T0, GZ_OBJ=OBJ, GZ_N=N).items()))
    print("  the glenz page:", OVL + 16 + len(out), "bytes, the titles", code[0] - at)


class Cpu:
    """The built code on the z80 module, in the CPC's NOPs."""
    def __init__(self):
        import z80
        self.s = {}
        for f in ("glzcalc", "glzdraw"):
            self.s.update({k: int(v, 16) for k, v in re.findall(r"^(\w+): EQU 0x([0-9A-F]+)", (B / f"{f}.sym").read_text(), re.M)})
        self.bank = {f: (B / f"{f}.bin").read_bytes().ljust(0x4000, b"\0") for f in ("glzcalc", "glzdraw")}
        m = self.m = z80.Z80Machine(); m.set_memory_block(0, bytes(65536)); self.now = None; s = self.s
        m.set_memory_block(s["G_TOPS"], b"\xFF\0" * 384)

    def call(self, bank, at):
        m, mem = self.m, self.m.memory
        if self.now != bank:
            if self.now:
                self.bank[self.now] = bytes(mem[0x4000:0x8000])
            m.set_memory_block(0x4000, self.bank[bank]); self.now = bank
        m.set_memory_block(0xBFEE, b"\x00\x3F"); m.sp = 0xBFEE; m.pc = self.s[at]; n = 0
        for _ in range(200000):
            pc = m.pc
            if pc == 0x3F00:
                return n
            o = mem[pc]; t = m.frame_tick; m.ticks_to_stop = 1; m.run(); t = (m.frame_tick - t) % 100000
            assert 4 <= t <= 23, (hex(pc), t)
            n += t + 3 >> 2
            if o & 0xCF == 0xC5 or o in (0xDD, 0xFD) and mem[pc + 1] == 0xE5 or o & 0xC7 == 0xC0 and t == 11 or o == 0x10 and t == 8:
                n += 1
        raise RuntimeError("no end")

    def put(self, name, data):
        self.m.set_memory_block(self.s[name], data)

    def picture(self, n, seg, r, scr):
        """-> NOPs (corners and faces, the drawing), the corners, the edges, the screen"""
        self.put("G_N", struct.pack("<HHBH", n, self.s["g_shp"] + 10 * seg, 0, r & 65535)); self.put("S_SCR", bytes((scr >> 7,)))
        c = self.call("glzcalc", "g_calc"); mem = self.m.memory; xy = bytes(mem[self.s["G_XY"]:self.s["G_XY"] + 52]); ev = list(mem[self.s["G_EV"]:self.s["G_EV"] + 72])
        d = self.call("glzdraw", "g_pic"); b = scr << 8
        return c, d, list(zip((x - 0x81 for x in xy[::2]), xy[1::2])), ev, b"".join(bytes(mem[b + ((y & 7) << 11) + (y >> 3) * 80:][:80]) for y in range(200))


def part(r):
    """The pictures of these frames, in turn on the two screens -> (wrong ones, with a stray mark, NOPs)"""
    cpu, sp, bad, T, lost, say = Cpu(), spring(), [0, 0, 0], [], 0, []
    for i, n in enumerate(r):
        seg, q = sp[n]; c = corners(n, seg, q); ev = edges(c); cells, w = picture(c, ev); lost += w > 0
        assert all(0 <= x < 2 * COLS and 16 <= y < 116 for x, y in c), (n, c)
        a, d, xy, got, px = cpu.picture(n, seg, q, (0xC0, 0)[i & 1]); w = screen(cells)
        bad[0] += xy != c; bad[1] += got != ev; bad[2] += px != w; T.append((a, d))
        if xy != c or got != ev or px != w:
            say.append(f"  frame {n}: corners {sum(p != q for p, q in zip(xy, c))}, edges {sum(p != q for p, q in zip(got, ev))}, bytes {sum(p != q for p, q in zip(px, w))}")
    return bad, lost, T, say


def check(step=7):
    with multiprocessing.Pool(2) as pool:
        R = pool.map(part, [range(0, N // 2, step), range(N // 2, N, step)])
    bad = [sum(r[0][i] for r in R) for i in range(3)]; lost = sum(r[1] for r in R); P = [t for r in R for t in r[2]]
    print(*[l for r in R for l in r[3]][:6], sep="\n", end="\n" if any(bad) else "")
    T = sorted(a + b for a, b in P); q = lambda f: T[int(f * (len(T) - 1))]
    print(f"  {len(T)} pictures: corners / edges / pixels wrong {bad}; {lost} with a stray mark; NOPs: corners and faces {sum(a for a, _ in P) // len(P)}, drawing {sum(b for _, b in P) // len(P)}, "
          f"together median {q(.5)}, 90 % {q(.9)}, most {T[-1]}; {[sum(k - 1 < t / 15160 <= k for t in T) for k in (1, 2, 3, 4, 5)]} of 1, 2 .. frames")
    ok = not any(bad); print("[hwglenz] VERIFIED" if ok else "[hwglenz] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    B.mkdir(exist_ok=True)
    if "check" in sys.argv:
        sys.exit(check())
    pack() if "pack" in sys.argv else tables()
