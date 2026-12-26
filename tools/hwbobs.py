#!/usr/bin/env python3
"""[hwbobs]: Hardwired's shade bobs and their text (data/bobs/bobs.xz, by
tools/amiga/bobs_frames.py) -> build/bobs_c.bin (the discs' code), bobs_t.bin
(tables, script), bobs_n.inc for src/hw/bobs.asm.  After hwzoom.py: it says where.

The original adds 1 to the level (0-31) of every pixel under a disc of 31 x 31,
about nine discs a frame, one screen.  Here: mode 0, 16 levels, half the discs:
its colours at half the steps, for half the CPU.  Which half: every second disc,
or every second group - what comes nearer to the original's picture in a round.
(All discs, each on every other line, is nearer on average but striped.)

A disc is unrolled code: for 4 pixel positions in a byte, with "inc l", and for
2 with "inc hl": discs over a 256-byte page's end.  A byte: ld e,(hl) : ld a,(de) : ld (hl),a, D = the table: right pixel,
both, left pixel.  Lines go right and left in turns.  Row by row the table ROWS
(code, first byte, D) lets a disc be cut where the screen's two parts meet.

Lines: 0-2 black, 3 the white rule, 4-216 the field, 217 the rule, then the text
in mode 1.  Lines 0-199 are at 0xC000, the rest at 0x4000 (split screen).

Tables, 0x9000 on: right / both / left, X, Y, line addresses (low, high), ROWS,
the crossing column by a disc's top line + the shapes' code addresses.
Displays: 32 bytes each: R12, the first split line, then events for the raster
interrupt: type (1 split, 2 the field starts, 4 it ends, 0 line 255), split
line, address (high, low), scroll, the next interrupt's line.

The script, a record a frame: discs (0-15) | flags, then what they say:
  0x20 display: its number      0x80 a round: the first group - a step, a group's step, a disc's
                                (Y, Y, X, X each), then twice (groups in turns) what is
                                added to the group's start, discs; 16 inks
  0x10 text: how many, then line, x, bytes (0x80: clear), data
  0x40 clear: how many, then end address, bytes / 16"""
import lzma
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
A0, T0, TEND = 4304, 2016, 2738           # the original's frames - ours; the first picture, the end
BUDGET = 9750                             # NOPs a frame for text, clearing, discs
TOP = 13                                  # the original's row of line 0
ROUNDS = [(6339.5, 9.54, 6473, 0), (6494, 7.0, 6654, 1), (6675, 8.46, 6849, 1), (6869.5, 9.6, 7018, 0)]
#         first disc, discs a frame (measured), the last frame before it slides down, every second group / disc
TABS, INC, XT, YT, LLO, LHI, ROWS, COL, SHT = 0x9000, 0x9000, 0x9300, 0x9400, 0x9500, 0x9600, 0x9700, 0x9A00, 0x9AE0
WID = [7, 13, 17, 19, 21, 23, 25, 27, 27, 29, 29, 29] + [31] * 7
WID += WID[:12][::-1]
SPL_ORG, SPL_N, SPL_GO = 0x9191, 0x36F, 16  # spl.asm: where, how long, its start
GREY = {0: 0, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 2, 10: 2, 11: 2, 12: 3, 13: 3, 14: 3, 15: 3}
TXT = (0x000, 0x777, 0xAAA, 0xFFF)
ENC = [(p & 1) << 7 | (p >> 1 & 1) << 3 | (p >> 2 & 1) << 5 | (p >> 3) << 1 for p in range(16)]
DEC = {ENC[p] | ENC[q] >> 1: (p, q) for p in range(16) for q in range(16)}


def ink(c):
    return bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15))


def leave(text, a, b, step=4):
    """The changes [(time, x, line, bytes, 2 pixels a byte x 8 lines)] from a to b push a caption out downwards, a row every
    4th frame: old lines in a wrong place, too short to read.  Here its rows are wiped instead"""
    rows = {}
    for t, x, y, w, px in text:
        if t < a:
            r = rows.setdefault(y, [bytearray(160) for _ in range(8)])
            for i in range(8):
                r[i][2 * x:2 * (x + w)] = px[2 * w * i:2 * w * (i + 1)]
    new = []
    for y, r in sorted(rows.items()):
        lit = [i // 2 for q in r for i, v in enumerate(q) if v]
        if lit:
            w = max(lit) - min(lit) + 1; new.append((a + step * len(new), min(lit), y, w, bytes(16 * w)))
    assert new; return sorted([e for e in text if not a <= e[0] <= b] + new, key=lambda e: e[0])


def load():
    d = lzma.decompress((ROOT / "data/bobs/bobs.xz").read_bytes()); assert d[:4] == b"HWB1"
    X, Y, p = d[4:260], d[260:516], 516
    rec = [(d[p + 9 * k:p + 9 * k + 4], d[p + 9 * k + 4:p + 9 * k + 8], d[p + 9 * k + 8]) for k in range(4)]; p += 36
    pal = [struct.unpack_from("<32H", d, p + 64 * k) for k in range(4)]; p += 256
    p += 4 + 16000 * struct.unpack_from("<H", d, p + 2)[0]
    n, = struct.unpack_from("<H", d, p); p += 2; text = []
    for _ in range(n):
        t, x, y, w, h = struct.unpack_from("<H4B", d, p); p += 6
        text.append((t, x, y - 3 + 221, w, d[p:p + w * h * 2])); p += w * h * 2
    text = [(t, x - 2 * (t < 2021), y, w, q) for t, x, y, w, q in text if t != 2021]    # (the original's first two letters jump)
    text = leave(leave(leave(text, 2131, 2139), 2288, 2292), 2740, 2740, 0)
    # the records' order is a, b, c, d = Y, Y, X, X as in the original's d3, d4, d5, d6
    return X, Y, rec, [[q[2 * i] for i in range(16)] for q in pal], text


def addr(y):
    return 0xC000 | (y & 7) << 11 | (y >> 3) * 80 if y < 200 else 0x4000 | (y & 7) << 11 | ((y >> 3) - 25) * 80


def span(ph, i):
    """Mode 0 pixels, from the disc's byte on, of the disc's line i."""
    l = 15 - WID[i] // 2 + ph
    return (l + 1) // 2, (l + WID[i] - 1) // 2


def shape(org, ph, slow, back):
    """-> code, [(address, first byte, D)] by row, NOPs [to the row, whole], the last three for the plan."""
    code, rows, nops, d, dirn = bytearray(), [], 8, None, 1
    at = None
    for i in range(31):
        a, b = span(ph, i)
        todo = [(x, 1 + (x == a >> 1 and a & 1) * -1 + (x == b >> 1 and not b & 1)) for x in range(a >> 1, (b >> 1) + 1)]
        todo = todo[::dirn]
        if i:
            dx = todo[0][0] - at
            code += b"\x01" + struct.pack("<H", 0x0800 + dx & 0xFFFF) + b"\x09\x30\x04\x01\x50\xC0\x09"
            nops += 9.6
        else:
            code += b"\x01" + struct.pack("<H", todo[0][0]) + b"\x09\x16" + bytes(((INC >> 8) + todo[0][1],)); d = todo[0][1]
        rows.append((org + len(code), todo[0][0], (INC >> 8) + d))
        for k, (x, t) in enumerate(todo):
            if t != d:
                code += {1: b"\x14", -1: b"\x15"}.get(t - d, b"\x16" + bytes(((INC >> 8) + t,))); nops += 1 + (abs(t - d) > 1); d = t
            code += b"\x5E\x1A\x77"; nops += 6
            if k + 1 < len(todo):
                code += {(1, 0): b"\x2C", (-1, 0): b"\x2D", (1, 1): b"\x23", (-1, 1): b"\x2B"}[dirn, slow]; nops += 1 + slow
        at = todo[-1][0]; dirn = -dirn
    code += b"\xC3" + struct.pack("<H", back)
    return bytes(code), rows, nops + 3


class Bobs:
    def __init__(self, org=0, back=0):
        self.X, self.Y, self.rec, self.pal, self.text = load()
        self.code, self.rows, self.nops, self.sht = bytearray(), [], [], []
        for s, ph in [(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 2)]:
            c, r, n = shape(org + len(self.code), ph, s, back)
            self.sht.append(org + len(self.code)); self.code += c; self.rows.append(r); self.nops.append(n)

    # ---- tables
    def tables(self):
        up = lambda p: p + 1 & 15
        tab = [bytes(f(*DEC[v]) for v in range(256)) for f in
               (lambda l, r: ENC[l] | ENC[up(r)] >> 1, lambda l, r: ENC[up(l)] | ENC[up(r)] >> 1, lambda l, r: ENC[up(l)] | ENC[r] >> 1)]
        out = b"".join(tab) + self.X + self.Y + bytes(addr(y) & 255 for y in range(256)) + bytes(addr(y) >> 8 for y in range(256))
        for r in self.rows:
            out += b"".join(struct.pack("<HBB", *v) for v in r).ljust(128, b"\0")
        out += bytes(self.col(y) for y in range(224)) + struct.pack(f"<{len(self.sht)}H", *self.sht)
        return out.ljust(0xB00, b"\0")

    @staticmethod
    def col(y):
        """The first column at a page's start in the rows a disc at this line is on (160: none)."""
        c = [256 - (r * 80 & 255) for r in range(y >> 3, min(25, (y + 30 >> 3) + 1)) if r * 80 & 255 > 176]
        return c[0] if c else 160

    def round(self, k):
        """The script's record of round k, without the inks."""
        f, s, n = self.rec[k]; two = lambda v, m: bytes(a * m & 255 for a in v)
        if ROUNDS[k][3]:
            return bytes(4) + f + two(s, 2) + two(s, -1) + bytes((n + 1 >> 1,)) + bytes(4) + bytes((n >> 1,))
        return two(f, -1) + two(f, 2) + s + (bytes(4) + bytes((n,))) * 2

    def discs(self, rec):
        """The discs of a round: x, line, shape, NOPs."""
        g, f, s = rec[:4], rec[4:8], rec[8:12]; alt = [(rec[p:p + 4], rec[p + 4]) for p in (12, 17)]
        while True:
            g = [a + b & 255 for a, b in zip(g, f)]; o, n = alt[0]; alt.reverse()
            v = [a + b & 255 for a, b in zip(g, o)]
            for i in range(n):
                v = [a + b & 255 for a, b in zip(v, s)]
                x, y = self.X[v[2]] + self.X[v[3]], self.Y[v[0]] + self.Y[v[1]] + 18 - TOP
                t = self.col(y) - (x >> 2) - 1 & 255
                sh = 4 + (x >> 1 & 1) if t < 8 or 240 <= t < 248 else x & 3
                cost = self.nops[sh] + 125 + (110 if not i else 0) + (0 if y < 170 else 330 if y <= 177 else 450)
                yield x, y, sh, cost

    # ---- what is shown: display 0 = the image, 1 = the blank screen, 2 ... = sliding down by SLIDE[i]
    SLIDE = [k * (k + 1) // 2 for k in range(1, 21)]

    def shown(self, i):
        if i < 2:
            return None
        s = self.SLIDE[i - 2]
        return {1: 0, 3: 4, 210: 0}.get(s, s)     # (the interrupts would be too close)

    def displays(self):
        low = 0x1000                      # the CRTC's address of line 200
        end = [4, 216, (low + 80) >> 8, (low + 80) & 255, 0, 255, 0, 0, 0, 0, 0, 1]
        out = []
        for i in range(2 + len(self.SLIDE)):
            s = self.shown(i)
            if not s:
                e = [(0x30, 0)[i & 1 if i < 21 else 1], 199, 2, 0, 0, 0, 0, 214] + end
            else:
                ev = [(4 + s, 0x3000)] * (4 + s < 213) + [(200 + s, low)] * (s < 13); e = [0, 0, 2, 0, 0, 0, 0]
                for l, a in ev:
                    e += [l - 3, 1, l - 1, a >> 8, a & 255, (-s & 7) << 4]
                e += [214] + end
            assert len(e) <= 32
            out.append(bytes(e).ljust(32, b"\0"))
        return b"".join(out)

    # ---- the plan
    @staticmethod
    def chunks(page, lines, r0=0):
        """Lines cleared: [(end address, bytes / 16)]; the rules' lines and above stay."""
        out = []
        for l in range(8):
            ys = [y for y in lines if y & 7 == l and (page or y < 200)]
            for part in ([y for y in ys if y < 200], [y for y in ys if y >= 200]):
                if part:
                    a, b = min(part), max(part)
                    out.append((page and addr(b) + 80 or (addr(b) & 0x3FFF) + 80, 5 * ((b - a) // 8 + 1)) if part[0] < 200
                               else (addr(b) + 80, 5 * ((b - a) // 8 + 1)))
        return out

    def plan(self, hid):
        """-> the frames' records as dicts; frame T0 + i is where record i shows."""
        N = TEND - T0; R = [dict(n=0, free=BUDGET, text=[], clear=[], disc=[]) for _ in range(N)]
        A = lambda f: f - A0 - T0         # the original's frame -> which record's work is in it
        first = lambda t: max(3, t - T0 - 1)
        for t, x, y, w, px in self.text:
            if first(t) >= N:             # hwspline.py's
                continue
            r = R[first(t)]; rows = [px[2 * w * i:2 * w * (i + 1)] for i in range(8)]
            data = b"".join(self.mode1(v) for v in rows)
            r["text"].append((y, x, w | (0 if any(data) else 0x80), b"" if not any(data) else data))
            r["free"] -= 8 * (6 * w + 62) + 60
        def clear(i, todo, most=1 << 30):
            """From record i on, in what is left; -> the first record after it."""
            todo = list(todo)
            while todo:
                a, n = todo[0]; k = min(n, 125, (R[i]["free"] - 1000) // 53)     # (a frame that ends late shows the slide's last step again)
                if k > 2 or k == n:
                    R[i]["clear"].append((a, k)); R[i]["free"] -= 53 * k + 60; todo.pop(0)
                    if k < n:
                        todo.insert(0, (a - 16 * k & 0xFFFF, n - k))
                else:
                    i += 1
            return i + 1
        img, low = range(4, 200), range(200, 217)
        # the box's last screens: one is on, all inks blue; the other gets clear, comes on, then that one
        for i in range(3):
            R[i]["free"] = 0              # (the tables are copied, the text's rows cleared)
        both = [(0xC000, 0xC000), (0, 0)] if not hid else [(0, 0), (0xC000, 0xC000)]
        i = 3
        for n, (page, _) in enumerate(both):
            c = [(page + 0x800 * (l + 1), 3) for l in range(8)]       # (what is between the rows' end and the 2K's)
            c += self.chunks(page, img) + (self.chunks(0xC000, low) if not n else [])
            i = clear(i, c)
            if not n:
                R[i]["show"] = 0 if page else 1; R[i]["round"] = 0; i += 1
        ready = i
        if not R[i].get("show") and both[1][0]:
            R[i]["show"] = 0
        for k, (a, rate, end, _) in enumerate(ROUNDS):
            rate /= 2
            i0 = max(int(A(a)), ready); gen = self.discs(self.round(k)); nxt = next(gen); n = 0
            slide = A(end)                # the last frame before the first step down
            for s in range(20):
                R[slide + s]["show"] = 2 + s
            stop = slide + 16             # the last lines go without new discs: time to clear
            if k:
                R[i0 - 1]["round"] = k
            lag = 0
            for i in range(i0, stop):
                want = rate * (i + 1 - A(a)); r = R[i]
                while n < want and nxt[3] <= r["free"] and len(r["disc"]) < 15:
                    r["disc"].append(nxt); r["free"] -= nxt[3]; n += 1; nxt = next(gen)
                lag = max(lag, want - n)
            self.lag.append((n, round(lag, 1), round(want - n, 1)))
            # what has gone below the field: rows from the bottom up
            R[slide + 20]["show"] = 1
            i = stop; r1 = 200
            for s in range(16, 21):
                vis = 213 - (self.SLIDE[s] if s < 20 else 213)      # image lines still seen in the frame after this one
                r0 = max(4, (vis + 4 + 7) // 8 * 8 if vis > 0 else 4)
                if s == 16:
                    clear_l = self.chunks(0xC000, low)
                    i = max(i, clear(stop, clear_l) - 1)
                if r0 < r1:
                    i = max(i, stop + s - 16); i = clear(i, self.chunks(0xC000, range(r0, r1))) - 1; r1 = r0
            ready = i + 1
            if k < 3:
                R[ready]["show"] = 0
                for j in range(slide + 21, ready):
                    R[j].pop("show", None)
            self.ready.append(ready - A(ROUNDS[k + 1][0]) if k < 3 else 0)
            ready += 1
        return R

    @staticmethod
    def mode1(px):
        p = [GREY[v] for b in px for v in (b >> 4, b & 15)]
        # (two source pixels a nibble: the capture is one nibble a pixel)
        return bytes(sum((v & 1) << 7 - j | (v >> 1) << 3 - j for j, v in enumerate(p[i:i + 4])) for i in range(0, len(p), 4))

    def script(self, hid):
        self.lag, self.ready = [], []
        self.R = self.plan(hid); out = bytearray()
        for r in self.R:
            r["n"] = len(r["disc"])
            f = r["n"] | 0x10 * bool(r["text"]) | 0x20 * ("show" in r) | 0x40 * bool(r["clear"]) | 0x80 * ("round" in r)
            assert f != 0xFF
            out.append(f)
            if "show" in r:
                out.append(r["show"])
            if "round" in r:
                out += self.round(r["round"]) + b"".join(ink(c) for c in self.pal[r["round"]])
            if r["text"]:
                out.append(len(r["text"]))
                for y, x, w, d in r["text"]:
                    out += bytes((y, x, w)) + d
            if r["clear"]:
                out.append(len(r["clear"]))
                for a, n in r["clear"]:
                    out += struct.pack("<HB", a & 0xFFFF, n)
        return bytes(out) + b"\xFF"

    # ---- what the machine makes of it
    def play(self, script, disp, steps=()):
        """Yields (frame, 256 lines as (mode, 80 bytes), field inks) as seen in that frame; for the frames in
        steps also before each disc (one screen: the beam may pass between two)."""
        ram = bytearray(65536); p = 0; show = None; inks = [0x104] * 16; t = T0; gen = None
        for y in (3, 217):
            ram[addr(y):addr(y) + 80] = b"\xFF" * 80
        ram[addr(3) & 0x3FFF:(addr(3) & 0x3FFF) + 80] = b"\xFF" * 80
        yield t, self.screen(ram, disp, show), inks
        while script[p] != 0xFF:
            f = script[p]; p += 1; t += 1
            if f & 0x20:
                show = script[p]; p += 1
            if f & 0x80:
                gen = self.discs(script[p:p + 22]); q = script[p + 22:p + 54]; p += 54
                inks = [(q[2 * i] >> 4) << 8 | q[2 * i + 1] << 4 | q[2 * i] & 15 for i in range(16)]
            if f & 0x10:
                n = script[p]; p += 1
                for k in range(n):
                    if t in steps and k:
                        yield t, self.screen(ram, disp, show), inks
                    y, x, w = script[p:p + 3]; p += 3
                    d = bytes((w & 127) * 8) if w & 128 else script[p:p + w * 8]; p += 0 if w & 128 else w * 8; w &= 127
                    for i in range(8):
                        ram[addr(y + i) + x:addr(y + i) + x + w] = d[w * i:w * i + w]
            if f & 0x40:
                n = script[p]; p += 1
                for _ in range(n):
                    a, k = struct.unpack_from("<HB", script, p); p += 3
                    for i in range(1, 16 * k + 1):
                        ram[a - i & 0xFFFF] = 0
            for _ in range(f & 15):
                if t in steps:            # (before the first one too: the display is the new one by then)
                    yield t, self.screen(ram, disp, show), inks
                x, y, sh, _ = next(gen)
                ph = x & 3 if sh < 4 else x & 2
                for i in range(31):
                    a, b = span(ph, i); o = addr(y + i) + (x >> 2)
                    for m in range(a, b + 1):
                        v = list(DEC[ram[o + (m >> 1)]]); v[m & 1] = v[m & 1] + 1 & 15; ram[o + (m >> 1)] = ENC[v[0]] | ENC[v[1]] >> 1
            yield t, self.screen(ram, disp, show), inks

    @staticmethod
    def screen(ram, disp, show):
        """What the CRTC and the interrupts make of the RAM."""
        if show is None:                  # the first ones: the field is blue, whatever the screen holds
            blank = [(1, bytes(80))] * 3 + [(1, b"\xFF" * 80)] + [(0, bytes(80))] * 213
            return blank + Bobs.screen(ram, disp, 0)[217:]
        e = disp[32 * show:32 * show + 32]; rows = []
        ma, v, on, mode = e[0] << 8, 0, {e[1] + 1: (0x1000, 0)} if e[1] else {}, 1
        k, modes = 2, {}
        while e[k]:
            if e[k] & 5:
                on[e[k + 1] + 1] = e[k + 2] << 8 | e[k + 3], e[k + 4] >> 4
            if e[k] & 6:
                modes[4 if e[k] == 2 else 217] = 0 if e[k] == 2 else 1
            k += 6
        for y in range(256):
            if y in on:
                ma, v = on[y]
            mode = modes.get(y, mode); ra = y + v & 7
            a = (ma >> 12) << 14 | ra << 11
            rows.append((mode, bytes(ram[a + ((ma & 0x3FF) * 2 + i & 0x7FF)] for i in range(80))))
            if ra == 7:
                ma += 40
        return rows


def rgb(rows, inks):
    """The 256 lines as 320 colours each."""
    out = []
    for mode, b in rows:
        if mode:
            out.append([TXT[(v >> 7 - i & 1) | (v >> 3 - i & 1) << 1] for v in b for i in range(4)])
        else:
            out.append([inks[p] for v in b for p in DEC[v] for _ in (0, 1)])
    return out


def params():
    t = (ROOT / "build/zoom_n.inc").read_text()
    return {k: int(v) for k, v in re.findall(r"(\w+)\s+equ (\d+)", t)}


def join(out):
    """zoom.asm, the zooms and the box, bobs.asm, its tables -> the pages from 85 on."""
    P = params(); f = lambda n: (ROOT / "build" / n).read_bytes()
    d = bytearray(f("zoom_o.bin").ljust(P["ZM_HEAD"], b"\0") + f("zoom.bin"))
    a = (P["BOB_PAGE"] - P["ZM_PAGE"]) * 0x4000 + P["BOB_AT"] - 0xC000; o = f("bobs_o.bin")
    d += bytes(max(0, (P["BOB_PAGE"] + 1 - P["ZM_PAGE"]) * 0x4000 - len(d)))
    assert not any(d[a:a + P["BOB_N"]]) and len(o) <= P["BOB_N"]
    d[a:a + len(o)] = o
    d += f("bobs_t.bin") + f("splz.bin")   # the B-splines' drawing code, packed; the next page: their overlay, script
    d += bytes((P["BOB_PAGE"] + 2 - P["ZM_PAGE"]) * 0x4000 - len(d)) + f("spl_o.bin").ljust(SPL_N, b"\0") + f("spls.bin")
    assert len(d) <= (P["BOB_PAGE"] + 3 - P["ZM_PAGE"]) * 0x4000
    d += bytes((P["BOB_PAGE"] + 3 - P["ZM_PAGE"]) * 0x4000 - len(d))          # the glenz vectors' page (hwglenz.py)
    d += f("glenz_o.bin").ljust(int(re.search(r"GLZ_N equ (\d+)", f("glz_p.inc").decode())[1]), b"\0") + f("glzp.bin")
    (ROOT / out).write_bytes(d)
    return 0


def run(code, org, at, stop, ram, hl):
    """The discs' code on the few opcodes it has -> NOPs."""
    pc, a, f, n = at, 0, 0, 0; b, d, e = 0, 0, 0
    while pc != stop:
        o = code[pc - org]; w = int.from_bytes(code[pc - org + 1:pc - org + 3], "little"); pc += 1
        if o == 0x01: b = w; pc += 2; n += 3
        elif o == 0x09: f = hl + b > 0xFFFF; hl = hl + b & 0xFFFF; n += 3
        elif o == 0x30: pc += 1 + (0 if f else w & 255); n += 2 if f else 3
        elif o == 0x16: d = w & 255; pc += 1; n += 2
        elif o in (0x14, 0x15): d += 1 if o == 0x14 else -1; n += 1
        elif o == 0x5E: e = ram[hl]; n += 2
        elif o == 0x1A: a = ram[d << 8 | e]; n += 2
        elif o == 0x77: ram[hl] = a; n += 2
        elif o in (0x2C, 0x2D): hl = hl & 0xFF00 | hl + (1 if o == 0x2C else -1) & 255; n += 1
        elif o in (0x23, 0x2B): hl = hl + (1 if o == 0x23 else -1) & 0xFFFF; n += 2
        elif o == 0xC3: pc = w; n += 3
        else: raise ValueError(hex(o))
    return n


def check(b, org, back):
    """Every shape's code at many places: the disc, nothing else; the plan's NOPs."""
    bad = n = 0; tab = b.tables(); most = 0
    for y in range(4, 170, 3):
        for x in range(y % 5, 289, 5):
            t = b.col(y) - (x >> 2) - 1 & 255; slow = t < 8 or 240 <= t < 248
            sh = 4 + (x >> 1 & 1) if slow else x & 3; ph = x & 2 if slow else x & 3
            ram = bytearray(65536); ram[TABS:TABS + len(tab)] = tab
            for i in range(0xC000, 0x10000, 7):
                ram[i] = ENC[i % 16] | ENC[i // 7 % 16] >> 1
            want = bytearray(ram)
            for i in range(31):
                p, q = span(ph, i)
                for m in range(p, q + 1):
                    a = addr(y + i) + (x >> 2) + (m >> 1); v = list(DEC[want[a]]); v[m & 1] = v[m & 1] + 1 & 15; want[a] = ENC[v[0]] | ENC[v[1]] >> 1
            k = run(b.code, org, b.sht[sh], back, ram, addr(y) + (x >> 2)); n += 1
            bad += ram != want; most = max(most, k - b.nops[sh])
    print(f"  {n} discs drawn by the code itself: {bad} wrong; at most {most:.0f} NOPs over the plan's")
    return not bad and most <= 12


def main():
    P = params(); B = ROOT / "build"
    org, back = P["BOB_OVL"] + 16, P["BOB_OVL"] + 6
    b = Bobs(org, back)      # the discs' code in bobs.asm, where it goes back to
    s = b.script(P["BOB_HID"]); d = b.displays(); tab = b.tables()
    at = {"BT_TAB": 0, "BT_DISP": len(tab), "BT_SCR": len(tab) + len(d)}
    data = tab + d + s
    page = P["BOB_PAGE"] + 1
    assert len(data) <= 0x4000, len(data)
    (B / "bobs_c.bin").write_bytes(b.code); (B / "bobs_t.bin").write_bytes(data)
    (B / "bobs_n.inc").write_text("; tools/hwbobs.py\n" + f"BT_PAGE equ {page}\n" + "".join(f"{k} equ {0xC000 + v}\n" for k, v in at.items())
                                  + "".join(f"{k} equ {v}\n" for k, v in dict(B_INC=INC, B_XT=XT, B_YT=YT, B_LLO=LLO, B_ROWS=ROWS, B_COL=COL, B_SHT=SHT, SPL_PAGE=page + 1, SPL_ORG=SPL_ORG, SPL_N=SPL_N, SPL_GO=SPL_GO,
                                                                                  SPL_SCR=0xC000 + SPL_N, SPZ_AT=0xC000 + len(data)).items()))
    print(f"  the discs' code {len(b.code)} bytes, {min(b.nops):.0f}-{max(b.nops):.0f} NOPs each; tables {len(tab)}, displays {len(d)}, script {len(s)}")
    print("  rounds: discs, most behind the original, behind at the end:", b.lag, "; ready late by", b.ready)
    print("  least time left in a frame:", round(min(r["free"] for r in b.R[2:])))
    if "show" in sys.argv:
        from PIL import Image
        for t, rows, inks in b.play(s, d):
            if rows and t in (2040, 2060, 2130, 2169, 2176, 2181, 2189, 2300, 2345, 2352, 2500, 2540, 2600, 2710, 2720, 2743):
                im = Image.new("RGB", (320, 256)); im.putdata([tuple(17 * (c >> k & 15) for k in (8, 4, 0)) for r in rgb(rows, inks) for c in r]); im.save(B / f"preview/bobs_{t}.png")
    ok = check(b, org, back) and min(r["free"] for r in b.R) >= 0
    print("[hwbobs] VERIFIED" if ok else "[hwbobs] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(join(sys.argv[2]) if "join" in sys.argv else main())
