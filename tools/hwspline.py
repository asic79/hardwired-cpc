#!/usr/bin/env python3
"""[hwspline]: Hardwired's bouncing B-splines (data/spline/spline.xz, by
tools/amiga/spline_frames.py) -> build/splc.bin (the line cells and their tables),
splc_n.inc, spls.bin (the script) for src/hw/splbank.asm and spl.asm.

The lines are drawn live, by the blitter's own rule: 12 edges of the cube, the
curve through fewer points (none of its pixels more than TOL off).  Mode 1: pen 1
= edges seen from the front, 2 = from the back, 3 = the curve; pixels are only
ever SET, so where two pens meet the pixel is pen 3's colour.
A picture stays 2 frames (25 Hz) while two are enough to draw the next one, 3
in the stretch where they are not: "plan" measures that on the code itself.

A cell (x & 3, line & 7) sets its pixel, steps down with bits it knows, adds the
short side to the error; carry = a step across.  12 sets: pen, steep / flat, right / left.

The script, a record a picture: frames | 0x10 text | 0x20 inks; three inks; the
text as in hwbobs.py; how many bytes, then S_REC: the first byte of the
screen's line, the edges' pens (12 bits, 1 = front; 0x8000: nothing at all), points,
8 corners (x, line), the points (line 0: a gap).  A 0 ends it.
    hwspline.py          the cells; then, the asm built: hwspline.py plan"""
import lzma
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import zxpack  # noqa: E402
from hwbobs import Bobs, TEND, ink, leave  # noqa: E402

A0, T1 = 4304, 2754                       # the original's frames - ours; the first picture is on at T1
FADE = 2741                               # the original's first picture: its fade-in is as much later here
TOP = 8                                   # the screens' line 0 is the picture's line 8
BUDGET = {2: 29600, 3: 45000}             # NOPs for a picture (measured: 15500 a frame without the interrupt's part)
TOL = .75
SC_T, SC_YLO, CELLS = 0x4000, 0x4300, 0x4500
FACES = [(0, 1, 2, 3, 0), (4, 7, 6, 5, 4), (0, 4, 5, 1, 0), (7, 3, 2, 6, 7), (7, 4, 0, 3, 7), (5, 6, 2, 1, 5)]
EDGES = [(0, 1), (1, 2), (2, 3), (0, 3), (4, 7), (6, 7), (5, 6), (4, 5), (0, 4), (1, 5), (2, 6), (3, 7)]
LINE2 = [b"\xCB\xDC", b"\xCB\x9C\xCB\xE4", b"\xCB\xDC", b"\xCB\x9C\xCB\xA4\xCB\xEC", b"\xCB\xDC", b"\xCB\x9C\xCB\xE4", b"\xCB\xDC"]
ROW = b"\x08\x7D\xC6\x50\x6F\x7C\xCE\xC8\x67\x08"         # line 7 -> line 0 of the next row
LAST = b"\xD9\x36\xDD\x23\x36\xE9\xD9"                     # the last pixel's cell gets its JP (IX)


# ---- the cells
def cells():
    code, lab, fix = bytearray(), {}, []

    def jr(op, to):
        code.extend((op, 0)); fix.append((len(code) - 1, to, 1))

    def jp(op, to):
        code.extend((op, 0, 0)); fix.append((len(code) - 2, to, 2))
    tab = bytearray(768)
    for pen in (1, 2, 3):
        for steep in (0, 1):
            for left in (0, 1):
                s = pen, steep, left; edge = 0 if left else 3; xs = (3, 2, 1, 0) if left else (0, 1, 2, 3)
                step = lambda x: x - 1 & 3 if left else x + 1 & 3
                over = b"\x2B" if left else b"\x23"
                dot = lambda x: b"".join(bytes((0xCB, 0xC6 | b << 3)) for b in [7 - x] * (pen & 1) + [3 - x] * (pen >> 1))

                def cell(x, y):
                    lab[s, x, y] = len(code)
                    o = pen - 1 << 8 | steep << 7 | left << 6 | y << 3 | x << 1
                    struct.pack_into("<H", tab, o, CELLS + len(code)); code.extend(dot(x))
                for x in xs if steep else ():
                    for y in range(8):
                        cell(x, y)
                        if y < 7:
                            code.extend(LINE2[y])
                        code.append(0x83); jr(0x38, (s, "x", x, y))
                    lab[s, "row", x] = len(code)
                    code.extend(ROW + b"\xE5"); jr(0x10, (s, x, 0)); code.extend(LAST); jp(0xC3, (s, x, 0))
                    for y in range(8):
                        lab[s, "x", x, y] = len(code); code.append(0x81)
                        if x == edge:
                            code.extend(over + (b"\xE5" if y < 7 else b""))
                        jp(0xC3, (s, step(x), y + 1) if y < 7 else (s, "row", step(x)))
                for y in range(8) if not steep else ():
                    for x in xs:
                        cell(x, y); code.append(0x83); jr(0x38, (s, "x", x, y))
                    code.extend(over + b"\xE5"); jr(0x10, (s, xs[0], y)); code.extend(LAST); jr(0x18, (s, xs[0], y))
                    for x in xs:
                        lab[s, "x", x, y] = len(code); code.append(0x81)
                        if x == edge:
                            code.extend(over)
                        code.extend((LINE2[y] if y < 7 else ROW) + b"\xE5"); to = s, step(x), y + 1 & 7
                        if x == edge:
                            code.append(0x05); jp(0xC2, to); code.extend(LAST)
                        jp(0xC3, to)
    for p, to, n in fix:
        d = lab[to]
        if n == 1:
            assert -128 <= d - p - 1 <= 127, (to, d - p); code[p] = d - p - 1 & 255
        else:
            struct.pack_into("<H", code, p, CELLS + d)
    a = [(y & 7) << 11 | (y >> 3) * 80 for y in range(200)] + [0] * 56
    return bytes(tab) + bytes(v & 255 for v in a) + bytes(v >> 8 for v in a) + bytes(code)


# ---- the original's numbers
def line(p, q):
    """As in spline_frames.py: the pixels of the original's line."""
    (x0, y0), (x1, y1) = p, q
    if y1 < y0 or (y1 == y0 and x1 <= x0):
        x0, y0, x1, y1 = x1, y1, x0, y0
    dx, dy = abs(x1 - x0), y1 - y0; sx = 1 if x1 >= x0 else -1
    D, d = max(dx, dy), min(dx, dy); e = 2 * d - D >> 2; out = []
    for _ in range(D + 1):
        out.append((x0, y0)); s = e >= 0; e += d - D if s else d
        if dx >= dy:
            x0 += sx; y0 += s
        else:
            y0 += 1; x0 += sx * s
    return out


def load():
    d = lzma.decompress((ROOT / "data/spline/spline.xz").read_bytes()); assert d[:4] == b"HWS1"
    f0, n = struct.unpack_from("<HH", d, 4); p = 8; fr = {}
    for i in range(n):
        v = struct.unpack_from("<96h", d, p); s, k, *c = struct.unpack_from("<BB3H", d, p + 192); p += 200
        q = [(v[2 * j], v[2 * j + 1]) for j in range(48)]; fr[f0 + i] = q[:8], q[8:], s, k, c
    n, = struct.unpack_from("<H", d, p); p += 2; text = []
    for _ in range(n):
        t, x, y, w, h = struct.unpack_from("<H4B", d, p); p += 6
        text.append((t, x, y - 3 + 221, w, d[p:p + w * h * 2])); p += w * h * 2
    return fr, leave(leave(text, 3052, 3061), 3213, 3217)


def fewer(p):
    """The points of p that are enough: every other one is within TOL of the line past it."""
    q = [v for i, v in enumerate(p) if not i or v != p[i - 1]]; out, i = q[:1], 0
    while i < len(q) - 1:
        best = i + 1
        for j in range(i + 2, len(q)):
            (ax, ay), (bx, by) = q[i], q[j]; ux, uy = bx - ax, by - ay; l = (ux * ux + uy * uy) ** .5
            if not l:
                break
            t = [((x - ax) * ux + (y - ay) * uy) / l for x, y in q[i:j + 1]]
            if max(abs((y - ay) * ux - (x - ax) * uy) for x, y in q[i:j]) > TOL * l or any(b < a - .6 for a, b in zip(t, t[1:])):
                break
            best = j
        i = best; out.append(q[i])
    return out


def curve(pts, k):
    """-> its runs of points; k = the blitter's start bit: the curve comes on in strips."""
    if k == 16 or not any(map(any, pts)):
        return []
    if not k:
        return [fewer(pts)]
    runs, cur = [], []
    for a, b in zip(pts, pts[1:]):
        px = line(a, b)
        for x, y in px if px[0] == a else px[::-1]:
            if (x & 15) + k > 15:
                runs.append(cur); cur = []
            elif not cur or cur[-1] != (x + k, y):
                if cur and max(abs(cur[-1][0] - x - k), abs(cur[-1][1] - y)) > 1:
                    runs.append(cur); cur = []
                cur.append((x + k, y))
    return [fewer(r) for r in runs + [cur] if len(r) > 1]


def edge_pens(s):
    """The faces seen from the front -> for every edge: does one of them have it?"""
    on = {frozenset(e) for n, f in enumerate(FACES) if s >> n & 1 for e in zip(f, f[1:])}
    return [frozenset(e) in on for e in EDGES]


def record(fr):
    """-> S_REC, the lines (pen, from, to) in the screen's coordinates."""
    c, pts, s, k, _ = fr; at = lambda p: (p[0], min(p[1] + 9 - TOP, 199))
    c = [at(p) for p in c]; runs = [[at(p) for p in r] for r in curve(pts, k)]
    x0 = min(x for r in [c] + runs for x, _ in r) & ~3; pens = edge_pens(s)
    flat = [p for i, r in enumerate(runs) for p in ([None] if i else []) + r]
    out = bytes((x0 >> 2,)) + struct.pack("<HB", sum(b << i for i, b in enumerate(pens)), len(flat))
    out += b"".join(bytes((x - x0, y)) for x, y in c) + b"".join(bytes((p[0] - x0, p[1])) if p else b"\0\0" for p in flat)
    assert len(out) <= 0xC0, len(out)
    lines = [(1 if p else 2, c[a], c[b]) for p, (a, b) in zip(pens, EDGES)] + [(3, a, b) for r in runs for a, b in zip(r, r[1:])]
    return out, lines


def pixels(lines):
    """A picture as the 200 lines of 80 bytes it must be."""
    s = bytearray(16000)
    for pen, a, b in lines:
        for x, y in line(a, b) if a != b else ():
            s[y * 80 + (x >> 2)] |= ((pen & 1) << 7 | (pen >> 1) << 3) >> (x & 3)
    return bytes(s)


# ---- the code itself, on the z80 module, in the CPC's NOPs
class Cpu:
    def __init__(self):
        import z80
        syms = dict(re.findall(r"^(\w+): EQU 0x([0-9A-F]+)", (ROOT / "build/splbank.sym").read_text(), re.M))
        self.s = {k: int(v, 16) for k, v in syms.items()}
        m = self.m = z80.Z80Machine(); m.set_memory_block(0, bytes(65536))
        m.set_memory_block(0x4000, (ROOT / "build/splbank.bin").read_bytes())
        ends = b"".join(struct.pack("<H", self.s[k]) for k in ("TR_S0", "TR_F0", "TR_S1", "TR_F1"))
        m.set_memory_block(self.s["S_ENDS"], ends); self.low = {k: 65535 for k in ("TR_S0", "TR_F0", "TR_S1", "TR_F1")}

    def picture(self, rec, scr):
        """-> NOPs, the 200 lines."""
        m, mem = self.m, self.m.memory; m.set_memory_block(self.s["S_REC"], rec)
        m.set_memory_block(0xBFEE, b"\x00\x3F"); m.sp = 0xBFEE; m.pc = self.s["s_pic"]; m.a = scr; n = 0
        for _ in range(100000):
            pc = m.pc
            if pc == 0x3F00:
                break
            o = mem[pc]; t = m.frame_tick; m.ticks_to_stop = 1; m.run(); t = (m.frame_tick - t) % FRAME_T
            assert 4 <= t <= 23
            n += t + 3 >> 2
            if o & 0xCF == 0xC5 or o in (0xDD, 0xFD) and mem[pc + 1] == 0xE5 or o & 0xC7 == 0xC0 and t == 11 or o == 0x10 and t == 8:
                n += 1
        else:
            raise RuntimeError("no end")
        for i, k in enumerate(("TR_S0", "TR_F0", "TR_S1", "TR_F1")):
            a = self.s["S_ENDS"] + 2 * i; self.low[k] = min(self.low[k], mem[a] | mem[a + 1] << 8)
        b = 0 if scr else 0xC000
        return n, b"".join(bytes(mem[b + ((y & 7) << 11) + (y >> 3) * 80:b + ((y & 7) << 11) + (y >> 3) * 80 + 80]) for y in range(200))


FRAME_T = 100000                          # the z80 module's tick counter starts again there
NONE = struct.pack("<BHB", 0, 0x8000, 0)


def plan(fr):
    """-> [(on at, frames, record, lines, NOPs)]; the end: two empty pictures."""
    last = max(t for t, f in fr.items() if len(set(f[4]) | {0x104}) > 1 and any(c not in (0x104, 0x105, 0x115) for c in f[4]))
    cost = {}; cpu = Cpu(); n = 0
    for t in range(T1, last + 1, 4):
        r, _ = record(fr[t]); cpu.picture(r, 0); cost[t] = cpu.picture(r, 0)[0]
    slow = [t for t, c in cost.items() if c > BUDGET[2]]; a, b = (min(slow) - 6, max(slow) + 6) if slow else (0, 0)
    out, t = [], T1; cpu = Cpu(); bad = 0
    while t <= last:
        k = 3 if a <= t <= b else 2; r, l = record(fr[t]); c, px = cpu.picture(r, n & 1); n += 1
        bad += px != pixels(l); out.append([t, k, r, l, c]); t += k
    for _ in (0, 1):
        c, px = cpu.picture(NONE, n & 1); n += 1; bad += any(px); out.append([t, 2, NONE, [], c]); t += 2
    return out, cpu, bad


def cost(x):
    """NOPs of a change of the text (bobs.asm, b_text)."""
    return 8 * ((6 if any(Bobs.mode1(x[4])) else 8) * x[3] + 66) + 60


def inks(fr, t):
    late = t - T1 + FADE
    return fr[late if late < FADE + 17 else t][4]


def script(P, fr, text):
    """First what the bobs' text still needs, then the pictures."""
    def put(x):
        _, x, y, w, px = x; d = b"".join(Bobs.mode1(px[2 * w * j:2 * w * (j + 1)]) for j in range(8)); e = not any(d)
        where.append((i, y, x, w, d)); return bytes((y, x, w | 0x80 * e)) + (b"" if e else d)
    i, where = -1, []; old = [x for x in Bobs().text if x[0] - 1 >= TEND]
    out = bytearray((len(old),)) + b"".join(map(put, old))
    was = None; todo = [x for x in text if x[0] > max(o[0] for o in old)]
    i = -1
    while i + 1 < len(P) or todo:
        i += 1
        if i == len(P):                   # (more text to clear: another empty one)
            P.append([P[-1][0] + 2, 2, NONE, [], P[-1][4]])
        t, k, r, _, _ = P[i]
        c = inks(fr, t) if r is not NONE else [0x104] * 3; f = k; b = b""
        if c != was:
            f |= 0x20; b += b"".join(map(ink, c)); was = c
        now = []                          # (this is drawn when the picture before goes on; what does not fit waits)
        while todo and todo[0][0] <= t and P[i][4] + sum(map(cost, now + todo[:1])) < BUDGET[P[i - 1][1]]:
            now.append(todo.pop(0))
        if now:
            f |= 0x10; b += bytes((len(now),)) + b"".join(map(put, now))
        out += bytes((f,)) + b + bytes((len(r),)) + r
    return bytes(out) + b"\0", where


def shown():
    """The part as it is to be seen: [(on at, 200 lines, inks)], the text's changes
    [(the frame it may start in, line, x, bytes, data)] for tools/test_hwspline.py."""
    fr, text = load(); P, _, _ = plan(fr); _, where = script(P, fr, text)
    on = [T1 - 3] + [p[0] for p in P]
    return ([(t, pixels(l), inks(fr, t) if l else [0x104] * 3) for t, _, _, l, _ in P],
            [(TEND if i < 0 else on[i], y, x, w, d) for i, y, x, w, d in where])


def main():
    B = ROOT / "build"
    if "plan" not in sys.argv:
        c = cells(); (B / "splc.bin").write_bytes(c)
        (B / "splc_n.inc").write_text(f"; tools/hwspline.py\nSC_T equ {SC_T}\nSC_YLO equ {SC_YLO}\nSC_END equ {SC_T + len(c)}\n")
        print("  the cells and their tables:", len(c), "bytes"); return 0
    fr, text = load(); P, cpu, bad = plan(fr); s, _ = script(P, fr, text); (B / "spls.bin").write_bytes(s)
    (B / "splz.bin").write_bytes(zxpack.encode((B / "splbank.bin").read_bytes()))
    (B / "spl_n.inc").write_text(f"; tools/hwspline.py\nSPL_T1 equ {T1 - TEND + 1}\nSPL_END equ {P[-1][0] + P[-1][1]}\n")
    over = [(t, c) for (_, k, *_), (t, _, _, _, c) in zip(P, P[1:]) if c > BUDGET[k]]
    print(f"  {len(P)} pictures, {sum(p[1] == 2 for p in P)} of 2 frames, {sum(p[1] == 3 for p in P)} of 3 (from {min([p[0] for p in P if p[1] == 3], default=0)} to {max([p[0] for p in P if p[1] == 3], default=0)}); script {len(s)} bytes")
    print(f"  NOPs: at most {max(p[4] for p in P if p[1] == 2)} / {max([p[4] for p in P if p[1] == 3], default=0)}; {len(over)} over the budget {over[:5]}; {bad} pictures the code draws wrong")
    print("  notes' lowest ends", {k: hex(v) for k, v in cpu.low.items()})
    ok = not bad and not over
    print("[hwspline] VERIFIED" if ok else "[hwspline] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
