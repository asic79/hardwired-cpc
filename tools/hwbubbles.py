#!/usr/bin/env python3
"""[hwbubbles]: Hardwired's bubbles: the tables for src/hw/bubbles.asm and a model of its pictures.
    hwbubbles.py         write build/bubd.bin, bub_n.inc, bub_gen.inc (before the assembly)
    hwbubbles.py check   the assembled code in a Z80 emulator against the model

The original's own rule (tools/amiga/bubbles_data.py): 120 of its 121 points, one offset
for all that follows a sine, x = 160 + dx * 512 / (z + 10).  The points are rounded to 4
(x, y) and 8 (z): so the low bits are the offset's, the same for all in a frame, and
a table's page.  Products by logarithms: 256 steps an octave."""
import functools
import lzma
import math
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE, ORG = 29, 0xA410                    # its tables' cart page, where the code goes
CODE, OVL = 0x2FC0, 0x1040                # the code: in the elastic spline's page from here on, the most it may be
ROMC = 0xC000                             # bub_r.asm: code in the tables' page
KEEP = 0xD0                               # so much of the elastic spline's code (its interrupt) stays until the last moment
START, END, CLEAR = 5112, 5650, 5649      # the first frame with balls, the part's end
TAKE = START - 6                          # it takes over: the sprites' first pictures need 4 frames
TEXTS = ((5192, 5365), (5448, 5628))      # a text's first letter, the frame it is gone
GROUPS = 13                               # of 8 points each: so far into the depth the small balls go
DOT = 13                                  # from this size on: one pixel, at 50 Hz
SPRITES, LAST = 16, 12                    # sprites; the balls from this size on are never one
INKS = (0x245, 0x467, 0x8AB)              # the small balls' three
TINKS = (0x325, 0x658, 0x9AB)             # the text's
Z, X, Y, BND, LZ, LX, EXP, PICS = 0xCC00, 0xCD00, 0xCE00, 0xCF00, 0xD000, 0xE000, 0xE800, 0xF000


@functools.lru_cache(None)
def data():
    d = lzma.open(ROOT / "data/bubbles/bubbles.xz").read(); assert d[:4] == b"HWU1"
    t, *v = struct.unpack("<7H", d[4:18]); sine = struct.unpack("512b", d[18:530]); o = 530 + 726
    pts = [struct.unpack("<3H", d[530 + 6 * i:536 + 6 * i]) for i in range(121)]
    balls = [[d[o + 256 * i + 16 * r:][:16] for r in range(16)] for i in range(16)]; o += 4096
    inks = struct.unpack("<8H", d[o:o + 16]); o += 16; text = []
    for _ in range(2):
        text.append(([[v for b in d[o + 160 * r:][:160] for v in (b >> 4, b & 15)] for r in range(15)], struct.unpack("<8H", d[o + 2400:o + 2416]))); o += 2416
    return t, v[:3], v[3:], sine, sorted((z >> 3, x >> 2, y >> 2) for x, y, z in pts)[:120], balls, inks, text


@functools.lru_cache(None)
def offset(t):
    """-> the three offsets, the places in the sine, for frame t"""
    t0, o, s, sine, *_ = data(); o, s = list(o), list(s); step = (1, 2, 1)
    val = lambda: [sine[s[0]] >> 2, sine[s[1]] >> 2, sine[s[2]]]
    while t0 < t:
        s = [(a + b) & 511 for a, b in zip(s, step)]; o = [(a + b) & 65535 for a, b in zip(o, val())]; t0 += 1
    while t0 > t:
        o = [(a - b) & 65535 for a, b in zip(o, val())]; s = [(a - b) & 511 for a, b in zip(s, step)]; t0 -= 1
    return o, s


def bound(z):
    """z >> 3 -> how far x may be from the middle, in 4s"""
    return min(128, math.ceil(178 * (8 * z + 17) / 512 / 4) + 1)


def lz(z): return round(256 * math.log2(z + 10))
def lx(x): return round(256 * math.log2(max(abs(x), 1))) + 2304


LOGX = [lx(((v ^ 128) - 128) * 4 + k) - 0 for k in range(4) for v in range(256)]
EXPS = [int(2 ** (i / 256) + 1e-9) for i in range(2048)]


def first_point(t): return next((i for i, p in enumerate(data()[4]) if p[0] >= (-(offset(t)[0][2] >> 3) & 255)), 0)


def balls(t):
    """-> the frame's visible points, near to far: (size, left x, middle y, number)"""
    (ox, oy, oz), _ = offset(t); pts = data()[4]; th = -(oz >> 3) & 255
    i0 = next((i for i, p in enumerate(pts) if p[0] >= th), 0); out = []
    for g in range(15):
        z7 = pts[(i0 + 8 * g + 7) % 120][0] + (oz >> 3) & 255; b = bound(z7)
        for k in range(8):
            i = (i0 + 8 * g + k) % 120; zh, xh, yh = pts[i]; z = zh + (oz >> 3) & 255
            x = xh + (ox >> 2) - 128 & 255; y = yh + (oy >> 2) - 128 & 255
            if (x + b & 255) >= (2 * b - 1 & 255):
                continue
            l = lz(z * 8 + (oz & 7)); v = []
            for c, k2 in ((y, oy & 3), (x, ox & 3)):
                e = LOGX[k2 * 256 + c] - l; v.append(0 if e < 0 else EXPS[e] if e < 2048 else 999)
            vy, vx = v
            if vx >= 177 or vy == 999 or (y >= 128 and vy >= 141) or (y < 128 and 133 + vy >= 224):
                continue
            out.append((z >> 4, 143 - vx if x >= 128 else 144 + vx, 132 - vy if y >= 128 else 133 + vy, (i0 + 8 * g + k)))
    return out


def level(t):
    """-> how far the inks are, 0-15"""
    return max(0, min(15, t - 5110 - (t > 5114), CLEAR - t))


def ink(c, n, bg=0x104):
    return sum((lambda a, b: (a + int((b - a) * n / 15)) << s)(bg >> s & 15, c >> s & 15) for s in (8, 4, 0))


def plus(c):
    """0xRGB -> the ASIC's 0xGRB"""
    return (c >> 4 & 15) << 8 | (c >> 8) << 4 | c & 15


def pen(v):
    """a ball's pen -> the small ones' (1-3), by the nearest ink"""
    c = data()[6][v]; d = lambda a: sum(((a >> s & 15) - (c >> s & 15)) ** 2 for s in (8, 4, 0))
    return 0 if not v else 1 + min(range(3), key=lambda i: d(INKS[i]))


SHAPES = {0: (14, 1), 1: (12, 3), 2: (10, 5)}   # the small ones: a dot, 3 and 5 pixels: which ball, how large


def shape(c):
    i, n = SHAPES[c]; o = 7 - n // 2; return [[pen(v) for v in r[:n]] for r in data()[5][i][o:o + n]]


def small(s): return 0 if s >= DOT else 1 if s >= 12 else 2


def banded(t): return any(a - 10 <= t - 2 < e + 23 for a, e in TEXTS)


def soft(t, at, band=None):
    """-> the small balls of frame t: (class, left x, first line), as the cart draws them:
    without those that are sprites in frame at"""
    return numbered(t, at, band)[0]


@functools.lru_cache(400)
def numbered(t, at=None, band=None):
    """-> soft's list, their numbers"""
    at = t if at is None else at; num = []
    q = [v for v in balls(at) if v[0] < LAST][:SPRITES]; i0, i1 = first_point(at), first_point(t); out = []
    k = (q[-1][3] + 1 if q else i0) - i0 + (i0 - i1 + 60) % 120 - 60 + i1
    for s, x, y, i in balls(t):
        c = small(s); left = x
        if i < k or i >= i1 + 8 * GROUPS or not 10 <= y < 206 or not 0 <= left < 316 or (banded(t) if band is None else band) and 90 <= y < 112:
            continue
        out.append((c, left, y - c)); num.append(i)
    return out, num


def later(t, at, band=None, before=0):
    """-> where the small balls are drawn, in the picture's first frame: those that were there in the picture before (t - 2; before:
    that one's at, band, None: there was none) halfway from there (bub_r.asm); in the second frame they are where numbered() has them"""
    band = banded(t) if band is None else band; out = []
    was = {} if before is None else {i % 120: (x, y + c) for (c, x, y), i in zip(*numbered(t - 2, *(before or (t - 2, None))))}
    if before is not None: was.update({i: (x >> 1, y + 7) for i, (x, y, _) in ended(at).items() if 0 <= x < 632 and 10 <= y + 7 < 206})      # (it was a sprite)
    for (c, x, y), i in zip(*numbered(t, at, band)):
        y += c
        if i % 120 in was:                              # (one that left on one side and came on the other stays)
            a, b = was[i % 120]; a = (x >> 1) - (a >> 1); b = y - b >> 1; u, v = x - a, y - b
            if -16 <= a <= 16 and -16 <= b <= 16 and not (band and 90 <= v < 112): x, y = u, v
        out.append((x, y - c))
    return out


def mode1(px): return sum((v & 1) << 7 - i | (v >> 1) << 3 - i for i, v in enumerate(px))


# ---- the text: letters of 16 x 15 pixels, 3 inks for the original's 7
def tpen(v): return (0, 1, 1, 1, 2, 2, 3, 3)[v]


@functools.lru_cache(None)
def letters():
    glyphs, words = [], []
    for g, _ in data()[7]:
        w = []
        for c in range(20):
            q = bytes(mode1([tpen(v) for v in r[16 * c + 4 * k:][:4]]) for r in g for k in range(4))
            if q not in glyphs:
                glyphs.append(q)
            w.append(glyphs.index(q))
        words.append(w)
    return glyphs, words


def spans(s):
    """-> [(row, first pixel, after its last)] to write for the sprites' picture s: where it, the other one of its size or one a size larger has pixels: more is
    never there (a still larger one is cleared first: us_j)"""
    pics = data()[5]; k = s // 2 * 2; o = []
    for r in range(16):
        on = [x for q in range(max(0, k - 2), k + 2) for x in range(16) if pics[q][r][x]]
        if on: o.append((r, min(on), max(on) + 1))
    return o


def copies():
    """Their code, one for each size: HL = the pixels, D = the sprite's page"""
    return "".join(f"uc_{k}:\n" + "".join(f" ld e,{16 * r + a}\n rept {b - a}\n ldi\n endr\n" for r, a, b in spans(2 * k)) + " ret\n" for k in range(LAST // 2))


def gen():
    """The small balls' code, drawing and erasing, for each of a byte's four places."""
    o = ["; tools/hwbubbles.py: the small balls: HL = the lines' table at the first line, C = the byte, B = the screen; A, E, HL go",
         "ug_x: ld a,l", " add a,80", " ld l,a", " ld a,h", " adc a,0xC0", " ld h,a", " ret                        ; the next line is in the next row"]; tab = [[], []]
    for c in (1, 2):
        s = shape(c)
        for k in range(4):
            rows = [[mode1((([0] * k + r + [0] * 8)[:8])[4 * j:4 * j + 4]) for j in range(2)] for r in s]
            for erase in (0, 1):
                name = f"ug_{c}{k}{'e' if erase else 'd'}"; tab[erase].append(name); at = 0
                o.append(f"{name}:\n ld a,(hl)\n add a,c\n ld e,a\n inc h\n ld a,(hl)\n adc a,b\n ld h,a\n ld l,e" + ("\n ld e,0" if erase else ""))
                for j, r in enumerate(rows):
                    if j: o.append(" ld a,h\n add a,8\n ld h,a\n and 0x38\n call z,ug_x")
                    for i in sorted((i for i in (0, 1) if r[i]), key=lambda i: i != at):      # to and fro
                        if i != at: o.append(" inc hl" if i else " dec hl"); at = i
                        o.append(" ld (hl),e" if erase else f" ld (hl),{r[i]}")
                o.append(" ret")
    return "\n".join(o) + "\n", "ug_tab:\n" + "".join(f" defw {t}\n" for t in tab[0] + tab[1])


def main():
    _, _, _, sine, pts, pics, inks, _ = data(); m = bytearray(0x4000); at = lambda a, b: m.__setitem__(slice(a - 0xC000, a - 0xC000 + len(b)), b)
    for k, a in enumerate((Z, X, Y)):
        at(a, bytes(pts[i % 120][k] for i in range(256)))
    at(BND, bytes(bound(z) for z in range(256)))
    for k in range(8):
        t = [lz(z * 8 + k) for z in range(256)]; at(LZ + 256 * k, bytes(v & 255 for v in t)); at(LZ + 256 * (k + 8), bytes(v >> 8 for v in t))
    for k in range(4):
        t = LOGX[256 * k:][:256]; at(LX + 256 * k, bytes(v & 255 for v in t)); at(LX + 256 * (k + 4), bytes(v >> 8 for v in t))
    at(EXP, bytes(min(v, 255) for v in EXPS)); p = PICS; tab = "uc_tab:\n"
    for s in range(LAST):
        q = bytes(pics[s][r][x] for r, a, b in spans(s) for x in range(a, b)); tab += f" defw {p},uc_{s // 2}\n"; at(p, q); p += len(q)
    fade = p; at(p, b"".join(struct.pack("<10H", *[plus(ink(c, n)) for c in (*inks[1:], *INKS)]) for n in range(16))); p += 320
    sin = p; at(p, struct.pack("512b", *sine)); p += 512
    g, w = letters(); gl = p; at(p, b"".join(g)); p += 60 * len(g); words = p; at(p, bytes(v for q in w for v in q)); p += 40
    assert p <= 0x10000, hex(p)
    (o, s), k = offset(TAKE), {}
    (B / "bubd.bin").write_bytes(m); c, tb = gen(); (B / "bub_gen.inc").write_text(c); (B / "bub_tab.inc").write_text(tb + tab + copies())
    (B / "bub_n.inc").write_text("; tools/hwbubbles.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(
        BUB_PAGE=PAGE, BUB_R=ROMC, BUB_DOT=DOT, BUB_GR=GROUPS, BUB_ORG=ORG, BUB_N=OVL, BUB_AT=0xC000 + CODE, BUB_K=KEEP, BUB_TMP=ORG + OVL, BP_Z=Z, BP_X=X, BP_Y=Y, BP_BND=BND, BP_LZ=LZ, BP_LX=LX, BP_EXP=EXP, BP_FADE=fade, BP_SINE=sin,
        BP_GL=gl, BP_WORDS=words, BUB_T=START, BUB_T0=TAKE, O_NEAR=first_point(TAKE + 2) | [q for q in balls(TAKE + 2) if q[0] < LAST][:SPRITES][-1][3] + 1 << 8, BUB_END=END, BUB_CLR=CLEAR, BT_A1=TEXTS[0][0], BT_E1=TEXTS[0][1], BT_A2=TEXTS[1][0], BT_E2=TEXTS[1][1],
        O_X0=o[0], O_Y0=o[1], O_Z0=o[2], O_I0=s[0], O_I1=s[1], O_I2=s[2], TI_1=plus(TINKS[0]), TI_2=plus(TINKS[1]), TI_3=plus(TINKS[2])).items()))
    print(f"  the bubbles' page: tables up to {p:#x}, {len(g)} letters")


class Cpu:
    """The built code on the z80 module, a frame's two parts in turns: u_spr, the small balls."""
    def __init__(self, t):
        import z80
        self.s = s = {m[1]: int(m[2], 16) for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / "bubbles_o.sym").read_text(), re.M)}
        self.m = m = z80.Z80Machine(); m.set_memory_block(0, bytes(65536)); self.rom = bytearray((B / "bubd.bin").read_bytes()); r = (B / "bub_r.bin").read_bytes(); self.rom[ROMC - 0xC000:ROMC - 0xC000 + len(r)] = r; self.rom = bytes(self.rom); self.ram = bytearray(0x4000); self.hits = {}
        put = m.set_memory_block; put(ORG, (B / "bubbles_o.bin").read_bytes()); put(0xC000, self.rom); (o, k) = offset(t); self.wrote = []
        m.mark_addrs(0xC000, 0x4000, m.WRITE_MARK); m.set_write_callback(lambda a, v: self.wrote.append((a, v)))
        g = [s[f"ug_{c}{k}{e}"] for e in "de" for c in (1, 2) for k in range(4)]; put(s["U_TAB"], struct.pack("<16H", *g))
        put(s["V.OX"], struct.pack("<6H", *o, *k)); put(s["V.WOX"], struct.pack("<6H", *o, *k)); put(s["V.WOT"], struct.pack("<H", t)); put(s["V.OT"], struct.pack("<H", t)); put(s["U_LIST"], b"\xFF"); put(s["U_LIST"] + 256, b"\xFF")
        put(s["DM_S"], bytes((t + 128 & 255,)) * 120)      # (as after u_init)
        for i in range(16):
            put(s["U_SLOT"] + 8 * i + 5, b"\x0F\xFF\xFF")
        for y in range(8, 208):
            a = (y & 7) * 0x800 + (y - 8 >> 3) * 80; put(s["U_RLO"] + y, bytes((a & 255,))); put(s["U_RHI"] + y, bytes((a >> 8,)))

    def run(self, at, end):
        m, mem, n, s = self.m, self.m.memory, 0, self.s
        m.set_memory_block(0xBFEE, b"\x00\x3F"); m.sp = 0xBFEE; m.pc = s[at]; first = True
        for i in range(200000):
            pc = m.pc
            if not i % 23:                # an interrupt's return address and AF
                m.set_memory_block(m.sp - 4 & 65535, b"\xEE" * 4)
            if pc == 0x3F00 or pc == end and not first:
                return n
            first = False
            o = mem[pc]
            t = m.frame_tick; m.ticks_to_stop = 1; m.run(); t = (m.frame_tick - t) % 100000; k = t + 3 >> 2
            if o & 0xCF == 0xC5 or o in (0xDD, 0xFD) and mem[pc + 1] == 0xE5 or o & 0xC7 == 0xC0 and t == 11 or o == 0x10 and t == 8:
                k += 1
            n += k; self.hits[pc] = self.hits.get(pc, 0) + k
            while self.wrote:             # the ROM is still there
                a, v = self.wrote.pop(); self.ram[a - 0xC000] = v; m.set_memory_block(a, self.rom[a - 0xC000:][:1])
        raise RuntimeError(f"no end: {at}, pc {m.pc:04x}")

    def sprites(self, t):
        """u_spr -> NOPs, then the frame shown next (what it had made for t - 2), then halfway to t: {sprite: (x, first
        line, picture)}, the rules' lists, new pictures"""
        s, m, out = self.s, self.m, []
        for part in ("u_spr", "u_mid"):
            n = self.run(part, None); d = bytes(m.memory[s["U_MID"]:][:128]); w = lambda a: ((d[a] | d[a + 1] << 8) ^ 0x8000) - 0x8000; ls = []
            for k in ("V.MTOPL", "V.MBOTL"):
                q = bytes(m.memory[s[k]:][:12]); ls.append([(q[i] - 4) // 8 for i in range(0, 12, 2) if q[i + 1] == 0x60])
            on = [i for i in range(16) if d[8 * i + 4]] + ls[0]; assert len(set(on)) == len(on)
            out.append((n, {i: (w(8 * i), w(8 * i + 2), d[8 * i + 5]) for i in on}, ls, m.memory[s["V.MNUP"]]))
        return out

    def small(self, t):
        """the small balls for frame t, begun in t - 1 (V has t's or t - 1's offset) -> NOPs, the 200 lines of the screen drawn"""
        s, m = self.s, self.m; m.set_memory_block(s["S_RDY"], b"\0"); m.set_memory_block(s["G_T"], struct.pack("<H", t - 1)); n = self.run("um_1", s["um_7"])
        d = bytes(m.memory[:0xC000]) if m.memory[s["S_SCR"]] else bytes(self.ram)
        return n, [d[(y & 7) * 0x800 + (y - 8 >> 3) * 80:][:80] for y in range(8, 208)]

    def second(self):
        """its second frame -> NOPs, the lines"""
        s, m = self.s, self.m; scr = m.memory[s["S_SCR"]]; m.set_memory_block(s["bi_sh"] + 1, bytes((0 if scr else 0x30,))); m.set_memory_block(s["DM_V"], bytes((1, 0))); r = ROMC; self.s["mv"] = r
        self.run("mv", None); n = self.run("mv", None); d = bytes(m.memory[:0xC000]) if scr else bytes(self.ram)
        return n, [d[(y & 7) * 0x800 + (y - 8 >> 3) * 80:][:80] for y in range(8, 208)]


def shown(t, at, band=None, text=True, second=False, before=0, txt=None):
    """-> the 200 lines of the small balls (band: none on the text's lines) and the text of frame t"""
    a = [bytearray(80) for _ in range(208)]; g, words = letters()
    def ball(c, x, y, on=1):
        for j, r in enumerate(shape(c)):
            q = mode1(([0] * (x & 3) + r + [0] * 8)[:4]), mode1(([0] * (x & 3) + r + [0] * 8)[4:8])
            for i in (0, 1):
                if q[i]:
                    a[y + j][(x >> 2) + i] = q[i] if on else 0
    all_ = [(c, (x, y), q) for (c, x, y), q in zip(soft(t, at, band), later(t, at, band, before))]
    for c, _, q in all_:                             # in turns, as the code has them: one over the other
        if c: ball(c, *q)
        else: a[q[1]][q[0] >> 2] = 0x80 >> (q[0] & 3)
    if second:
        for c, p, q in all_:
            if c and p != q: ball(c, *q, 0); ball(c, *p)
    go = [(p, q) for c, p, q in all_ if not c]
    if second:                                       # one after the other: gone, there
        for (x, y), (u, v) in go: a[v][u >> 2] = 0; a[y][x >> 2] = 0x80 >> (x & 3)
    t = t if txt is None else txt
    for w, (b, e) in zip(words, TEXTS):
        if text and b <= t < e:
            for i in range(min(20, (t - b) // 2 + 1)):
                for r in range(15):
                    a[94 + r][4 * i:4 * i + 4] = g[w[i]][4 * r:4 * r + 4]
    return [bytes(r) for r in a[8:]]


def ended(s):
    """-> {point: (x, first line, picture)}: those that are sprites in frame s - 2 and none in s, in the frame between: halfway to where the point is then"""
    then = near(s) if s > TAKE else {}; at = {i % 120: (2 * x, y - 7) for _, x, y, i in balls(s)}
    return {i: ((p[0] + at[i][0]) >> 1, (p[1] + at[i][1]) >> 1, p[2]) for i, p in (near(s - 2) if s - 2 > TAKE else {}).items() if i not in then and i in at and p[2] >= 6}


def between(now, then, s):
    """the sprites of the frame between two of near()'s (then: frame s's): halfway; what is no sprite then: ended(), or it stays, if it is far"""
    out = ended(s)
    return [((p[0] + q[0]) >> 1, (p[1] + q[1]) >> 1, p[2]) if (q := then.get(i)) else out.get(i, p) for i, p in now.items() if i in then or p[2] >= 6]


def near(t):
    return {i % 120: (2 * x, y - 7, s) for s, x, y, i in [q for q in balls(t) if q[0] < LAST][:SPRITES]}


def part(span):
    a, e = span; cpu = Cpu(a - 2); T, bad, say, ups, was = [], 0, [], 0, None; later_ = []
    for t in range(a, e, 2):              # (first of all it shows nothing: t - 2 is not made yet)
        frames = cpu.sprites(t); ups += frames[0][3]; assert not frames[1][3]; now, then = near(t - 2), near(t); N = [f[0] for f in frames]
        mid = between(now, then, t)
        for u, (_, got, (top, bot), _), want in zip((t - 2, t - 1), frames, (now.values(), mid)):
            same = lambda q: (*q[:2], q[2] | 1); g, w = [same(q) for q in got.values()], [same(q) for q in want]; err = [q for q in g if q not in w]; lost = [q for q in w if q not in g]
            rows = lambda on, f: set(on) == {i for i, q in got.items() if f(q[1])}
            if t > a + 8 and (err or len(lost) > 1) or not rows(top, lambda y: y < 4) or not rows(bot, lambda y: y >= 202):
                bad += 1; say.append(f"  frame {u}: sprites: not in the model {err}, missing {lost}, rules {top} {bot}")
        for u in (t + 1,):                # begun in the frame after u_spr's
            old = was[1:] if was and was[0] == u - 2 else None
            cpu.m.set_memory_block(cpu.s["V.BAND"], bytes((banded(u),))); k, pic = cpu.small(u); ref = shown(u, t, before=old, txt=u + 1); d = [y + 8 for y in range(200) if pic[y] != ref[y]]
            if any(b - 15 <= u < b + 1 or c - 2 <= u < c + 26 for b, c in TEXTS):
                d = [y for y in d if not 88 <= y < 114]    # the last dots there, the clearing
            if d and u > a + 5:
                bad += 1; say.append(f"  frame {u}: {len(d)} lines of the small ones wrong: {d[:8]}")
            k2, pic = cpu.second(); ref = shown(u, t, second=True, before=old, txt=u + 1); d = [y + 8 for y in range(200) if pic[y] != ref[y]]; was = u, t, banded(u)
            if any(b - 15 <= u < b + 1 or c - 2 <= u < c + 26 for b, c in TEXTS): d = [y for y in d if not 88 <= y < 114]
            if d and u > a + 5: bad += 1; say.append(f"  frame {u}, a frame later: {len(d)} lines wrong: {d[:8]}")
            later_.append(k2)
            T.append((*N, k))
    return bad, say[:6], T, ups, cpu.hits, later_


def full(guard=True):
    """An interrupt that has had no time leaves an old FAR: at worst every point is a small ball.  The balls' list has room for 42, the
    dots after it for 63: neither may run into the other (the next clearing jumps by what is there) -> what is wrong, most of each"""
    say, most = [], [0, 0]
    for a in (5150, 5250, 5349, 5469, 5560):
        cpu = Cpu(a); s, m = cpu.s, cpu.m
        if not guard:
            m.set_memory_block(s["um_c"] + 5, b"\0\0")
        try:
            for u in range(a + 1, a + 9):
                m.set_memory_block(s["V.I0"], bytes((0, 0))); cpu.small(u)
                for at in (s["U_LIST"], s["U_LIST"] + 256):
                    q = bytes(m.memory[at:][:128]); n = next((i for i in range(43) if q[3 * i:3 * i + 1] == b"\xFF"), None)
                    if n is None:
                        say.append(f"  frame {u}: the small balls' list has no end")
                    else:
                        most[0] = max(most[0], n)
                most[1] = max(most[1], *m.memory[s["V.ND"]:][:2])
        except (RuntimeError, KeyError) as e:
            say.append(f"  from frame {a}: {e}")
    return say, most


def copied():
    """every picture over every one that can be there -> what is wrong, NOPs of each size"""
    cpu = Cpu(5200); s, m = cpu.s, cpu.m; pics = [b"".join(p) for p in data()[5]]; bad, cost = [], {}
    for q in range(LAST):
        for was in (*range(max(0, q // 2 * 2 - 2), 16), None):      # None: one still larger, or anything: cleared first
            m.set_memory_block(0x4500, pics[was] if was is not None else bytes(range(256))); m.set_memory_block(s["V.MNUP"], b"\1"); m.set_memory_block(s["V.MUPQ"], bytes((0x45, q | (was is None) << 7)))
            n = cpu.run("u_pics", None)
            if was is not None: cost[q // 2] = n
            if bytes(m.memory[0x4500:0x4600]) != pics[q]: bad.append(f"  picture {q} over {was}: wrong")
    return bad, cost


def check():
    import multiprocessing
    with multiprocessing.Pool(2) as pool:
        R = pool.map(part, [(START, 5180), (5180, 5400), (5400, 5520), (5520, 5645)], 1)
    err, cost = copied(); print(*err[:6], sep="\n", end="\n" if err else ""); print("  a new sprite picture, by size:", *cost.values(), "NOPs")
    say, most = full(); print(*say[:4], sep="\n", end="\n" if say else ""); print(f"  every point a small ball: {most[0]} in the list (room for 42), {most[1]} dots (63)")
    bad = len(err) + len(say) + (most[1] > 63) + sum(r[0] for r in R); T = [t for r in R for t in r[2]]
    for r in R:
        print(*r[1], sep="\n", end="\n" if r[1] else "")
    for name, i in (("the sprites", 0), ("the frame between", 1), ("the small balls", 2)):
        v = sorted(t[i] for t in T); print(f"  {name}: median {v[len(v) // 2]} NOPs, 95 % {v[len(v) * 95 // 100]}, most {v[-1]}")
    v = sorted(q for r in R for q in r[5]); print(f"  the dots a frame later: median {v[len(v) // 2]} NOPs, most {v[-1]}")
    print(f"  {len(T)} pictures; {sum(r[3] for r in R) / (5645 - START):.2f} new sprite pictures a frame"); print("[hwbubbles] VERIFIED" if not bad else f"[hwbubbles] DIVERGED ({bad} frames)")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(check() if "check" in sys.argv else main())
