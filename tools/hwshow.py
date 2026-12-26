#!/usr/bin/env python3
"""The cinematic intro's pictures, every 50 Hz frame of the Amiga's, but the
fly's walk at 25 Hz (data/intro/frames.xz, tools/amiga/intro_frames.py) -> build/show.bin, a
stream of one record a frame for src/hw/show.inc.

Mode 0, the Amiga's own 16 colours of every scene (12 bits, exact), two of its
pixels to one, never dithered; the two logo screens in mode 1, every pixel.  Fades and flashes are ink changes; three
screens (0x0000, 0x4000, 0xC000) take turns, and only the bytes that change
are sent, ahead of time.  INTRUDER ALERT is 11 hardware sprites, 320 across.

The big pictures are packed (tools/zxpack.py): unpacked ahead into the second
64K, idle until the music starts, a few tokens a frame, and drawn from there.
Which ones, and every frame's share of the work, is planned here (plan()).

record: flags [64 bytes of inks: 0-15, border, sprite 1-15] [R12] [sprite
        magnification] [Gate Array mode byte] [sprite runs] [screen runs] [more]
flags:  1 inks  2 screen  4 sprites  8 sprite runs  0x10 screen runs  0x20 mode
        0x40 more  0x80 = the next record is on the next page
run:    length 1-80 (0 = no more), its distance from the end of the last + 1 (0:
        an address follows), bytes;  0x80 + length: one byte, repeated
more:   flags, then for each: 1 = draw from a bank: lists, RAM configuration, address
        2 = a job for the unpacker: cart page, address, bank, 0xFF
        8 = the first music pattern's job  0x10 = the music's second job
        4 = unpack: bytes / 8 (0: the whole job)
In a page the records come first, then packed pictures."""
import itertools
import lzma
import pathlib
import struct
import sys

import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE = 0x4000
PAGES = [*range(1, 13), *range(20, 32)]      # cart pages free for the stream
W, H, SRC_W = 160, 172, 336            # the picture; the stored images
HOLD = 20                              # a picture on this long is exact, pixel for pixel
GAP = 2                                # bytes the same between two changes, sent all the same
INPLACE = 1500                         # changes this small go on the visible screen, before the beam
BUDGET = 12900                         # NOPs a frame for the sound's unpacking (intro_cost.bin) and all this
MUSIC = (2130, 2680, 16)               # the first pattern of the music: unpacked in these frames, bytes / 8 a frame
CAP = 48                               # no copy longer than this in a packed picture
SLICE = 1800                           # NOPs of runs in one list of a packed picture
SCREENS = (0xC000, 0x4000, 0x0000)
AGAIN = 1462                           # the end credits show this frame's picture once more
END = 2700                             # (the credits take over at 2691)
LOGOS = (1780, 2500)                   # CRIONICS, SILENTS: mode 1, every pixel, the best 4 of 8 greys
# INTRUDER ALERT: frames, the picture without the text, sprites at (Amiga column, row of the picture)
FLY = (1290, 1450)
TEXT = (728, 895, 74, 98, 11)


def pen_bits(p):
    """Mode 0: pen -> the byte with both its pixels in that pen."""
    b = 0
    for bit, (l, r) in enumerate(((7, 6), (3, 2), (5, 4), (1, 0))):
        b |= (p >> bit & 1) * (1 << l | 1 << r)
    return b


BITS = [pen_bits(p) for p in range(16)]
PEN = {}
for _p, _b in enumerate(BITS):
    PEN[_b & 0xAA] = PEN[_b & 0x55] = _p


def load():
    d = lzma.decompress((ROOT / "data/intro/frames.xz").read_bytes())
    assert d[:4] == b"HWF1"
    n, r = struct.unpack_from("<HH", d, 4)
    p = 8
    runs = [struct.unpack_from("<HH", d, p + 4 * i) for i in range(r)]
    p += 4 * r
    # the fly at 25 Hz, every second image (to save ROM)
    runs = [(f, i) for f, i in runs if not (FLY[0] <= f < FLY[1] and (f - FLY[0]) % 2)]
    im = []
    for _ in range(n):
        border, c = struct.unpack_from("<HB", d, p); p += 3
        pal = struct.unpack_from(f"<{c}H", d, p); p += 2 * c
        im.append((border, pal, d[p:p + SRC_W * H])); p += SRC_W * H
    return im, runs


def rgb(c):
    return c >> 8, c >> 4 & 15, c & 15


def near(c, pal):
    r, g, b = c
    return min(range(len(pal)), key=lambda i: sum((x - y) ** 2 for x, y in zip((r, g, b), rgb(pal[i]))))


def remap(a, b):
    """{pen of a: pen of b} when b is a with other inks, else None."""
    m = {}
    for x, y in set(zip(a, b)):
        if m.setdefault(x, y) != y:
            return None
    return m


def interleave(rows):
    """172 rows of 80 bytes -> the 16K screen (picture lines 10-181)."""
    s = bytearray(PAGE)
    for y in range(H):
        l = y + 10
        a = (l & 7) << 11 | (l >> 3) * 80
        s[a:a + 80] = rows[y * 80:y * 80 + 80]
    return bytes(s)


def uses_of(show):
    return {k for _, _, k in show}


class Show:
    def __init__(self):
        self.im, self.runs = load()
        self.text()
        self.classes()
        self.schedule()

    # ---- the alert text -> sprites; its pictures without it
    def text(self):
        a, b, x0, y0, n = TEXT
        ids = list(dict.fromkeys(i for f, i in self.runs if a <= f < b))
        def box(i):
            _, pal, px = self.im[i]
            return [[pal[px[(y0 + y) * SRC_W + x0 - 4 + x]] for x in range(16 * n)] for y in range(16)]
        lum = lambda i: sum(sum(rgb(c)) for r in box(i) for c in r)
        base = min(ids, key=lum)
        plain = box(base)
        self.sprite_on, self.sprites = {}, None
        for i in ids:
            t = box(i)
            if t == plain:
                continue
            px = [(t[y][x] if t[y][x] != plain[y][x] else None) for y in range(16) for x in range(16 * n)]
            if self.sprites is None:
                self.sprites = px
            self.sprite_on[i] = True
            assert px == self.sprites, "one text only"
            border, pal, d = self.im[i]
            pal, d = list(pal), bytearray(d)
            for y in range(16):
                for x in range(16 * n):
                    c = plain[y][x]
                    if c not in pal:
                        pal.append(c)
                    d[(y0 + y) * SRC_W + x0 - 4 + x] = pal.index(c)
            self.im[i] = (border, tuple(pal), bytes(d))
        cols = sorted({c for c in self.sprites if c is not None})
        assert len(cols) <= 15, len(cols)
        self.sprite_pal = cols + [0] * (15 - len(cols))
        self.sprite_ram = bytearray(0x1000)
        for s in range(n):
            for y in range(16):
                for x in range(16):
                    c = self.sprites[y * 16 * n + s * 16 + x]
                    self.sprite_ram[s * 256 + y * 16 + x] = 0 if c is None else cols.index(c) + 1

    # ---- images that differ in inks only are one picture
    def classes(self):
        self.pics = []                 # [image it is drawn from, the inks' order, its screen]
        self.how = {}                  # image -> (picture, {pen of its image: colour})
        members = []
        for f, i in self.runs:
            if i in self.how:
                continue
            _, pal, px = self.im[i]
            if len(pal) == 1 and self.pics:         # one colour: whatever is on screen
                self.how[i] = (None, pal[0]); continue
            for k in range(len(self.pics) - 1, max(-1, len(self.pics) - 5), -1):
                ref = self.pics[k]
                m = remap(self.im[ref][2], px)
                if m is None:
                    if remap(px, self.im[ref][2]) is None:
                        continue
                    self.pics[k] = i    # the finer one is the reference
                members[k].append(i); self.how[i] = (k, None)
                break
            else:
                self.pics.append(i); members.append([i]); self.how[i] = (len(self.pics) - 1, None)
        for k, ms in enumerate(members):
            ref = self.im[self.pics[k]]
            for i in ms:
                m = remap(ref[2], self.im[i][2])
                assert m is not None, (k, i)
                self.how[i] = (k, {p: self.im[i][1][q] for p, q in m.items()})
        # inks: a scene keeps its order, so moving parts change few bytes
        self.order, self.screen = [], []
        prev = []
        for k, i in enumerate(self.pics):
            _, pal, px = self.im[i]
            if self.mode1(i):
                o = self.four(pal, px)
                self.order.append(o); prev = []
                self.screen.append(interleave(self.pixels1(pal, px, o)))
                continue
            o = list(prev) if len(set(prev) | set(pal)) <= 16 else []
            o += [c for c in sorted(pal, key=lambda c: (sum(rgb(c)), c)) if c not in o]
            self.order.append(o); prev = o
            self.screen.append(interleave(self.mode0(pal, px, o, self.left(i))))

    def left(self, i):
        """The satellite's scene is 16 pixels further left than the others."""
        return 0 if next(f for f, j in self.runs if j == i) < 265 else 16

    def mode1(self, i):
        return LOGOS[0] <= next(f for f, j in self.runs if j == i) < LOGOS[1]

    @staticmethod
    def four(pal, px):
        """Black and the three other colours that serve the picture best."""
        n = [px.count(p) for p in range(len(pal))]
        dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b)))
        best = min(itertools.combinations([c for c in pal if c], 3),
                   key=lambda q: sum(w * min(dist(c, x) for x in (0, *q)) for c, w in zip(pal, n)))
        return [0, *best]

    def pixels1(self, pal, px, order):
        pen = [near(rgb(c), order) for c in pal]
        pic = [[pen[p] for p in px[y * SRC_W + 16:y * SRC_W + 336]] for y in range(H)]
        # a straight edge is one grey all along: where white and black face each
        # other over one soft pixel for a stem's length (the curves are shorter:
        # they stay); the scan's edges drift, and would change their ink halfway
        lev = [[rgb(pal[px[y * SRC_W + 16 + x]])[0] for x in range(320)] for y in range(H)]
        def even(at, n, m, least):
            for u in range(1, n - 1):
                a, was = 0, None
                for v in range(m + 1):
                    k = None
                    if v < m:
                        p, q = at(u - 1, v)[0], at(u + 1, v)[0]
                        k = 1 if p >= 13 and q <= 4 else 2 if q >= 13 and p <= 4 else None
                    if k != was:
                        g = sum(at(u, w)[0] for w in range(a, v)) / max(1, v - a)
                        if was and v - a >= least and g < 13:
                            for w in range(a, v):
                                _, y, x = at(u, w); pic[y][x] = near((g, g, g), order)
                                l, y, x = at(u + (1 if was == 1 else -1), w)
                                if l <= 2:
                                    pic[y][x] = 0
                        a, was = v, k
        even(lambda u, v: (lev[v][u], v, u), 320, H, 24)
        even(lambda u, v: (lev[u][v], u, v), H, 320, 11)
        # the scan's nicks in straight edges: 1-2 pixels between 5 or more of
        # one pen (2 at least on either side); again until none is left
        for x in range(320):
            again = True
            while again:
                again = False
                col = [r[x] for r in pic]
                ends = [y for y in range(1, H) if col[y] != col[y - 1]] + [H]
                for a, b, c, d in zip([0] + ends, ends, ends[1:], ends[2:]):
                    if c - b <= 2 and col[a] == col[c] and min(b - a, d - c) >= 2 and b - a + d - c >= 5:
                        for y in range(b, c):
                            pic[y][x] = col[a]
                        self.nicks = getattr(self, "nicks", 0) + c - b
                        again = True
                        break
        # and the specks at a stem's foot: 1-3 greys under 12 whites or more
        white = near(rgb(max(pal, key=lambda c: sum(rgb(c)))), order)
        for x in range(1, 319):
            n = 0
            for y in range(H - 4):
                if pic[y][x] == white:
                    n += 1
                    continue
                k = next((k for k in range(1, 4) if pic[y + k][x] == white), 0)
                if n >= 12 and k and pic[y][x] and white in (pic[y][x - 1], pic[y][x + 1]):
                    for q in range(k):
                        pic[y + q][x] = white
                n = 0
        rows = bytearray()
        for y in range(H):
            r = pic[y]
            for x in range(0, 320, 4):
                rows.append(sum((r[x + i] & 1) << 7 - i | (r[x + i] >> 1) << 3 - i for i in range(4)))
        return rows

    def mode0(self, pal, px, order, x0):
        pen = [order.index(c) for c in pal]
        pair = {}
        rows = bytearray()
        for y in range(H):
            r = px[y * SRC_W + x0:y * SRC_W + x0 + 320]
            z = []
            for ab in zip(r[::2], r[1::2]):
                p = pair.get(ab)
                if p is None:
                    a, b = ab
                    p = pair[ab] = pen[a] if a == b else pen[near([(u + v) / 2 for u, v in zip(rgb(pal[a]), rgb(pal[b]))], pal)]
                z.append(BITS[p])
            rows += bytes(a & 0xAA | b & 0x55 for a, b in zip(z[::2], z[1::2]))
        return rows

    def inks(self, i, k):
        """64 bytes for the ASIC: image i shown as picture k."""
        _, m = self.how[i]
        border = self.im[i][0]
        if isinstance(m, dict):
            pal = self.im[self.pics[k]][1]
            col = {c: m.get(p, 0) for p, c in enumerate(pal)}
            cs = [col.get(c, 0) for c in self.order[k]]
        else:
            cs = [m] * 16
        cs = (cs + [0] * 16)[:16] + [border] + self.sprite_pal
        return b"".join(bytes(((r << 4) | b, g)) for r, g, b in map(rgb, cs))

    # ---- who is drawn where and when
    def relaxed(self, old, k):
        """Picture k over what the screen holds.  Pictures on for HOLD frames
        or more are exact; in the quick ones a pixel already within one step
        of the Amiga's 16 stays, but the background the fly
        uncovers is exact."""
        fly = FLY[0] <= self.first[k] < FLY[1]
        if self.total[k] >= HOLD:
            return self.screen[k]
        o = self.order[k]
        own = set(self.im[self.pics[k]][1])          # an ink of the scene this picture lacks may turn black
        o = [c if c in own else None for c in o] + [None] * (16 - len(o))
        ref = self.im[self.pics[k]][1]                # its flashes and fades too: every set of inks it gets
        looks = [{ref[p]: rgb(c) for p, c in m.items()} for j, m in self.how.values() if j == k]
        close = [[a == b or (x is not None and y is not None and
                             all(max(abs(u - v) for u, v in zip(l[x], l[y])) <= 1 for l in looks))
                  for b, y in enumerate(o)] for a, x in enumerate(o)]
        new, out = self.screen[k], bytearray(self.screen[k])
        bg = self.screen[self.eye] if fly else None
        ok = {}
        for x, (a, b) in enumerate(zip(old, new)):
            if a != b and not (bg and b == bg[x]):
                t = ok.get((a, b))
                if t is None:
                    t = ok[a, b] = close[PEN[a & 0xAA]][PEN[b & 0xAA]] and close[PEN[a & 0x55]][PEN[b & 0x55]]
                if t:
                    out[x] = a
        return bytes(out)

    @staticmethod
    def delta(old, new, base):
        """[(address, bytes)] that turn screen old into new."""
        out, a, n = [], 0, len(new)
        diff = [x for x in range(n) if old[x] != new[x]]
        i = 0
        while i < len(diff):
            s = e = diff[i]; i += 1
            while i < len(diff) and diff[i] - e <= GAP + 1 and diff[i] - s < 80:
                e = diff[i]; i += 1
            out.append((base + s, new[s:e + 1]))
        return out

    @staticmethod
    def cost(run):
        d = run[1]
        return 38 + (4 * len(d) + 6 if len(d) > 5 and len(set(d)) == 1 else 5 * len(d))

    def schedule(self):
        N = END
        ev = [(f, i) for f, i in self.runs if f < END]
        self.ev = ev
        show = []                      # (from, to, picture, image)
        cur = 0
        for n, (f, i) in enumerate(ev):
            k = self.how[i][0]
            cur = cur if k is None else k
            if show and show[-1][2] == cur:
                show[-1][1] = ev[n + 1][0] if n + 1 < len(ev) else N
            else:
                show.append([f, ev[n + 1][0] if n + 1 < len(ev) else N, cur])
        first = {}
        for f, _, k in show:
            first.setdefault(k, f)
        self.first = first
        self.total = {k: sum(e - f for f, e, j in show if j == k) for k in uses_of(show)}
        self.eye = next(k for f, e, k in show if f <= 1270 < e)
        self.show, self.N, self.memo, self.zx = show, N, {}, {}
        c = (ROOT / "build/intro_cost.bin").read_bytes()
        self.room = [BUDGET - x for x in struct.unpack(f"<{len(c) // 2}H", c)]
        self.room += [min(self.room)] * (N - len(self.room))
        for f in range(*MUSIC[:2]):
            self.room[f] -= 4500
        # which pictures to pack: each in turn, if everything still comes in time
        packed = set()
        self.plan(packed)
        assert not self.late, self.late
        big = [f for f, k, b, size, c, room in self.loads if size > 700]
        for f in big:
            self.plan(packed | {f})
            if not self.late and f in self.saved and self.saved[f] > 100:
                packed.add(f)
        self.plan(packed)
        self.packed = packed
        self.records()

    def change(self, old, k, b):
        """(the picture k over old, its runs on screen b, their cost)"""
        key = old, k, b
        if key not in self.memo:
            want = self.relaxed(old, k)
            runs = self.delta(old, want, SCREENS[b])
            self.memo[key] = want, runs, sum(map(self.cost, runs))
        return self.memo[key]

    def parts(self, old, k, b):
        """The change as packed parts of one bank each: (packed data, bytes and
        NOPs of its tokens, [(offset, NOPs) of its lists])."""
        key = old, k, b
        if key not in self.zx:
            lists, cur, w = [], [], 0
            for r in self.change(old, k, b)[1]:
                if w + self.cost(r) > SLICE:
                    lists.append((self.pack(cur), w)); cur, w = [], 0
                cur.append(r); w += self.cost(r)
            lists.append((self.pack(cur), w))
            out, data, at = [], b"", []
            for d, w in lists + [(None, 0)]:
                if d is None or len(data) + len(d) >= PAGE:
                    z = zxpack.encode(data, CAP)
                    assert zxpack.decode(z) == data
                    out.append((z, [(t[-1] if t[0] != "L" else len(t[1]), token(t))
                                    for t in zxpack.capped(zxpack.parse(data), CAP)], at))
                    data, at = b"", []
                if d is not None:
                    at.append((len(data), w)); data += d
            self.zx[key] = out
        return self.zx[key]

    def plan(self, packed):
        show, N = self.show, self.N
        uses = {}
        for f, e, k in show:
            uses.setdefault(k, []).append(f)
        left = self.room[:]
        jobs = [[] for _ in range(N)]
        self.more = [{} for _ in range(N)]
        self.pre, self.pre_z, self.saved, self.chunks = [], [], {}, []
        free, queue = {0xC4: 0, 0xC5: 0, 0xC6: 0, 0xC7: 0}, 0     # a bank's, the unpacker's first free frame
        # the sprites, once, while nothing else loads
        spr = [(0x4000 + a, bytes(self.sprite_ram[a:a + 64])) for a in range(0, TEXT[4] * 256, 64)]
        f = 470
        for r in spr:
            while left[f] < self.cost(r):
                f += 1
            left[f] -= self.cost(r); jobs[f].append((1, r))
        buf = [[bytes(PAGE), 0, None] for _ in SCREENS]      # content, free from, picture
        flips = {}
        late, self.sent, self.loads, self.where = [], 0, [], {}
        shown = None
        for f, e, k in show:
            b = next((x for x in range(3) if buf[x][2] == k), None)
            if b is None and shown is not None:
                want, runs, c = self.change(buf[shown][0], k, shown)
                if c <= min(INPLACE, left[f]):
                    left[f] -= c; self.sent += c
                    jobs[f][:0] = [(0, r) for r in runs]
                    buf[shown][0], buf[shown][2] = want, k
                    self.loads.append((f, k, shown, len(self.pack(runs)), c, 0))
                    b = shown
            if b is None:
                best = None
                for x in range(3):
                    if x == shown:
                        continue
                    want, runs, c = self.change(buf[x][0], k, x)
                    room = 1 << 30 if f == 0 or buf[x][1] == 0 else sum(left[buf[x][1]:f])
                    again = [u for u in uses.get(buf[x][2], ()) if u > f]
                    keep = max(0, 200 - (again[0] - f)) * 1000 if again else 0
                    q = (c * 1.02 + 60 * 3 > room, c + keep)
                    if best is None or q < best[0]:
                        best = (q, x, runs, c, room, want)
                _, b, runs, c, room, want = best
                t = buf[b][1]
                raw = len(self.pack(runs))
                if f in packed:
                    parts = self.parts(buf[b][0], k, b)
                    self.saved[f] = raw - sum(len(z) + 8 for z, _, _ in parts)
                    self.where[f] = SCREENS[b], [(len(self.chunks) + n, len(l)) for n, (_, _, l) in enumerate(parts)]
                    for z, toks, lists in parts:
                        # screen 0x4000 is drawn from bank 7 at 0xC000, the upper ROM off
                        bank = 0xC7 if b == 1 else min(free, key=lambda q: (free[q], q))
                        cfg, base = (0xC1, 0xC000) if b == 1 else (bank, 0x4000)
                        self.chunks.append(z); no = len(self.chunks) - 1
                        if buf[b][1] == 0:
                            self.pre_z.append((no, bank, cfg, base, [a for a, _ in lists]))
                            continue
                        n = max(queue, free[bank]); i = 0; self.more[min(n, N - 1)]["job"] = (no, bank)
                        while i < len(toks) and n < f:
                            w, m, most = 480, 0, 0       # this frame's tokens: bytes / 8 names their end
                            j = i
                            while j < len(toks) and w + toks[j][1] <= left[n] and m + toks[j][0] <= 2040:
                                rate = m // 8 + 1
                                w += toks[j][1]; m += toks[j][0]; j += 1
                                if 8 * rate <= m or j == len(toks):
                                    most = j, rate, w
                            if most:
                                i, rate, w = most; self.more[n]["rate"] = rate; left[n] -= w
                            n += 1
                        if i < len(toks):
                            late.append((f, k, c, room)); break
                        queue = n; n = max(n, t); was = -1
                        for a, w in lists:
                            while n < f and left[n] < w + (200 if n != was else 0) or n < f and n != was and "draw" in self.more[n]:
                                n += 1
                            if n >= f:
                                late.append((f, k, c, room)); break
                            left[n] -= w + (200 if n != was else 0)
                            if n != was:
                                self.more[n]["draw"] = [0, cfg, base + a]
                            self.more[n]["draw"][0] += 1; was = n
                        free[bank] = n + 1; t = n
                elif t == 0:
                    self.pre += runs
                else:
                    for r in runs:
                        w = self.cost(r)
                        while t < f and left[t] < w:
                            t += 1
                        if t >= f:
                            late.append((f, k, c, room)); t = f - 1
                        left[t] -= w; jobs[t].append((0, r))
                self.sent += c; self.loads.append((f, k, b, raw, c, room))
                buf[b][0], buf[b][2] = want, k
            if shown is not None and shown != b:
                buf[shown][1] = f
            shown = b
            if not flips or flips[max(flips)] != SCREENS[b] >> 10:
                flips[f] = SCREENS[b] >> 10
            if late:
                break
        self.jobs, self.flips = jobs, flips
        self.late = late
        self.left = left

    def records(self):
        ev, N, jobs, flips = self.ev, self.N, self.jobs, self.flips
        for f in range(*MUSIC[:2]):
            assert not self.more[f].get("job") and not self.more[f].get("rate"), f
            self.more[f]["rate"] = MUSIC[2]
        self.more[MUSIC[0]]["first"] = 1; self.more[MUSIC[1]]["second"] = 1
        at = dict(ev)
        cur, inks, spr_on, mode, self.recs = 0, None, 0, 0, []
        for n in range(N):
            flags, head = 0, b""
            if n in at:
                i = at[n]
                k = self.how[i][0]
                cur = cur if k is None else k
                p = self.inks(i, cur)
                if p != inks:
                    flags |= 1; head += p; inks = p
            if n in flips:
                flags |= 2; head += bytes((flips[n],))
            if n in at:
                s = 0x09 if at[n] in self.sprite_on else 0
                if s != spr_on:
                    flags |= 4; head += bytes((s,)); spr_on = s
            if n in flips and self.mode1(self.pics[cur]) != mode:
                mode = 1 - mode
                flags |= 0x20; head += bytes((0x80 | mode,))
            body = b""
            for kind, bit in ((1, 8), (0, 0x10)):
                rs = [r for t, r in jobs[n] if t == kind]
                if rs:
                    flags |= bit; body += self.pack(rs)
            if self.more[n]:
                flags |= 0x40
            self.recs.append((flags, head + body, self.more[n]))

    @staticmethod
    def extra(m, where):
        """The record's last field; where: a packed picture's cart page and address."""
        if not m:
            return b""
        fl, out = 0, b""
        if "draw" in m:
            fl |= 1; out += struct.pack("<BBH", *m["draw"])
        if "job" in m:
            no, bank = m["job"]
            fl |= 2; out += struct.pack("<BHBB", *where[no], bank, 255)
        fl |= 8 * m.get("first", 0) | 16 * m.get("second", 0)
        if "rate" in m:
            fl |= 4; out += bytes((m["rate"],))
        return bytes((fl,)) + out

    @staticmethod
    def pack(runs):
        out, end = bytearray(), None
        for a, d in runs:
            for o in range(0, len(d), 80):
                x = d[o:o + 80]
                near = end is not None and 0 <= a + o - end < 255
                h = bytes((a + o - end + 1,)) if near else struct.pack("<BH", 0, a + o)
                end = a + o + len(x)
                if len(x) > 5 and len(set(x)) == 1:
                    out += bytes((0x80 | len(x),)) + h + x[:1]
                else:
                    out += bytes((len(x),)) + h + x
        return bytes(out) + b"\0"

    def stream(self):
        """The preload (records without inks, played at once), then the frames;
        each page's rest is packed pictures."""
        recs, cur = [], []
        n = 0
        for no, bank, cfg, base, lists in self.pre_z:
            recs.append((0x40, b"", {"job": (no, bank), "rate": 0}))
            recs.append((0x40, b"", {"draw": [len(lists), cfg, base]}))
        for r in self.pre:
            cur.append(r); n += len(r[1]) + 4
            if n > 3000:
                recs.append((0x10, self.pack(cur), {})); cur, n = [], 0
        if cur:
            recs.append((0x10, self.pack(cur), {}))
        self.npre = len(recs)
        recs += self.recs
        # the packed pictures, large ones first, where they fit best
        text = self.text_at = [0] * len(self.chunks)
        size = [1 + len(b) + len(self.extra(m, [(0, 0)] * len(self.chunks))) for _, b, m in recs]
        for n in range(-(-(sum(size) + sum(map(len, self.chunks))) // PAGE), 99):
            room, on = [PAGE] * n, [[] for _ in range(n)]
            for no in sorted(range(len(self.chunks)), key=lambda i: -len(self.chunks[i])):
                j = min((j for j in range(n) if room[j] >= len(self.chunks[no])), key=lambda j: room[j], default=None)
                if j is None:
                    break
                room[j] -= len(self.chunks[no]); on[j].append(no)
            else:
                on = [q for _, q in sorted(zip(room, on), key=lambda q: -q[0])]; room.sort(reverse=True)
                pg, p, ends = 0, 0, set()     # do the records fit in the rest?
                for j, z in enumerate(size):
                    if p + z > room[pg]:
                        ends.add(j - 1); pg += 1; p = 0
                        if pg == n or z > room[pg]:
                            break
                    p += z
                else:
                    break
        if n > len(PAGES):
            raise SystemExit(f"hwshow: {n} pages, {len(PAGES)} free")
        for j in range(n):
            a = PAGE
            for no in on[j]:
                a -= len(self.chunks[no]); text[no] = PAGES[j], 0xC000 + a
        pages, p = [], bytearray()
        for j, (fl, b, m) in enumerate(recs):
            last = j in ends
            p += bytes((fl | (0x80 if last else 0),)) + b + self.extra(m, text)
            if last or j == len(recs) - 1:
                q = len(pages); p = p.ljust(room[q], b"\0")
                pages.append(bytes(p) + b"".join(self.chunks[no] for no in reversed(on[q]))); p = bytearray()
                assert len(pages[-1]) == PAGE
        while len(pages) < n:                  # (packed pictures only)
            q = len(pages); pages.append(bytes(room[q]) + b"".join(self.chunks[no] for no in reversed(on[q])))
        self.free = sum(room) - sum(size)
        return pages


def again(s):
    """-> build/show_hw.json: where the picture HARDWIRED (frame AGAIN) is in the pages, for the end credits (tools/hwend.py): its packed piece holds
    what differed from the screen it was drawn over; "fix": what is missing when that is black."""
    import json
    base, parts = s.where[AGAIN]; k = s.how[dict(s.ev)[AGAIN]][0]; ram = bytearray(0x10000); assert len(parts) == 1, parts
    d = zxpack.decode(s.chunks[parts[0][0]]); p = 0
    for _ in range(parts[0][1]):
        a = 0
        while d[p]:
            l, g = d[p], d[p + 1]; p += 2
            if g:
                a += g - 1
            else:
                a = d[p] | d[p + 1] << 8; p += 2
            n = l & 0x7F; ram[a:a + n] = d[p:p + 1] * n if l & 0x80 else d[p:p + n]; p += 1 if l & 0x80 else n; a += n
        p += 1
    want = s.screen[k]; fix = s.pack(s.delta(bytes(ram[base:base + PAGE]), want, base)); page, at = s.text_at[parts[0][0]]
    (ROOT / "build/show_hw.json").write_text(json.dumps(dict(page=page, at=at, base=base, lists=parts[0][1], size=len(d), fix=fix.hex(), order=s.order[k], screen=want.hex())))
    print(f"  HARDWIRED for the end: page {page}, {at:#x}, {len(d)} bytes in {parts[0][1]} lists, to be mended {len(fix)}")


def gam(v):
    return 16 + 18 * (v.bit_length() - 1)


def token(t):
    """NOPs of a token in unpack.inc, a little over."""
    if t[0] == "L":
        return gam(len(t[1])) + 36 + 6 * len(t[1])
    if t[0] == "R":
        return gam(t[1]) + 47 + 6 * t[1]
    return gam((t[1] - 1 >> 8) + 1) + gam(t[2] - 1) + 70 + 6 * t[2]


def unpacker(d, p, out):
    """unpack.inc: next(it) after setting it[0] to the bytes wanted."""
    want, mask, cur, made, last, kind = [0], 0, 0, 0, 0, "L"
    def bit():
        nonlocal p, mask, cur
        if not mask:
            cur = d[p]; p += 1; mask = 0x80
        v = bool(cur & mask); mask >>= 1
        return v
    def gamma():
        v = 1
        while not bit():
            v = v << 1 | bit()
        return v
    def go():
        nonlocal p, made, last, kind
        lim = 0
        while True:
            lim = made + want[0]
            while made < lim:
                if kind == "L":
                    n = gamma(); out[made:made + n] = d[p:p + n]; p += n; made += n
                    kind = "M?"
                    continue
                if kind == "M?":
                    new = bit()
                else:
                    if not bit():
                        kind = "L"; continue
                    new = True
                if new:
                    m = gamma()
                    if m == 256:
                        want[0] = -1; yield; return
                    last = (m - 1) * 256 + d[p] + 1; p += 1; n = gamma() + 1
                else:
                    n = gamma()
                for _ in range(n):
                    out[made] = out[made - last]; made += 1
                kind = "M"
            yield
    return want, go()


def play(pages, npre):
    """Python copy of show.inc: yields (frame, screens, R12, inks, sprites on,
    their data, mode)."""
    ram, asic = bytearray(0x10000), bytearray(0x4000)
    bank, job = {b: bytearray(PAGE) for b in range(0xC4, 0xC8)}, None
    r12, inks, mag, mode = 0x30, bytes(64), 0, 0
    pg, p, n = 0, 0, -npre
    def runs(d, p, dst, base):
        a = 0
        while d[p]:
            l = d[p]; g = d[p + 1]; p += 2
            if g:
                a += g - 1
            else:
                a = (d[p] | d[p + 1] << 8) - base; p += 2
            if l & 0x80:
                l &= 0x7F; dst[a:a + l] = d[p:p + 1] * l; p += 1
            else:
                dst[a:a + l] = d[p:p + l]; p += l
            a += l
        return p + 1
    while pg < len(pages):
        d = pages[pg]
        fl = d[p]; p += 1
        if fl & 1:
            inks = d[p:p + 64]; p += 64
        if fl & 2:
            r12 = d[p]; p += 1
        if fl & 4:
            mag = d[p]; p += 1
        if fl & 0x20:
            mode = d[p] & 3; p += 1
        if fl & 8:
            p = runs(d, p, asic, 0x4000)
        if fl & 0x10:
            p = runs(d, p, ram, 0)
        if fl & 0x40:
            m = d[p]; p += 1
            if m & 1:
                c, cfg, a = struct.unpack_from("<BBH", d, p); p += 4; a &= 0x3FFF
                for _ in range(c):
                    a = runs(bank[0xC7 if cfg == 0xC1 else cfg], a, ram, 0)
            if m & 2:
                q, a, b, _ = struct.unpack_from("<BHBB", d, p); p += 5
                job = unpacker(pages[PAGES.index(q)], a - 0xC000, bank[b])
            if m & 8:
                job = None             # (the music's)
            if m & 4:
                if job and job[0][0] >= 0:
                    job[0][0] = 8 * d[p] or 1 << 20; next(job[1])
                p += 1
        if n >= 0:                     # (what the beam sees: hwshow plans for nothing late)
            yield n, ram, r12, inks, mag, asic, mode
        if fl & 0x80:
            pg += 1; p = 0
        n += 1
        if n >= END:
            return


def main():
    s = Show()
    pages = s.stream()
    B = ROOT / "build"; B.mkdir(exist_ok=True)
    (B / "show.bin").write_bytes(b"".join(x.ljust(PAGE, b"\0") for x in pages))
    for lo, x in ((1, pages[:12]), (20, pages[12:])):      # the files for mkxpr.py
        (B / f"show_{lo}.bin").write_bytes(b"".join(x))
    again(s)
    (B / "show_n.inc").write_text(
        "; tools/hwshow.py: records played before the first frame, frames, the stream's cart pages\n"
        f"SHOW_PRE equ {s.npre}\nSHOW_N   equ {len(s.recs)}\n"
        f"TEXT_X   equ {(TEXT[2] - 20) * 2}\nTEXT_Y   equ {TEXT[3] + 10}\nTEXT_N   equ {TEXT[4]}\n"
        "        macro SHOW_PAGES\n        defb " + ",".join(map(str, PAGES[:len(pages)])) + "\n        endm\n")
    # check 1: the colours on screen against the Amiga's, whatever the plan was
    ink = lambda b, p: (b[2 * p] >> 4, b[2 * p + 1] & 15, b[2 * p] & 15)
    worst = [0, 0]; seen = None; at = dict(s.ev); img = cur = None
    for n, ram, r12, inks, mag, asic, mode in play(pages, s.npre):
        if n not in at:
            continue
        img = at[n]; k = s.how[img][0]; cur = cur if k is None else k
        scr = ram[r12 << 10:(r12 << 10) + PAGE]
        fly = FLY[0] <= n < FLY[1]
        for a, b in {(a, b) for a, b in zip(scr, s.screen[cur]) if a != b}:
            for m in (0xAA, 0x55):
                d = max(abs(u - v) for u, v in zip(ink(inks, PEN[a & m]), ink(inks, PEN[b & m])))
                worst[fly] = max(worst[fly], d)
    # check 2: the stream, played = every picture and ink planned, on a screen nobody writes to
    bad = exact = shows = 0; at = dict(s.ev); cur = seen = None
    for n, ram, r12, inks, mag, asic, mode in play(pages, s.npre):
        if n in at:
            i = at[n]; k = s.how[i][0]; cur = cur if k is None else k
        img = at.get(n, img if n else None)
        base = r12 << 10
        scr = ram[base:base + PAGE]
        if (r12, cur) != seen:
            seen = (r12, cur); same = s.relaxed(scr, cur) == scr
            exact += scr == s.screen[cur]; shows += 1
        same = same and mode == s.mode1(s.pics[cur])
        ok = same and inks == s.inks(img, cur) and bool(mag) == (img in s.sprite_on)
        bad += not ok
    used = [a - b for a, b in zip(s.room, s.left)]
    print(f"  {len(s.im)} images = {len(s.pics)} pictures + inks; {len(s.ev)} changes; {sum(map(len, pages)) // 1024} KB, "
          f"{len(pages)} pages; busiest frame {max(used)} NOPs, late {len(s.late)}, wrong frames {bad} of {len(s.recs)}"
          f"; steps off the Amiga's colour at worst {worst[0]}, the fly {worst[1]}; {exact} of {shows} showings exact, the quick rest within a step")
    print(f"  packed: {len(s.packed)} pictures, {sum(s.saved.values())} bytes less; {s.free} bytes free in the pages")
    if s.late:
        print("  late:", s.late[:12])
    bad += worst[0] > 1 or worst[1] > 1
    print("[hwshow] VERIFIED" if not bad and not s.late else "[hwshow] DIVERGED")
    return 0 if not bad and not s.late else 1


if __name__ == "__main__":
    sys.exit(main())
