#!/usr/bin/env python3
"""[hwzoom]: Hardwired's zooming logos (data/zoom/zoom.xz, by
tools/amiga/zoom_frames.py) -> build/zoom.bin, zoom_n.inc for src/hw/zoom.asm.
Mode 1, 320 x 200, two screens (0xC000, 0x0000) in turns.

The slides: the hardware scroll, every 50 Hz frame, every pixel.  The zooms:
every line shown twice, a new picture as soon as the CPU can have it ready (2
frames, more for the big ones); each is the original's frame of that moment.

What changes in a hidden screen is a list for zoom.asm's zm_draw, in words:
  runs   address, entry | value bit | pens << 8: first byte, n x 0x00 / 0xFF,
         last byte, on two lines at once (entry = 2 x (78 - n); pens = the
         first byte's nibble << 4 | the last's; never over a 256-byte page)
  end    SCRATCH, 0xF0
  pokes  a word: rounds | count of the first round << 8 (256 each after it),
         then address, two bytes (one line)
cut into a piece a frame.  zm_code writes these lists ahead of time, into three
RAM banks in turns, from a code of about half the size (tools/zxpack.py gets
80 % only, at three times the NOPs):
  0x00-0x4F  a run / poke at this byte of the line pair, then its pattern:
             a run's entry and pens as a number in a table of the 255 most
             common (0 = the two bytes follow), a poke's pens
  0x80-0xCF  the same, a line pair further down
  0x50-0x7F  1-48 line pairs further down
  0xD0 stop for this frame   0xD1 the line pair's address follows
  0xD2 end of runs: the pokes' word follows   0xD3 runs again
  0xD4 the pokes' line of the pair: 0 / 8 follows

The script, a record a frame: flags, then what they say, in this order:
  0x01 R12, R13   0x02 soft scroll   0x04 border (0 / 0xFF)
  0x08 code from: page, address, to: bank, address   0x10 a stretch of code
  0x20 draw: bank, address   0x40 copy: page, from, to, bytes
  0 = nothing for as many frames as the next byte says
  0xFF = the end: the box's script next, after that hwbobs.py's part

Then the wire box (data/bobs/bobs.xz, by tools/amiga/bobs_frames.py; tools/
hwbobs.py has what follows it): a script of its own, 256 lines a frame with the
box in the first 200, the same lists.  Blue is pen 3 so that its faces are runs
(on two lines wherever both are blue), the white lines pen 1; the two tables the
lists' pens go through hold all the pairs of bytes the box needs."""
import functools
import heapq
import lzma
import pathlib
import struct
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE, FIRST, HEAD = 0x4000, 85, 0x600     # cart pages from here; zoom.asm comes first
START = 1000                              # frames into the music: the credits hand over
T0 = START + 10                           # the script's first record (the screens are cleared by then)
A0 = 4304                                 # the original's frame numbers (docs/BOARD.md) - ours
BUDGET = 10300                            # NOPs a frame for drawing and unpacking
C_SEG, C_BYTE, C_POKE, C_PIECE, C_CODE = 50, 6, 15, 260, 260
SCRATCH = 0x8C00
BANKS = (0xC6, 0xC7, 0xC0)
SLIDES = [(5425, 5585), (5665, 5769), (5851, 5951), (6033, 6093)]     # still at both ends, 2 pixels a frame
END = 6171                                # black from here
HOLD = range(2, 11)
SOFT = (0x8C, 0x88, 0x84, 0)              # 6, 4, 2, 0 pixels; 0x80: the border over the left 8, junk there
DUP = [n | n << 4 for n in range(16)]


def load():
    d = lzma.decompress((ROOT / "data/zoom/zoom.xz").read_bytes())
    assert d[:4] == b"HWZ1"
    at, n = struct.unpack_from("<HH", d, 4)
    out, cur = {}, 0
    for i in range(n):
        cur ^= int.from_bytes(d[8 + 8000 * i:8008 + 8000 * i], "big")
        b = cur.to_bytes(8000, "big")
        out[at + i + A0] = [b"".join(EXP[v] for v in b[y * 40:y * 40 + 40]) for y in range(200)]
    return out


EXP = [bytes((DUP[v >> 4], DUP[v & 15])) for v in range(256)]


BOX0, BOX1 = END + 9, END + 16            # the zooms' script ends, a frame for the change to 256 lines; the box's first picture
BOX_END = 6320                            # the frame that is all blue: hwbobs.py's
BOX_SCRIPT = 0x700                        # room for its script
OVL2, OVL2_N = 0x9C00, 0x2200             # hwbobs.py's code, copied while the box is small
Z_TAB, Z_DICT = 0x9800, 0x9400            # zoom.asm's tables


def offs(o, r):                           # where a character row starts in its 2K
    return (o + r * 40) * 2 & 0x7FF


@functools.lru_cache(1 << 19)
def pair(c0, c1, t, low):
    """Two lines to become t, the row starting at address low (mod 256) -> [(x, n, value, pens)]."""
    if c0 == t and c1 == t:
        return ()
    ch = [x for x in range(80) if c0[x] != t[x] or c1[x] != t[x]]
    out, i = [], 0
    while i < len(ch):
        a = ch[i]
        stop = min(80, a + 256 - (low + a & 255))          # the page's end
        if a + 1 == stop:
            a -= 1
        v = t[a + 1] if a + 2 < stop and t[a + 1] in (0, 255) else None
        b = a + 1                                           # the last byte
        last, j = b, i
        while j < len(ch) and ch[j] < stop:
            x = ch[j]
            if x <= b:
                j += 1; continue
            if v is None or x - last > 9 or any(t[k] != v for k in range(last, x)):
                break
            last = b = x; j += 1
        out.append((a, b - a - 1, v or 0, (t[a] & 15) << 4 | t[b] & 15)); i = j
    return tuple(out)


@functools.lru_cache(1 << 18)
def single(c, t, low):
    """One line -> [(x, two bytes)]."""
    out, x = [], 0
    while x < 80:
        if c[x] == t[x]:
            x += 1; continue
        if x == 79 or low + x & 255 == 255:
            x -= 1
        out.append((x, t[x:x + 2])); x += 2
    return tuple(out)


class Screen:
    """One of the two, as RAM: 8 blocks of 2K."""
    def __init__(self, base, blocks=None):
        self.base = base
        self.b = blocks or [bytes(2048) for _ in range(8)]

    def line(self, y, o):
        a = offs(o, y >> 3); q = self.b[y & 7]
        return q[a:a + 80] if a <= 2048 - 80 else q[a:] + q[:a + 80 - 2048]

    def put(self, y, o, row):
        a = offs(o, y >> 3); q = bytearray(self.b[y & 7])
        for x in range(80):
            q[a + x & 0x7FF] = row[x]
        self.b[y & 7] = bytes(q)

    def ops(self, pic, o, fine):
        """What makes it show pic at offset o: (runs, pokes); fine = every line, else every line twice."""
        runs, pokes = [], []
        adr = lambda y, x: self.base | (y & 7) << 11 | offs(o, y >> 3) + x & 0x7FF
        for y in range(0, 200, 2):
            low = offs(o, y >> 3) & 255
            c0, c1, t = self.line(y, o), self.line(y + 1, o), pic[y]
            if fine and pic[y + 1] != t:
                for k, c in ((0, c0), (1, c1)):
                    pokes += [(adr(y + k, x), v) for x, v in single(c, pic[y + k], low)]
                continue
            r = pair(c0, c1, t, low)
            if fine and 40 * len(r) > 30 * (len(single(c0, t, low)) + len(single(c1, t, low))):
                for k, c in ((0, c0), (1, c1)):
                    pokes += [(adr(y + k, x), v) for x, v in single(c, t, low)]
            else:
                runs += [(adr(y, x), n, v, p) for x, n, v, p in r]
        return runs, sorted(pokes, key=lambda p: p[0] >> 11 & 1)       # (the pair's first lines first)

    def show(self, pic, o, fine):
        for y in range(200):
            self.put(y, o, pic[y if fine else y & ~1])


def count(n):
    return (n & 255) << 8 | n + 255 >> 8


def cost(ops):
    return sum(C_SEG + C_BYTE * n for _, n, _, _ in ops[0]) + C_POKE * len(ops[1])


def plan(arg):
    """One zoom: when to show a new picture -> [frames], from the slide's last flip to the next slide's first two."""
    k, lift = arg
    F, a0 = load(), SLIDES[k][1]
    off = OFFS[k]
    fresh = lambda f, o, fine: (lambda s: (s.show(F[f], o, fine), s)[1])(Screen(0xC000))
    if k + 1 < len(SLIDES):
        z0 = SLIDES[k + 1][0]
        ends = [(z0 + 1, z0 + 4, off + 1, True), (z0 + 5, z0 + 8, off + 2, True)]
    else:
        z0 = END + 3
        ends = [(z0, END, off, True), (z0 + 6, END, off, True)]
    have = {a0 - 7: fresh(a0 - 4, off - 1, True), a0 - 3: fresh(a0, off, True)}   # flips -> what they leave
    scr = lambda t: have[t] if t in have else have.setdefault(t, fresh(t, off, False))
    memo = {}

    def fits(a, target, room):                       # the screen shown at a, hidden since, made ready
        key = a, target[:3]
        if key not in memo:
            memo[key] = cost(scr(a).ops(F[target[1]], *target[2:]))
        return memo[key] <= room * (BUDGET - C_PIECE - 60 - lift)
    best = {(a0 - 7, a0 - 3): (0, None)}
    seen, done = set(), None
    heap = [(a0 - 3, a0 - 7)]
    while heap:
        t1, t = heapq.heappop(heap)
        if (t, t1) in seen:
            continue
        seen.add((t, t1)); c = best[t, t1][0]
        # the end: the last picture stays until the slide's first
        e0, e1 = ends
        if t1 < e0[0] and e0[0] - t1 <= 12 and fits(t, e0, e0[0] - t1) and fits(t1, e1, e1[0] - e0[0]):
            q = c + (e0[0] - t1) ** 2
            if done is None or q < done[0]:
                done = q, (t, t1)
        for h in (range(4, 12) if t1 == a0 - 3 else HOLD):
            t2 = t1 + h
            if t2 >= e0[0] - 1:
                break
            if fits(t, (t2, t2, off, False), h):
                q = c + h * h
                if q < best.get((t1, t2), (1 << 30,))[0]:
                    best[t1, t2] = q, (t, t1); heapq.heappush(heap, (t2, t1))
    if done is None:
        raise SystemExit(f"hwzoom: zoom {k} does not fit")
    out, s = [], done[1]
    while s:
        out.append(s[1]); s = best[s][1]
    return out[::-1][1:] + [e[0] for e in ends] if k + 1 == len(SLIDES) else out[::-1][1:]


OFFS = []                                 # the scroll after each slide, in characters
for _a, _b in SLIDES:
    OFFS.append((OFFS or [0])[-1] + (_b - _a) // 4)


class Late(Exception):
    pass


class Zoom:
    def __init__(self, lifts):
        self.F = load()
        with ProcessPoolExecutor(2) as ex:
            zooms = list(ex.map(plan, enumerate(lifts)))
        self.lifts = lifts
        self.flips = []                   # (frame it is first seen in, picture, offset, fine)
        o = 0
        for k, (a, b) in enumerate(SLIDES):
            for t in range(a + 1, b, 4):
                o += 1; self.flips.append((t, t + 3, o, True))
            for t in zooms[k]:
                self.flips.append((t, min(t, END), o, t > END))
        self.zooms = zooms

    par = 0                               # the first picture's screen
    last = BUDGET                         # NOPs in a picture's last frame: the beam is near then

    def pieces(self):
        """-> {frame: [bytes, NOPs, tokens]}: the drawing, and self.shown."""
        self.at, self.shown = {}, []
        return self.cut(self.flips, T0 + A0 + 60, lambda v: v[0] & 0xF0 | v[1] & 15)

    def cut(self, flips, prev, pens):
        scr = [Screen(0xC000), Screen(0)]
        for i, (t, f, o, fine) in enumerate(flips):
            s = scr[i + self.par & 1]
            where = {}                    # address -> (line pair, x)
            for y in range(0, 200, 2):
                for x in range(80):
                    where[s.base | (y & 7) << 11 | offs(o, y >> 3) + x & 0x7FF] = y // 2, x
            runs, pokes = self.ops(s, self.F[f], o, fine)
            s.show(self.F[f], o, fine)
            room = lambda q: min(BUDGET, self.last if q >= t - 1 else BUDGET) - C_PIECE
            q, free = prev, room(prev)
            cur, at = [[], []], [None, None]        # at: the line pair the code is on, the pokes' line

            def goto(a, tok):                       # -> the position's byte, the way there before it
                y, x = where[a & ~0x800]
                if at[0] is None or y < at[0]:
                    tok.append(("base", s.base | offs(o, 0))); at[0] = 0
                d = y - at[0]; at[0] = y
                while d > 1:
                    k = min(48, d - 1); tok.append(("skip", k)); d -= k
                return x | 0x80 * d

            def flush():
                nonlocal cur, q, free
                if cur[0] or cur[1]:
                    b, tok = bytearray(), [("runs",)]; at[1] = None
                    for a, n, v, p in cur[0]:
                        e = 2 * (78 - n) | (v & 1)
                        b += struct.pack("<HBB", a, e, p); tok.append(("run", goto(a, tok), e, p))
                    b += struct.pack("<HBBH", SCRATCH, 0xF0, 0, count(len(cur[1])))
                    tok.append(("end", len(cur[1])))
                    for a, v in cur[1]:
                        b += struct.pack("<H", a) + v
                        if at[1] != a >> 11 & 1:
                            at[:] = None, a >> 11 & 1; tok.append(("odd", at[1] * 8))
                        tok.append(("poke", goto(a, tok), pens(v)))
                    assert q not in self.at
                    self.at[q] = [bytes(b), room(q) + C_PIECE - free, tok]
                cur = [[], []]; q += 1; free = room(q)
            for r in runs:
                c = C_SEG + C_BYTE * r[1]
                if c > free:
                    flush()
                cur[0].append(r); free -= c
            for r in pokes:
                if free < C_POKE or len(cur[1]) == 1000:
                    flush()
                cur[1].append(r); free -= C_POKE
            flush()
            if q > t:                     # not drawn in the frames before the one it is shown in
                raise Late(sum(t > b + 8 for _, b in SLIDES[1:]))
            self.shown.append((t, f, fine)); prev = t
        return self.at

    def ops(self, s, pic, o, fine):
        return s.ops(pic, o, fine)

    def bytes_of(self, k, codes):
        """A token -> its code, NOPs."""
        if k[0] in ("run", "poke"):
            row = 32 * (k[1] >> 7)
            if k[0] == "poke":
                return bytes(k[1:3]), 57 + row
            n = codes.get(k[2:], 0)
            return (bytes((k[1], n)), 59 + row) if n else (bytes((k[1], 0, *k[2:])), 65 + row)
        return {"base": lambda a: (struct.pack("<BH", 0xD1, a), 32), "skip": lambda n: (bytes((0x4F + n,)), 16 + 30 * n),
                "runs": lambda: (b"\xD3", 32), "end": lambda n: (struct.pack("<BH", 0xD2, count(n)), 54),
                "odd": lambda n: (bytes((0xD4, n)), 28)}[k[0]](*k[1:])

    def build(self):
        at = self.pieces()
        soft = {}
        for a, b in SLIDES:
            for t in range(a + 1, b + 1):
                soft[t] = SOFT[(t - a - 1) % 4]
        head = bytearray(HEAD + self.SCRIPT)
        self.dict, script, pages = self.emit(at, range(T0 + A0, BOX0), [head], FIRST, BANKS, self.flips, soft, self.border(), {})
        script += b"\xFF"
        assert len(script) <= self.SCRIPT, len(script)
        head[HEAD:HEAD + len(script)] = script
        self.script = len(script)
        self.raw = pages
        self.pages = [bytes(x).ljust(PAGE, b"\0") for x in pages]
        return self.pages

    def emit(self, at, T, pages, first, BANKS, flips, soft, white, extra):
        """The drawing -> (the runs' numbers, the script, the pages with the code).
        extra: frame -> (NOPs, flags, bytes) of the script's copies and writes."""
        common = Counter(k[2:] for v in at.values() for k in v[2] if k[0] == "run")
        codes = {e: i + 1 for i, (e, _) in enumerate(common.most_common(255))}
        jobs, where = [0], {}             # which bank's turn, where in it
        for t in sorted(at):
            if jobs[-1] + len(at[t][0]) > PAGE:
                jobs.append(0)
            where[t] = len(jobs) - 1, jobs[-1]; jobs[-1] += len(at[t][0])
        self.jobs = jobs; B = len(BANKS)
        last = [max(t for t in where if where[t][0] == j) for j in range(len(jobs))]
        # the code, a stretch a frame: whatever NOPs the drawing leaves
        ops = {t: {} for t in T}
        todo, bank = [], None
        for t in sorted(at):
            todo.append((where[t], t, [self.bytes_of(k, codes) for k in at[t][2]]))
        n = m = 0; self.slack = []; to, new = None, True; self.coded = 0
        for t in T:
            room = BUDGET - (at[t][1] if t in at else 0) - C_CODE - extra.get(t, (0,))[0]
            if PAGE - len(pages[-1]) < 100:
                pages.append(bytearray()); new = True
            out, most = bytearray(), PAGE - len(pages[-1]) - 6
            while n < len(todo):
                (j, a), use, toks = todo[n]
                if j != bank and (out or j >= B and last[j - B] >= t):
                    break
                if j != bank:
                    bank, to = j, a
                while m < len(toks) and toks[m][1] <= room and len(out) < most:
                    out += toks[m][0]; room -= toks[m][1]; m += 1
                if m < len(toks):
                    break
                self.slack.append(use - t); n, m = n + 1, 0
            if out:
                out.append(0xD0)
                if new or to is not None:
                    ops[t]["job"] = (first + len(pages) - 1, 0xC000 + len(pages[-1]), BANKS[bank % B], to)
                    new, to = False, None
                pages[-1] += out; ops[t]["code"] = True; self.coded += len(out)
        assert n == len(todo), "hwzoom: the code comes too late"
        for t, (j, a) in where.items():
            ops[t]["draw"] = BANKS[j % B], 0x4000 + a
        flips = {t: (i + self.par & 1, o) for i, (t, _, o, _) in enumerate(flips)}
        recs, ps, pb = [], 0, 0
        for t in T:                       # what is set in frame t is seen from t + 1 on
            o, fl, body = ops[t], 0, b""
            if t + 1 in flips:
                s, c = flips[t + 1]
                fl |= 1; body += bytes(((0 if s else 0x30) | c >> 8 & 3, c & 255))
            if soft.get(t + 1, 0) != ps:
                ps = soft.get(t + 1, 0); fl |= 2; body += bytes((ps,))
            if white(t + 1) != pb:
                pb = white(t + 1); fl |= 4; body += bytes((255 * pb,))
            if "job" in o:
                p, a, b, to = o["job"]
                fl |= 8; body += struct.pack("<BHBH", p, a, b, 0 if to is None else 0x4000 + to)
            if "code" in o:
                fl |= 0x10
            if "draw" in o:
                fl |= 0x20; body += struct.pack("<BH", *o["draw"])
            if t in extra:
                fl |= extra[t][1]; body += extra[t][2]
            assert fl != 0xFF
            recs.append(bytes((fl,)) + body)
        script, n = bytearray(), 0
        while n < len(recs):
            m = n
            while m < len(recs) and recs[m] == b"\0" and m - n < 255:
                m += 1
            script += bytes((0, m - n)) if m > n else recs[n]
            n = max(m, n + 1)
        return codes, script, pages

    SCRIPT = 0xD00                        # room for it

    def border(self):
        """White while most of the picture's edge is: -> frame -> 0 / 1."""
        def edge(f):
            p = self.F[f]
            return sum(sum(b == 255 for b in r) for r in (p[0], p[199])) + sum((p[y][0] == 255) + (p[y][79] == 255) for y in range(200))
        w = {f: edge(f) > 280 for f in range(SLIDES[0][1], END + 1)}
        out, now = {}, 0
        for f in sorted(w):               # once in, once out: only what lasts
            if w[f] != now and all(w.get(f + i, w[f]) == w[f] for i in range(12)):
                now = int(w[f])
            out[f] = now
        return lambda t: out.get(t, 0)

    def picture(self, t):
        """The 200 rows of 80 bytes frame t shows, before the soft scroll; the scroll; the border."""
        now = [s for s in self.shown if s[0] <= t]
        if not now:
            return [bytes(80)] * 200, 0, 0
        _, f, fine = now[-1]
        soft = next((SOFT[(t - a - 1) % 4] for a, b in SLIDES if a < t <= b), 0)
        return [self.F[f][y if fine else y & ~1] for y in range(200)], soft, self.border()(t)


PEN = [(v >> 6 & 3, v >> 4 & 3, v >> 2 & 3, v & 3) for v in range(256)]


def boxes():
    """The box, frame -> 200 rows of 80 bytes, mode 1."""
    d = lzma.decompress((ROOT / "data/bobs/bobs.xz").read_bytes())
    assert d[:4] == b"HWB1"
    p = 4 + 512 + 36 + 256; at, n = struct.unpack_from("<HH", d, p); p += 4
    mode1 = []                            # four pens, 0 black, 1 blue, 2 white -> a byte with 0, 3, 1
    for v in range(256):
        q = [(0, 3, 1, 0)[x] for x in PEN[v]]
        mode1.append(sum((x & 1) << 7 - i | (x >> 1) << 3 - i for i, x in enumerate(q)))
    out, cur = {}, 0
    for i in range(n):
        cur ^= int.from_bytes(d[p + 16000 * i:p + 16000 * i + 16000], "big")
        b = cur.to_bytes(16000, "big").translate(bytes(mode1))
        out[at + i + A0] = [bytes(80)] * 3 + [b[y * 80:y * 80 + 80] for y in range(3, 200)]     # (the rule's line and above)
    return out


class Box(Zoom):
    last = 4500

    def __init__(self, zoom):
        self.F, self.off = boxes(), zoom.flips[-1][2]
        self.par, self.shown, self.at = len(zoom.flips) & 1, [], {}
        self.memo = {}
        self.lift = 0                     # as the zooms' lifts
        while True:
            self.pens, self.at, self.shown = {}, {}, []
            self.flips = [(t, t, self.off, True) for t in self.plan()]
            try:
                at = self.cut(self.flips, BOX1 - 2, lambda v: self.pens.setdefault(bytes(v), len(self.pens))); break
            except Late:
                self.lift += 100
                assert self.lift < 3000, "hwzoom: the box does not fit"
        # what is copied: the tables, then the next part's code while the box is small
        for v in at.values():             # (the runs' pens are pairs as well)
            v[2] = [k if k[0] != "run" else (*k[:3], self.pens.setdefault(bytes((DUP[k[3] >> 4], DUP[k[3] & 15])), len(self.pens))) for k in v[2]]
        assert len(self.pens) <= 256, len(self.pens)
        raw = zoom.raw; here = FIRST + len(raw) - 1, 0xC000 + len(raw[-1])
        a = len(raw[-1]); raw[-1] += bytes(BOX_SCRIPT + 1024)
        self.where = here; page = raw[-1]
        copy = lambda pg, a, b, n: (6 * n + 90, 0x40, struct.pack("<BHHH", pg, a, b, n))
        tabs = here[1] + BOX_SCRIPT
        extra = {BOX0 + 1: copy(here[0], tabs, Z_TAB, 512), BOX0 + 2: copy(here[0], tabs + 512, Z_DICT, 512)}
        for t in extra:
            extra[t] = (BUDGET, *extra[t][1:])       # no code before they are there
        for i in range(8):
            extra[BOX1 + 4 + 2 * i] = copy(0, 0xC000 + i * OVL2_N // 8, OVL2 + i * OVL2_N // 8, OVL2_N // 8)
        assert all(at[t][1] + extra[t][0] < BUDGET - 400 for t in extra if t in at)
        n = len(raw)
        while True:                       # (the next part's page is known when all is placed)
            r = [bytearray(x) for x in raw]
            codes, script, pages = self.emit(at, range(BOX0 + 1, BOX_END - 1), r, FIRST, BANKS[:2], self.flips, {}, lambda t: 0, extra)
            if len(pages[-1]) + OVL2_N > PAGE:
                pages.append(bytearray())
            self.next = FIRST + len(pages) - 1, 0xC000 + len(pages[-1])
            if extra[BOX1 + 4][2][:3] == struct.pack("<BH", *self.next):
                break
            for i in range(8):
                extra[BOX1 + 4 + 2 * i] = copy(self.next[0], self.next[1] + i * OVL2_N // 8, OVL2 + i * OVL2_N // 8, OVL2_N // 8)
        script += b"\xFF"; self.script = len(script)
        assert len(script) <= BOX_SCRIPT, len(script)
        page = pages[n - 1]; page[a:a + len(script)] = script
        pens = sorted(self.pens, key=self.pens.get); runs = [(0, 0)] + sorted(codes, key=codes.get)
        for i, x in enumerate((pens, runs)):
            for k in (0, 1):
                q = a + BOX_SCRIPT + 512 * i + 256 * k; page[q:q + len(x)] = bytes(e[k] for e in x)
        self.pages = [bytes(x).ljust(PAGE, b"\0") for x in pages]
        self.used = len(pages[-1])

    def ops(self, s, pic, o, fine=True):
        """Runs where both lines of a pair are filled alike, pokes for the rest."""
        runs, pokes = [], []
        for y in range(0, 200, 2):
            t, low = pic[y:y + 2], offs(o, y >> 3)
            c = [bytearray(s.line(y + k, o)) for k in (0, 1)]
            if c[0] == t[0] and c[1] == t[1]:
                continue
            x = 0
            while x < 80:
                v = t[0][x]
                if v not in (0, 255) or t[1][x] != v or c[0][x] == c[1][x] == v:
                    x += 1; continue
                e = b = x                 # from here as long as it is one value, to the last byte that changes
                while b < 80 and t[0][b] == t[1][b] == v and (b == x or low + b & 255):
                    if c[0][b] != v or c[1][b] != v:
                        e = b
                    b += 1
                n = e + 1 - x
                bytes_ = sum(q[i] != v for q in c for i in range(x, e + 1))
                if n >= 2 and C_SEG + C_BYTE * (n - 2) < bytes_ * C_POKE / 2:
                    runs.append((s.base | (y & 7) << 11 | low + x & 0x7FF, n - 2, v, v))
                    for q in c:
                        q[x:e + 1] = bytes((v,)) * n
                x = e + 1
            for k in (0, 1):
                pokes += [(s.base | (y + k & 7) << 11 | low + x & 0x7FF, v) for x, v in single(bytes(c[k]), t[k], low & 255)]
        return runs, sorted(pokes, key=lambda p: p[0] >> 11 & 1)

    def fits(self, a, t, room):
        """Can the screen with picture a (0 = black) be made to show t in this many frames?"""
        if (a, t) not in self.memo:
            s = Screen(0xC000)
            if a:
                s.show(self.F[a], self.off, True)
            self.memo[a, t] = cost(self.ops(s, self.F[t], self.off))
        return self.memo[a, t] <= (room - 1) * (BUDGET - C_PIECE - 60) + self.last - C_PIECE - self.lift

    def plan(self):
        """When to show a new picture: 25 Hz, longer where the box gets too big for that."""
        best = {(0, BOX1): (0, None)}; heap, seen, done = [(BOX1, 0)], set(), None
        while heap:
            t1, t = heapq.heappop(heap)
            if (t, t1) in seen:
                continue
            seen.add((t, t1)); c = best[t, t1][0]
            q = c + (BOX_END - t1) ** 2
            if BOX_END - t1 < 5 and (done is None or q < done[0]):
                done = q, (t, t1)
            for h in range(2, 9):
                if t1 + h < BOX_END and self.fits(t, t1 + h, h):
                    if c + h * h < best.get((t1, t1 + h), (1 << 30,))[0]:
                        best[t1, t1 + h] = c + h * h, (t, t1); heapq.heappush(heap, (t1 + h, t1))
                    if h < 8 and t1 < BOX_END - 40:
                        break
        out, s = [], done[1]
        while s:
            out.append(s[1]); s = best[s][1]
        return out[::-1]

    def picture(self, t):
        now = [f for f, *_ in self.flips if f <= t]
        return (self.F[now[-1]] if now else [bytes(80)] * 200), 0, 0


def play(pages, table, until, box=None):
    """zoom.asm in Python: yields (frame, 200 rows of 80 bytes, soft scroll, border) as seen in that frame."""
    d, p, wait = pages[0], HEAD, 0
    ram = bytearray(65536)
    for i in range(256):
        ram[Z_TAB + i], ram[Z_TAB + 256 + i] = DUP[i >> 4], DUP[i & 15]
    for i, e in enumerate(table):
        ram[Z_DICT + i], ram[Z_DICT + 256 + i] = e or (0, 0)
    banks = {b: bytearray(b"\xF7" * PAGE) for b in BANKS}
    seen, soft, bord = (0x10, 0), 0, 0
    src = to = bank = row = odd = None; runs = True
    pens2 = lambda q: bytes((ram[Z_TAB + q], ram[Z_TAB + 256 + q]))
    for t in range(T0 + A0, until):
        fl, work = 0, None
        if wait:
            wait -= 1
        elif d[p] == 0xFF:
            if box:
                d, p, box = pages[box[0] - FIRST], box[1] - 0xC000, None
        elif not d[p]:
            wait = d[p + 1] - 1; p += 2
        else:
            fl = d[p]; p += 1
            if fl & 1:
                seen = d[p], d[p + 1]; p += 2
            if fl & 2:
                soft = d[p]; p += 1
            if fl & 4:
                bord = d[p] & 1; p += 1
            if fl & 8:
                pg, a, b, x = struct.unpack_from("<BHBH", d, p); p += 6
                src, bank = [pages[pg - FIRST], a - 0xC000], banks[b]
                if x:
                    to = x - 0x4000
            if fl & 0x20:
                work = struct.unpack_from("<BH", d, p); p += 3
            if fl & 0x40:
                pg, a, b, x = struct.unpack_from("<BHHH", d, p); p += 7
                if pg - FIRST < len(pages):
                    ram[b:b + x] = pages[pg - FIRST][a - 0xC000:a - 0xC000 + x]
        if work:
            b, a = banks[work[0]], work[1] - 0x4000
            while True:
                h, e, q = struct.unpack_from("<HBB", b, a); a += 4
                if e == 0xF0:
                    break
                n = 78 - (e >> 1)
                line = pens2(q)[:1] + bytes((255 * (e & 1),)) * n + pens2(q)[1:]
                assert (h & 255) + n + 2 <= 256 and not h & 0x800
                ram[h:h + n + 2] = line; ram[h + 2048:h + 2048 + n + 2] = line
            n = (b[a] - 1) * 256 + (b[a + 1] or 256) if b[a] else 0; a += 2
            for _ in range(n):
                h, = struct.unpack_from("<H", b, a); assert h & 255 != 255
                ram[h:h + 2] = b[a + 2:a + 4]; a += 4
        if fl & 0x10:
            c, a = src
            while (k := c[a]) != 0xD0:
                a += 1
                if 0x50 <= k < 0x80:
                    row += k - 0x4F
                elif k < 0xD0:
                    row += k >> 7
                    b, o = base & 0xC000, (base & 0x7FF) + (row >> 2) * 80 + (k & 0x7F) & 0x7FF
                    h = b | (row & 3) << 12 | o
                    if runs:
                        n = c[a]; a += 1
                        e = bytes((ram[Z_DICT + n], ram[Z_DICT + 256 + n])) if n else bytes(c[a:a + 2])
                        a += 0 if n else 2
                    else:
                        h |= odd; e = pens2(c[a]); a += 1
                    bank[to:to + 4] = struct.pack("<H", h) + e; to += 4
                elif k == 0xD1:
                    base, row = c[a] | c[a + 1] << 8, 0; a += 2
                elif k == 0xD2:
                    bank[to:to + 6] = struct.pack("<HBB", SCRATCH, 0xF0, 0) + c[a:a + 2]; to += 6; a += 2; runs = False
                elif k == 0xD3:
                    runs = True
                else:
                    odd = c[a] << 8; a += 1
            src[1] = a + 1
        if seen[0] == 0x10:
            rows = [bytes(80)] * 200
        else:
            base2, o, rows = (seen[0] & 0x30) << 10, (seen[0] & 3) << 8 | seen[1], []
            for y in range(200):
                q = offs(o, y >> 3); k = base2 | (y & 7) << 11
                rows.append(bytes(ram[k + q:k + q + 80]) if q <= 1968 else bytes(ram[k + (q + x & 0x7FF)] for x in range(80)))
        yield t + 1, rows, soft, bord


def planned():
    lifts = [0] * len(SLIDES)              # what the cut into frames wastes: a little more room, where needed
    while True:
        z = Zoom(lifts)
        try:
            z.build(); z.box = Box(z); return z
        except Late as e:
            lifts[e.args[0]] += 100


def main():
    B = ROOT / "build"; B.mkdir(exist_ok=True)
    z = planned(); x = z.box; pages, lifts = x.pages, z.lifts
    (B / "zoom.bin").write_bytes(b"".join(pages)[HEAD:])          # build_hw.sh puts zoom.asm in front
    (B / "zoom_n.inc").write_text(f"; tools/hwzoom.py\nZM_PAGE equ {FIRST}\nZM_HEAD equ {HEAD}\n"
                                  f"BX_PAGE equ {x.where[0]}\nBX_SCR  equ {x.where[1]}\nBOB_PAGE equ {x.next[0]}\nBOB_AT  equ {x.next[1]}\nBOB_HID equ {0 if len(x.flips) + x.par & 1 else 0xC000}\nBOB_OVL equ {OVL2}\nBOB_N   equ {OVL2_N}\n")
    (B / "zoom_t.bin").write_bytes(b"".join(bytes([0] + [e[i] for e in z.dict]).ljust(256, b"\0") for i in (0, 1)))
    print(f"  {len(z.flips)} pictures: {sum(z.jobs)} bytes of lists from {z.coded}, written at least {min(z.slack)} frames "
          f"ahead; script {z.script} bytes; margins {lifts}")
    for k, (n, v) in enumerate(zip(("CRIONICS", "DEMO", "AND", "1991"), z.zooms)):
        h = [b - a for a, b in zip([SLIDES[k][1] - 3] + v, v)]
        print(f"  {n}: {len(v)} pictures, frames each stays: {h}")
    print(f"  the box: {len(x.flips)} pictures: {sum(x.jobs)} bytes of lists from {x.coded}, at least {min(x.slack)} frames ahead; "
          f"script {x.script}, {len(x.pens)} pairs of bytes; {len(pages)} pages in all, {PAGE - x.used} bytes free in the last, hwbobs.py goes there")
    v = [f for f, *_ in x.flips]; print("  frames each stays, the last 20:", [b - a for a, b in zip(v, v[1:] + [BOX_END])][-20:])
    wrong = n = late = 0
    late = min(z.slack + x.slack) < 1
    for t, rows, soft, bord in play(pages, [None] + [bytes(e) for e in z.dict], BOX_END - 1, x.where):
        if t % (1 if "all" in sys.argv else 3):
            continue
        w = (z if t < BOX1 else x).picture(t); n += 1
        wrong += (rows, soft, bord) != w
    ok = not wrong and not late
    print(f"  {n} frames played, {wrong} differ from the original's frame of that moment")
    print("[hwzoom] VERIFIED" if ok else "[hwzoom] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
