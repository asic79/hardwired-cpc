#!/usr/bin/env python3
"""[hwcred]: Hardwired's credits (data/credits/credits.xz, by
tools/amiga/credits_frames.py) -> build/cred.bin, cred_n.inc for
src/hw/credits.inc.  Mode 1, every pixel and every position of the original,
256 lines at 50 Hz: a line of text is a strip in screen RAM, and the split
screen + the vertical soft scroll put it where it belongs, up to 6 a frame.
The gleam (a texture that stays still on the screen) has a few looks a line.

RAM: 12 slots of 4 character rows, 6 at 0xC000 and 6 at 0x0000; 0x4000 is
blank.  The strips (29 rows of 76 bytes) come packed, 7 a job, into the RAM
banks 0xC6 / 0xC7, and from there into a slot in two halves.

The script, a record a frame: flags, then what they say, in this order:
  0x01 display: slot at the top (12 = blank), its row, events, then per event
       its line, slot | first row << 4
  0x08 inks 1-3 (6 bytes)            0x04 job: page, address, bank, rate
  0x02 copy: bank, from, to, rows    0x20 clear 4K: high byte
  0x10 unpack: calls
  0 = nothing for as many frames as the next byte says; 0xFF = the end:
  the next part's code is loaded (hwzoom.py)"""
import itertools
import lzma
import pathlib
import struct
import sys

import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE, FIRST = 0x4000, 82               # cart pages from here
W, ROWS, LEAD, GONE = 76, 29, 3, 999
SLOTS, BLANK, SIZE = 12, 12, W * ROWS
CAP, RATE = 64, 48                     # the unpacker's: longest match, bytes a call at least
BUDGET, EVENT = 10600, 120             # NOPs a frame for it, and what a split takes of them
ACE_Y = 12                             # AceDL screenshots: the top line, for test_hwcred.py
HAND = 1000                            # = hwzoom.START
LOOKS = (12, 12, 8)                    # strips a group
CLEARS = [0x40 + 16 * i for i in range(4)] + [0xC0 + 16 * i for i in range(4)] + [16 * i for i in range(4)]


def load():
    d = lzma.decompress((ROOT / "data/credits/credits.xz").read_bytes())
    assert d[:4] == b"HWC1"
    p, out = 4, []
    while p < len(d):
        at, n, c, k = struct.unpack_from("<HHBB", d, p); p += 6
        pal = struct.unpack_from(f"<{c}H", d, p); p += 2 * c
        lines = []
        for _ in range(k):
            h, m = d[p], d[p + 1]; p += 2
            looks = {}
            for _ in range(m):
                y, = struct.unpack_from("<h", d, p); p += 2
                looks[y] = d[p:p + h * 304]; p += h * 304
            lines.append((h, looks))
        pos = [struct.unpack_from(f"<{k}h", d, p + 2 * k * i) for i in range(n)]; p += 2 * k * n
        out.append((at, pal, lines, pos))
    return out


rgb = lambda c: (c >> 8, c >> 4 & 15, c & 15)


def three(pal, count):
    """The three 12-bit inks that serve the seven colours best -> inks, {pen: ink}."""
    best = None
    s = sorted(range(1, len(pal)), key=lambda i: sum(rgb(pal[i])))
    for a, b in itertools.combinations(range(1, len(s)), 2):
        err, inks, to = 0, [], {}
        for j, part in enumerate((s[:a], s[a:b], s[b:])):
            w = sum(count[i] for i in part) or 1
            c = [round(sum(count[i] * rgb(pal[i])[q] for i in part) / w) for q in range(3)]
            inks.append(c[0] << 8 | c[1] << 4 | c[2])
            for i in part:
                to[i] = j + 1
                err += count[i] * sum((x - y) ** 2 for x, y in zip(c, rgb(pal[i])))
        if best is None or err < best[0]:
            best = err, inks, to
    return best[1], best[2]


def diff(a, b):
    return sum(x != y for x, y in zip(a, b))


def steps(data):
    """What every up_step of a packed job does -> [(bytes there after it, NOPs)]."""
    pairs = lambda v: 17 * (v.bit_length() - 1) + 14
    out, at, lim, cost, off = [], 0, RATE, 160, 0
    toks = zxpack.capped(zxpack.parse(data), CAP)
    for i, t in enumerate(toks):
        if t[0] == "L":
            n = len(t[1]); cost += pairs(n) + 32
        elif t[0] == "R":
            n = t[1]; cost += pairs(n) + 50
        else:
            off, n = t[1], t[2]; cost += pairs(n - 1) + pairs((off - 1 >> 8) + 1) + 75
        at += n; cost += 6 * n
        if at >= lim:
            out.append((at, cost)); lim, cost = at + RATE, 160
    return out + [(at, cost + 150)]


class Credits:
    def __init__(self):
        self.groups = []
        for (at, pal, lines, pos), most in zip(load(), LOOKS):
            settled = max(set(pos), key=pos.count)
            count = [0] * len(pal)
            for (h, looks), y in zip(lines, settled):
                for v in looks[y]:
                    count[v] += 1
            inks, to = three(pal, count)
            tr = bytes(to.get(i, 0) for i in range(256))
            pix = [{y: im.translate(tr) for y, im in looks.items()} for _, looks in lines]
            # the settled look of every line, then whatever helps most
            near = [[(min(px, key=lambda q: abs(q - p[k])) if p[k] != GONE else None) for p in pos]
                    for k, px in enumerate(pix)]
            use = [{y: r.count(y) for y in set(r) - {None}} for r in near]
            pick = [[y] for y in settled]
            dist = [{} for _ in pix]
            def d(k, a, b):
                key = (min(a, b), max(a, b))
                if key not in dist[k]:
                    dist[k][key] = diff(pix[k][a], pix[k][b])
                return dist[k][key]
            while sum(map(len, pick)) < most:
                k, y = max(((k, y) for k in range(len(pix)) for y in use[k] if y not in pick[k]),
                           key=lambda t: sum(n * max(0, min(d(t[0], q, p) for p in pick[t[0]]) - d(t[0], q, t[1]))
                                             for q, n in use[t[0]].items()))
                pick[k].append(y)
            want = [[None if y is None else sorted(pick[k], key=lambda p: d(k, y, p)) for y in near[k]]
                    for k in range(len(pix))]
            self.groups.append(dict(at=at, inks=inks, h=[h for h, _ in lines], pix=pix, pos=pos, pick=pick,
                                    want=want, settled=settled))
        self.end = self.groups[-1]["at"] + len(self.groups[-1]["pos"])

    @staticmethod
    def strip(px, h):
        out = bytearray()
        for a in range(0, h * 304, 4):
            p = px[a:a + 4]
            out.append(sum((v & 1) << 7 - i | (v >> 1) << 3 - i for i, v in enumerate(p)))
        return bytes(out).ljust(SIZE, b"\0")

    # ---- what is copied when, and which look a frame can show
    def schedule(self):
        """-> per frame the operations; self.show[t] = [(line's y, h, slot)] top to bottom."""
        T = self.end + 1
        ops = [dict() for _ in range(T)]
        for i, hi in enumerate(CLEARS):
            ops[1 + i]["clear"] = hi
        jobs, items = [], []                         # items: (group, line, look)
        for g, G in enumerate(self.groups):
            first = {}
            for i in range(len(G["pos"])):
                for k in range(len(G["pix"])):
                    if G["want"][k][i]:
                        first.setdefault((k, G["want"][k][i][0]), i)
            # every line needs one look in time, so the first of every line leads
            order, seen = [], set()
            for (k, y), i in sorted(first.items(), key=lambda t: t[1]):
                order.append((i if k not in seen else i + 40, k, y)); seen.add(k)
            items.append([(g, k, y) for _, k, y in sorted(order)])
            for a in range(0, len(items[-1]), 7):
                jobs.append(items[-1][a:a + 7])
        self.jobs = jobs
        gone = {}                                    # (group, line) -> the frame after its last
        for g, G in enumerate(self.groups):
            for k in range(len(G["pix"])):
                gone[g, k] = G["at"] + max(i for i, p in enumerate(G["pos"]) if p[k] != GONE) + 1
        slots = [0] * SLOTS                          # free from this frame on
        self.ready = {}                              # look -> (slot, from frame)
        t, bank_free, half, self.blits = 1 + len(CLEARS), [0, 0], [], []
        running = None                               # (job number, steps done)
        started = self.top = 0
        plans = [steps(b"".join(self.strip(self.groups[g]["pix"][k][y], self.groups[g]["h"][k]) for g, k, y in j))
                 for j in jobs]
        splits = [0] * T                             # (as many as there can be: the looks do not matter)
        for G in self.groups:
            for i, p in enumerate(G["pos"]):
                splits[G["at"] + i] = 2 * sum(y != GONE for y in p)
        waiting = []                                 # unpacked, to copy: (item, bank, address)
        left = {}
        for t in range(1 + len(CLEARS), T):
            o = ops[t]
            if half:
                o["copy"] = half.pop(0)
                if not half:
                    it, s = o["copy"][4]; self.ready[it] = (s, t + 1)
                    left[o["copy"][5]] -= 1
                    if not left[o["copy"][5]]:
                        bank_free[o["copy"][5] % 2] = t + 1
                continue
            if waiting:
                it, b, a, j = waiting[0]
                s = min(range(SLOTS), key=lambda s: slots[s])
                if slots[s] <= t:
                    waiting.pop(0)
                    slots[s] = gone[it[0], it[1]]
                    base = (0xC000 if s < 6 else 0) + s % 6 * 320 + 2
                    adr = lambda r: base + (r & 7) * 0x800 + (r >> 3) * 80
                    half = [(b, a, adr(LEAD), 15, (it, s), j), (b, a + 15 * W, adr(LEAD + 15), 14, (it, s), j)]
                    o["copy"] = half.pop(0)
                    continue
            if running is None and started < len(jobs) and bank_free[started % 2] <= t:
                o["job"] = started; running = [started, 0]; left[started] = len(jobs[started])
                bank_free[started % 2] = 1 << 30; started += 1
            if running:
                j, at = running
                room, before, n = BUDGET - EVENT * splits[t], at and plans[j][at - 1][0] // SIZE, 0
                while at < len(plans[j]) and (not n or plans[j][at][1] <= room):
                    room -= plans[j][at][1]; at += 1; n += 1
                o["unpack"] = n; self.top = max(self.top, n)
                for i in range(before, plans[j][at - 1][0] // SIZE):
                    waiting.append((jobs[j][i], 0xC6 + j % 2, 0x4000 + i * SIZE, j))
                running = [j, at] if at < len(plans[j]) else None
        assert started == len(jobs) and not waiting and not half and running is None
        self.late = 0; self.show = [[] for _ in range(T)]; self.best = [0, 0]
        for g, G in enumerate(self.groups):
            free = max([gone[g - 1, k] for k in range(len(self.groups[g - 1]["pix"]))]) if g else len(CLEARS) + 1
            ops[free + 1]["inks"] = G["inks"]
            for i, p in enumerate(G["pos"]):
                t = G["at"] + i
                for k, y in enumerate(p):
                    if y == GONE:
                        continue
                    have = [q for q in G["want"][k][i] if (g, k, q) in self.ready and self.ready[g, k, q][1] <= t]
                    if not have:
                        self.late += 1; continue
                    self.best[have[0] != G["want"][k][i][0]] += 1
                    self.show[t].append((y, G["h"][k], self.ready[g, k, have[0]][0], (g, k, have[0])))
                self.show[t].sort()
        return ops

    @staticmethod
    def events(strips):
        """-> (top slot, its row), [(line, slot, first row)]"""
        top, ev, end = (BLANK, 0), [], None         # end = the line after the last text
        for y, h, s, _ in strips:
            if y + h <= 0 or y > 255:
                continue
            if y <= LEAD:
                top, end = (s, LEAD - y), y + h
                continue
            if end is None:                          # blank from the top
                a = max(4, y - LEAD)                  # (no interrupt before line 1)
            else:
                gap = y - end
                assert gap >= 0
                if y - max(4, end + 1) >= 3:
                    b = max(4, end + 1); ev.append((b, BLANK, 0)); a = max(y - LEAD, b + 3)
                else:
                    a = min(y, max(4, end + 1, y - LEAD))
            ev.append((a, s, a - y + LEAD)); end = y + h
        if end is not None and end + 1 <= 255:
            ev.append((max(4, end + 1), BLANK, 0))
        ev = [e for e in ev if e[0] <= 255]
        for a, b in zip(ev, ev[1:]):
            assert b[0] - a[0] >= 3, ev
        return top, ev

    def build(self):
        ops = self.schedule()
        script, prev, idle = bytearray(), ((BLANK, 0), []), 0
        packed = [zxpack.encode(b"".join(self.strip(self.groups[g]["pix"][k][y], self.groups[g]["h"][k])
                                         for g, k, y in j), CAP) for j in self.jobs]
        recs = []
        for t in range(1, len(ops)):
            o, fl, body = ops[t], 0, b""
            e = self.events(self.show[t])
            if e != prev:
                fl |= 1; prev = e
                body += bytes((e[0][0], e[0][1], len(e[1]))) + b"".join(bytes((a, s | r << 4)) for a, s, r in e[1])
            if "inks" in o:
                fl |= 8
                body += b"".join(bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15)) for c in o["inks"])
            if "job" in o:
                fl |= 4
                body += b"\xAA" * 3 + bytes((0xC6 + o["job"] % 2, RATE))
            if "copy" in o:
                fl |= 2
                b, a, to, n = o["copy"][:4]
                body += struct.pack("<BHHB", b, a, to, n)
            if "clear" in o:
                fl |= 0x20; body += bytes((o["clear"],))
            if "unpack" in o:
                fl |= 0x10; body += bytes((o["unpack"],))
            recs.append((fl, body, o.get("job")))
        n = 0
        fix = []
        while n < len(recs):
            fl, body, job = recs[n]
            if not fl:
                m = n
                while m < len(recs) and not recs[m][0] and m - n < 255:
                    m += 1
                script += bytes((0, m - n)); n = m
                continue
            if job is not None:
                fix.append((len(script) + 1 + body.index(b"\xAA\xAA\xAA"), job))
            script += bytes((fl,)) + body; n += 1
        for left in range(HAND - len(recs) - 1, 0, -255):    # the next part starts in frame HAND
            script += bytes((0, min(left, 255)))
        script += b"\xFF"
        pages = [bytearray(script)]
        at = {}
        for j in sorted(range(len(packed)), key=lambda j: -len(packed[j])):
            n = next((n for n, x in enumerate(pages) if len(x) + len(packed[j]) <= PAGE), None)
            if n is None:
                n = len(pages); pages.append(bytearray())
            at[j] = (n, 0xC000 + len(pages[n])); pages[n] += packed[j]
        for p, j in fix:
            pages[0][p:p + 3] = bytes((FIRST + at[j][0], at[j][1] & 255, at[j][1] >> 8))
        self.sizes = len(script), [len(x) for x in packed], [SIZE * len(j) for j in self.jobs]
        self.pages = [bytes(x).ljust(PAGE, b"\0") for x in pages]
        return self.pages

    def picture(self, t):
        """The 320 x 256 pens frame T should show (4 pixels in, 304 wide, black)."""
        out = [bytes(320)] * 256
        for y, h, _, (g, k, q) in self.show[min(t, len(self.show) - 1)] if t < len(self.show) else ():
            px = self.groups[g]["pix"][k][q]
            for r in range(h):
                if 0 <= y + r < 256:
                    out[y + r] = bytes(8) + px[r * 304:r * 304 + 304] + bytes(8)
        return out


MA = [(0x3000 if s < 6 else 0) + s % 6 * 160 for s in range(12)] + [0x1000]


def play(pages, until):
    """The cart's part in Python, and the CRTC's: yields (frame, inks, 256 rows of 80 bytes)."""
    d, p = pages[0], 0
    ram, banks = bytearray(b"\x55" * 65536), {0xC6: bytearray(PAGE), 0xC7: bytearray(PAGE)}
    inks, disp, wait = [0, 0, 0], ((BLANK, 0), []), 0
    for t in range(1, until):
        if wait:
            wait -= 1
        elif d[p] == 0xFF:
            pass
        elif not d[p]:
            wait = d[p + 1] - 1; p += 2
        else:
            fl = d[p]; p += 1
            if fl & 1:
                top, n = (d[p], d[p + 1]), d[p + 2]; p += 3
                disp = top, [(d[p + 2 * i], d[p + 2 * i + 1] & 15, d[p + 2 * i + 1] >> 4) for i in range(n)]; p += 2 * n
            if fl & 8:
                inks = [(d[p + 2 * i] >> 4) << 8 | d[p + 2 * i + 1] << 4 | d[p + 2 * i] & 15 for i in range(3)]; p += 6
            if fl & 4:
                pg, a, b, _ = struct.unpack_from("<BHBB", d, p); p += 5
                x = zxpack.decode(pages[pg - FIRST][a - 0xC000:])
                banks[b][:len(x)] = x               # (at once: schedule() waits for every byte)
            if fl & 2:
                b, a, to, n = struct.unpack_from("<BHHB", d, p); p += 6
                for _ in range(n):
                    ram[to:to + W] = banks[b][a - 0x4000:a - 0x4000 + W]; a += W
                    to += 0x800
                    if not to & 0x3800:
                        to = (to - 0x4000 & 0xFFFF) + 80
            if fl & 0x20:
                ram[d[p] << 8:(d[p] << 8) + 0x1000] = bytes(0x1000); p += 1
            p += fl >> 4 & 1
        (s, r), ev = disp
        ma, v, rows, on = MA[s] + (r >> 3) * 40, r & 7, [], dict((a, (q, f)) for a, q, f in ev)
        for y in range(256):
            if y in on:
                q, f = on[y]; ma, v = MA[q], f - y & 7
            ra = y + v & 7
            a = (ma >> 12) << 14 | ra << 11 | (ma & 0x3FF) << 1
            row = bytes(ram[(a & 0xF800) | (a + i & 0x7FF)] for i in range(80)); rows.append(row)
            if ra == 7:
                ma += 40
        yield t, inks, rows


def pens(row):
    return bytes((b >> 7 - i & 1) | (b >> 3 - i & 1) << 1 for b in row for i in range(4))


def main():
    c = Credits(); pages = c.build()
    B = ROOT / "build"; B.mkdir(exist_ok=True)
    (B / "cred.bin").write_bytes(b"".join(pages))
    (B / "cred_n.inc").write_text(f"; tools/hwcred.py\nCR_PAGE equ {FIRST}\nCR_W    equ {W}\n"
                                  "        macro CR_MA\n        defw " + ",".join(map(str, MA)) + "\n        endm\n")
    print(f"  {sum(len(j) for j in c.jobs)} strips of 13 lines, {sum(c.sizes[2])} -> {sum(c.sizes[1])} bytes in "
          f"{len(c.jobs)} jobs; script {c.sizes[0]} bytes; {len(pages)} pages; strips not there in time {c.late}; "
          f"looks shown {c.best[0]} nearest, {c.best[1]} next best")
    wrong = 0; n = 0
    step = 1 if "all" in sys.argv else 7
    memo = {}
    for t, inks, rows in play(pages, c.end + 3):
        if t % step and t > 60:
            continue
        n += 1
        want = c.picture(t)
        got = [memo.setdefault(r, None) or memo.__setitem__(r, pens(r)) or memo[r] for r in rows]
        if t > len(CLEARS):
            wrong += got != want
    ok = not wrong and not c.late
    print(f"  {n} frames played as the CRTC would, {wrong} differ; inks", [[hex(i) for i in G["inks"]] for G in c.groups])
    print("[hwcred] VERIFIED" if ok else "[hwcred] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
