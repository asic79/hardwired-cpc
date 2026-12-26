#!/usr/bin/env python3
"""[hwmusic]: compile data/cpc/hardwired_dma_data into the streams the cart's
player (src/hw/music.inc) turns into three sound-DMA lists a video frame, then
check them: a model of the ASIC's DMA runs the lists and every line's PSG
state is compared with the source tables.

A video frame is 312 lines.  The source has 100 Hz ticks of 156.25 lines; here
a tick is 156 lines (0.16 % faster, the pitch unchanged), so a pattern of the
Amiga module (64 rows) is exactly 128 video frames.  Each pattern is compiled
once, on its own - it restates every register - and the remix
(src/hw/remix.txt -> build/order.bin) plays them in any order.

The drums are a volume a line, 4 bits (high nibble first), 156 bytes a frame.
Every distinct frame is put together from at most PIECES pieces (assemble()):
bytes some earlier frame stored, or new ones.  They fill the holes of the cart
(HOLES: the three kernel copies, half-empty pages), then the pages from 33 on.
  the frames' lists: bytes that follow, then the pieces:
    1-156          so many bytes from where the last new ones ended
    157, n                     n of silence
    158, address, page, n      new ones from a new place
    160 + page, address, n     bytes stored before
  or a 0: page, address of the next list.
build/music.bin, from cart page 33: the rest of the new bytes, then the
patterns, each packed (tools/zxpack.py; src/hw/unpack.inc unpacks the next one
into a RAM bank while one plays); build/mus_*.bin: what is in the holes.  A
pattern is one record a video frame:
  flags     0: the drums go on with the next list, else
  [page, address of the list; of its new bytes]   list's page 0xFF = silence
  channel 0's list, channel 2's list, each:
    n groups, a group = raw count, raw words, cycle count, [level, count x
    (high - 1, low - 1)]
build/order.bin: see plan().
The DMA takes one line a LOAD and n lines a PAUSE n (GX4000)."""
import bisect
import csv
import hashlib
import os
import pathlib
import pickle
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hwmod  # noqa: E402
import zxpack  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "data/cpc/hardwired_dma_data"
OUT = ROOT / "build"
LINES, TICK, PAGE = 312, 156, 0x4000
# the converted tune's pattern order (the Amiga module "global trash 3 v2")
MODULE = [7, 7, 7, 7, 52, 52, 52, 52, 53, 53, 53, 53, 54, 54, 54, 54, 39, 37, 38, 37, 38, 37,
          38, 37, 55, 31, 31, 31, 31, 56, 56, 56, 56, 57, 57, 58, 58, 57, 57, 58, 58, 58, 58, 33,
          33, 33, 32, 31, 31, 31, 31, 27, 27, 40, 45, 29, 29, 30, 20, 21, 20, 22, 23, 24, 25, 6,
          6, 6, 6, 39, 0, 0, 0, 0, 59, 59, 59, 59, 60, 60, 60, 60, 61, 61, 61, 61, 62, 62,
          63, 63, 63, 63, 44, 44, 44, 44, 41, 41, 41, 41, 42, 42, 42, 42, 0, 0, 6, 6, 6, 6,
          10, 11, 12, 13, 14, 15, 16, 17, 18, 7, 7, 7, 7, 7, 7, 7, 7]
OWN = {8: "A", 10: "C"}               # the registers a SID voice takes over
DIGI_PAGE = 33                         # cart page: the drums, then the streams
PIECES, KEY = 4, 8                     # a frame's drums: pieces at most (~100 NOPs each), the shortest repeat looked for
# free places in other parts' pages: (cart page, from, to), checked by tools/mkxpr.py
# cart times with no time to spare (the zooming logos .. the glass cubes, all live drawing): a drum frame heard then has at most so many pieces
TIGHT = (1000, 18760, 1),
LISTS = (0, 0x2500, 0x3D00), (32, 0x2500, 0x3D00)
HOLES = (64, 0x2500, 0x3D00), (84, 0x1000, 0x4000), (95, 0x2500, 0x4000)


def rows(f):
    return list(csv.DictReader(open(D / f)))


def next_page(p):                      # 32 and 64 are kernel copies
    p += 1
    return p + 1 if p % 32 == 0 else p


def load():
    b = (D / "hardwired_dma_psg.ym").read_bytes()
    n = int.from_bytes(b[12:16], "big")
    p = 34
    for _ in range(3):
        p = b.index(0, p) + 1
    regs = [b[p + i * n:p + (i + 1) * n] for i in range(14)]
    sid = {}
    for r in rows("sid_table.csv"):
        sid[int(r["frame"]), r["channel"]] = (float(r["lines_per_cycle"]), int(r["level"]),
                                             int(r["duty_pct"]) / 100)
    return n, regs, sid


def sid_events(k0, k1, sid, ch):
    """[(line from tick k0, level)] of a voice over ticks k0..k1-1: the
    README's error diffusion, the phase starting afresh at k0."""
    ev, acc, line = [], 0.0, 0
    total = (k1 - k0) * TICK
    while line < total:
        k = k0 + line // TICK
        s = sid.get((k, ch))
        if s is None:                  # off: the PSG layer restates R8 / R10
            line = (k - k0 + 1) * TICK; acc = 0.0
            continue
        per, lvl, duty = s
        acc += per
        c = int(acc); acc -= c
        h = min(max(1, round(c * duty)), c - 1)
        ev.append((line, lvl))
        if line + h < total and (k0 + (line + h) // TICK, ch) in sid:
            ev.append((line + h, 0))
        line += c
    return ev


def digi():
    """[(line, clip byte offset, bytes)]: starts rounded to even lines."""
    ix = {int(r["clip_id"]): int(r["byte_offset"]) for r in rows("digi_clips_index.csv")}
    out = [[int(r["frame"]) * TICK + int(r["line_in_frame"]) // 2 * 2, ix[int(r["clip_id"])],
            int(r["samples"]) // 2] for r in rows("digi_triggers.csv")]
    for a, b in zip(out, out[1:]):
        a[2] = min(a[2], (b[0] - a[0]) // 2)
    return out


def encode(ev, reg):
    """One channel's frame: ev = [(line, register, value)] in order.  Returns
    (record bytes, DMA words).  Events that collide slip to the next line."""
    words, now, cyc = [], 0, []
    i = 0
    while i < len(ev):
        l, r, v = ev[i]
        if l > now:
            words.append(0x1000 | (l - now)); now = l
        words.append(r << 8 | v); now += 1
        i += 1
    # groups: runs of [LOAD reg,lvl][PAUSE][LOAD reg,0][PAUSE] with one level
    groups, raw, i = [], [], 0
    hi = reg << 8

    def cycle(j):
        w = words[j:j + 4]
        return (len(w) == 4 and w[0] >> 8 == reg and w[0] & 255 and w[1] >> 8 == 0x10
                and w[2] == hi and w[3] >> 8 == 0x10)
    while i < len(words):
        if cycle(i):
            lvl, c = words[i] & 255, []
            while i < len(words) and cycle(i) and words[i] & 255 == lvl:
                c.append((words[i + 1] & 255, words[i + 3] & 255)); i += 4
            groups.append((raw, lvl, c)); raw = []
        else:
            raw.append(words[i]); i += 1
    if raw:
        groups.append((raw, 0, []))
    rec = bytearray([len(groups)])
    for raw, lvl, c in groups:
        rec.append(len(raw))
        for w in raw:
            rec += bytes((w & 255, w >> 8))
        rec.append(len(c))
        if c:
            rec.append(lvl)
            for a, b in c:
                rec += bytes((a, b))
    return bytes(rec), words


def units():
    """{pattern: (first tick, frames)} - one place in the tune a pattern is
    taken from: where it follows itself if it does (its tails ring in)."""
    out, t = {}, 0
    for i, p in enumerate(MODULE):
        n = 64 if p == 39 else 128     # pattern 39 breaks after 32 rows
        if p not in out or (i > 1 and MODULE[i - 1] == p and MODULE[i - 2] != p):
            out.setdefault(p, None); out[p] = (t, n)
        t += 2 * n
    assert t == 32256, t
    return out


def compile_unit(k0, frames, regs, sid):
    """One pattern's frames: channel 0 and 2 events, self-contained."""
    k1 = k0 + 2 * frames
    ch0, ch2 = [[] for _ in range(frames)], [[] for _ in range(frames)]
    last = {}
    for k in range(k0, k1):            # the PSG layer: changed registers only
        f, l = divmod((k - k0) * TICK, LINES)
        for r in (7, 0, 1, 2, 3, 4, 5, 6, 8, 10):     # R9 is the digidrums'
            if (k, OWN.get(r)) in sid:
                last[r] = None
            elif last.get(r, -1) != regs[r][k]:
                (ch2 if r == 10 else ch0)[f].append((l, r, regs[r][k])); last[r] = regs[r][k]
    for ch, r, dst in (("A", 8, ch0), ("C", 10, ch2)):
        for line, v in sid_events(k0, k1, sid, ch):
            f, l = divmod(line, LINES)
            dst[f].append((l, r, v))
    for f in range(frames):
        ch0[f].sort(key=lambda e: e[0]); ch2[f].sort(key=lambda e: e[0])
    return ch0, ch2


_ext = None


def ext():
    """The conversion + the patterns rebuilt from it (hwmod.py)."""
    global _ext
    if _ext is None:
        _ext = hwmod.Extended(*load(), (D / "digi_clips.bin").read_bytes(), digi(), units(), MODULE, TICK)
    return _ext


def resolve(it):
    """A remix item ((tune, from frame), (drums, from frame)) -> (tick of its
    tune, tick of its drums or None, frames)."""
    U = ext().units

    def part(p, at):
        k, n = U[p]
        if n > 255:                    # the player counts frames in a byte: two halves
            return k + 2 * at, n - n // 2 if at else n // 2
        return k + 2 * at, n - at
    (t, th), (d, dh) = it
    k, n = part(t, th)
    if d is None:
        return k, None, n
    kd, nd = part(d, dh)
    return k, kd, min(n, nd)


class Store:
    """Bytes in the holes, then in whole pages: a linear offset <-> (page, address)."""

    def __init__(self, holes, page=None):
        self.data = bytearray(); self.reg = []; self.ends = []; self.page = page
        for h in holes:
            self.reg.append(h); self.ends.append((self.ends or [0])[-1] + h[2] - h[1])

    def region(self, off):
        while off >= self.ends[-1]:
            assert self.page, "the drums' lists: no room"
            self.reg.append((self.page, 0, PAGE)); self.ends.append(self.ends[-1] + PAGE); self.page = next_page(self.page)
        return bisect.bisect_right(self.ends, off)

    def left(self, off):               # bytes from here to the region's end
        return self.ends[self.region(off)] - off

    def at(self, off):
        n = self.region(off); p, a, b = self.reg[n]
        return p, 0xC000 + b - (self.ends[n] - off)

    def parts(self):                   # -> [(page, from, bytes)]
        out, o = [], 0
        for (p, a, b), e in zip(self.reg, self.ends):
            out.append((p, a, bytes(self.data[o:e]))); o = e
        return out


def assemble(frames, most_=()):
    """Distinct frames of 156 drum bytes -> (Store, their pieces [(offset or None = silence, bytes, new?)]):
    the fewest bytes with at most so many pieces as most_ says."""
    st = Store(HOLES, DIGI_PAGE); out, idx, res = st.data, {}, []; INF = 1 << 30
    for no, t in enumerate(frames):
        most = most_[no]; n = len(t); best = [(0, 0)] * n
        for i in range(n - KEY + 1):   # the longest repeat from each byte on
            c = idx.get(t[i:i + KEY], ()); top = (0, 0)
            for p in (*c[-60:], *c[:20]):
                l, m = KEY, min(n - i, len(out) - p, st.left(p))
                while l < m and out[p + l:p + l + 16] == t[i + l:i + l + 16] and l + 16 <= m:
                    l += 16
                while l < m and out[p + l] == t[i + l]:
                    l += 1
                if l > top[0]:
                    top = l, p
                    if l == n - i:
                        break
            best[i] = top
        zero = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            zero[i] = zero[i + 1] + 1 if t[i] == 0 else 0
        cost, how = [[INF] * n + [0]], [[]]                    # [k][i]: t[i:] in k pieces or fewer
        for k in range(most):
            was, row, w = cost[-1], [INF] * n + [0], [None] * n; lit = INF, 0
            for i in range(n - 1, -1, -1):
                lit = min(lit, (was[i + 1] + i + 1, i + 1)); b = lit[0] - i + 1, -1, lit[1]
                if best[i][0]:
                    b = min(b, (was[i + best[i][0]] + 4, best[i][1], i + best[i][0]))
                if zero[i]:
                    b = min(b, (was[i + zero[i]] + 2, -2, i + zero[i]))
                row[i], w[i] = b[0], b
            cost.append(row); how.append(w)
        i, k, s, old = 0, most, [], len(out)
        while i < n:
            _, o, e = how[k][i]; k -= 1
            if o == -2:
                s.append((None, e - i, False))
            elif o >= 0:
                s.append((o, e - i, False))
            else:
                while i < e:           # new bytes: cut at a region's end
                    c = min(e - i, st.left(len(out))); s.append((len(out), c, True)); out += t[i:i + c]; i += c
            i = e
        for p in range(max(0, old - KEY + 1), len(out) - KEY + 1):
            if st.left(p) >= KEY:
                idx.setdefault(bytes(out[p:p + KEY]), []).append(p)
        res.append(s)
    return st, res


def kept_result(frames, most_):
    """assemble(), its result kept in build/ for the same frames and the same tool (three tests want it, too)."""
    key = hashlib.sha256(pathlib.Path(__file__).read_bytes() + b"".join(frames) + bytes(most_)).hexdigest(); f = OUT / "mus_cache.pkl"
    try:
        k, r = pickle.loads(f.read_bytes())
        if k == key:
            return r
    except (OSError, ValueError, EOFError, AttributeError, pickle.UnpicklingError):
        pass
    r = assemble(frames, most_); OUT.mkdir(exist_ok=True); t = f.with_suffix(f".{os.getpid()}"); t.write_bytes(pickle.dumps((key, r))); t.replace(f)
    return r


def lists_of(st, pieces):
    """The frames' lists, one behind the other -> (Store, [(list's offset, new bytes' offset)])."""
    ls, at, new = Store(LISTS), [], 0
    for s in pieces:
        x, first = bytearray(), new
        for o, n, fresh in s:
            if o is None:
                x += bytes((157, n)); continue
            p, a = st.at(o)
            if not fresh:
                x += bytes((160 + p, a & 255, a >> 8, n)); continue
            assert o == new
            if o and st.at(o - 1) != (p, a - 1):
                x += bytes((158, a & 255, a >> 8, p, n))
            else:
                x.append(n)
            new += n
        assert len(x) < 34
        if ls.left(len(ls.data)) < len(x) + 5:                 # (the 0 and its place must fit behind)
            r = ls.left(len(ls.data)); p, a = ls.at(len(ls.data) + r)
            ls.data += bytes((0, p, a & 255, a >> 8)).ljust(r, b"\0")
        at.append((len(ls.data), first)); ls.data += bytes((len(x),)) + x
    return ls, at


def played(rec, cart):
    """As music.inc: the drum fields of a pattern's records [(flag, field)], the
    cart's drum bytes {page: bytes} -> each frame's 156 bytes."""
    on = False
    for flag, f in rec:
        if flag:
            cp, ca, lp, la = f[0], f[1] | f[2] << 8, f[3], f[4] | f[5] << 8; on = cp != 0xFF
        if not on:
            yield bytes(LINES // 2); continue
        if cart[cp][ca - 0xC000] == 0:
            q = cart[cp][ca - 0xC000 + 1:][:3]; cp, ca = q[0], q[1] | q[2] << 8
        n = cart[cp][ca - 0xC000]; x = cart[cp][ca - 0xC000 + 1:][:n]; ca += 1 + n; out, i = b"", 0
        while i < n:
            v = x[i]; i += 1
            if v == 157:
                out += bytes(x[i]); i += 1; continue
            if v >= 160:
                a = x[i] | x[i + 1] << 8; out += cart[v - 160][a - 0xC000:][:x[i + 2]]; i += 3; continue
            if v == 158:
                v, lp, la = x[i + 3], x[i + 2], x[i] | x[i + 1] << 8; i += 4
            out += cart[lp][la - 0xC000:][:v]; la += v
        yield out


_drums, _pieces = {}, None             # the patterns' drum fields, for played(); statistics


def compile_all(play):
    """Units get their own time line: unit u's frame f is tick base[u] + 2f."""
    regs, sid, clips = ext().regs, ext().sid, bytes(ext().clips)
    want, t = {}, 0
    for it in dict.fromkeys(play):
        want[it] = (t, *resolve(it)); t += 2 * want[it][3]
    # the drum bytes each frame of the wanted patterns plays
    frame = {}
    trig = ext().trig
    for kb, k0, kd, frames in want.values():
        if kd is not None:
            for f in range(kd // 2, kd // 2 + frames):
                frame[f] = []
    segs = {f: [[None, LINES // 2]] for f in frame}
    for f in frame:
        out, pos = [], 0
        for a, off, cnt in trig[bisect.bisect_right(trig, [f * LINES, 1 << 30, 0]) - 1:]:
            a = a // 2 - f * LINES // 2          # in bytes from the frame's start
            if a >= LINES // 2:
                break
            if a < 0:
                off -= a; cnt += a; a = 0
            if cnt <= 0:
                continue
            if a > pos:
                out.append([None, a - pos])
            c = min(cnt, LINES // 2 - a)
            out.append([off, c]); pos = a + c
        if pos < LINES // 2:
            out.append([None, LINES // 2 - pos])
        segs[f] = out
    cut = lambda s: b"".join(bytes(c) if off is None else clips[off:off + c] for off, c in s)
    want_t = {f: cut(s) for f, s in segs.items()}
    order_, silent = {}, bytes(LINES // 2)                     # the distinct frames, as they come; those with the fewest pieces first
    t, may = 0, {}
    for it in play:                    # what the times they are heard at allow
        kb, k0, kd, n = want[it]; m = min((m for a, b, m in TIGHT if t < b and t + n > a), default=PIECES); t += n
        if kd is not None:
            for f in range(kd // 2, kd // 2 + n):
                may[want_t[f]] = min(may.get(want_t[f], PIECES), m)
    for most in sorted(set(may.values())):
        for kb, k0, kd, frames in want.values():
            for f in range(kd // 2, kd // 2 + frames) if kd is not None else ():
                if want_t[f] != silent and may[want_t[f]] == most:
                    order_.setdefault(want_t[f], len(order_))
    whole = [may[x] for x in order_]
    st, pieces = kept_result(tuple(order_), whole); ls, place = lists_of(st, pieces); kept = bytes(st.data)
    where = [st, ls]; global _pieces
    _pieces = [sum(len(pieces[order_[want_t[f]]]) for f in segs if want_t[f] in order_), len(segs), len(order_), whole]
    data, lists, stats, start = {}, [], [0, 0], {}
    _drums.clear()
    for p_, (kb, k0, kd, frames) in want.items():
        ch0, ch2 = compile_unit(k0, frames, regs, sid)
        cur = data[p_] = bytearray()    # its records, for one RAM bank
        cont = None                    # a pattern's first frame names its list
        for i in range(frames):
            r0, w0 = encode(ch0[i], 8)
            r2, w2 = encode(ch2[i], 10)
            no = None if kd is None else order_.get(want_t[kd // 2 + i])
            lists.append((kb + 2 * i, w0, [(None, LINES // 2)] if no is None else [(o, c) for o, c, _ in pieces[no]], w2))
            stats = [max(stats[0], len(w0)), max(stats[1], len(w2))]
            if no is None:
                rec = bytearray(1) if cont == -1 else bytearray((1, 0xFF, 0, 0, 0, 0, 0)); cont = -1
            else:
                rec = bytearray(1); a, b = place[no]
                if no != cont:
                    (p, a), (q, b) = ls.at(a), st.at(b); rec = bytearray((1, p, a & 255, a >> 8, q, b & 255, b >> 8))
                cont = no + 1
            _drums.setdefault(p_, []).append((rec[0], bytes(rec[1:])))
            rec += r0 + r2
            cur += rec
        assert len(cur) <= PAGE, (p_, len(cur))
        start[p_] = (0, 0, frames)
    return regs, sid, lists, data, kept, clips, where, stats, start, want


def levels(segs, kept):
    """A frame's drum segments -> its volumes, one a line."""
    dg = []
    for off, c in segs:
        if off is None:
            dg += [0] * (2 * c)
        else:
            dg += [n for b in kept[off:off + c] for n in (b >> 4, b & 15)]
    return dg


def model(lists, kept):
    """Run the lists as the ASIC does: per line, the PSG registers."""
    psg = [0] * 16
    for k, w0, segs, w2 in lists:
        dg = levels(segs, kept)
        assert len(dg) == LINES, (k, len(dg))
        st = [[w0, 0, 0], [w2, 0, 0]]
        for l in range(LINES):
            for s in st:
                if s[2]:
                    s[2] -= 1
                    if s[2]:
                        continue
                if s[1] < len(s[0]):
                    w = s[0][s[1]]; s[1] += 1
                    if w >> 12 == 0:
                        psg[w >> 8] = w & 255
                    else:
                        s[2] = w & 0xFFF
            psg[9] = dg[l]
            yield k * TICK + l, psg


def order():
    """src/hw/remix.txt -> [((tune, from), (drums, from))]: [scene:] items, # a
    comment; an item is a pattern 13, a run 6-7, or 13/20 = pattern 13's tune
    with 20's drums (- = none); 20+ = from its second half on; xN = N times."""
    out = []
    for ln in (ROOT / "src/hw/remix.txt").read_text().splitlines():
        for it in ln.split("#")[0].split(":")[-1].split():
            m = re.fullmatch(r"(\d+)(?:-(\d+))?(?:x(\d+))?", it)
            q = re.fullmatch(r"(\d+)(\+?)/(?:(\d+)(\+?)|-)(?:x(\d+))?", it)
            if m:
                for _ in range(int(m[3] or 1)):
                    for p in range(int(m[1]), int(m[2] or m[1]) + 1):
                        out += [((p, a), (p, a)) for a in ((0, ext().units[p][1] // 2)
                                                           if p in ext().units and ext().units[p][1] > 255 else (0,))]
            elif q:
                out += [((int(q[1]), 64 * bool(q[2])), (int(q[3]) if q[3] else None, 64 * bool(q[4])))] * int(q[5] or 1)
            else:
                raise SystemExit(f"remix.txt: {it!r}")
    return out


TESTS = (7, 20, 85)
CAP = 64                               # bytes a match at most: see unpack.inc
BANKS = (0xC4, 0xC5)                   # RAM banks the patterns unpack to, in turns


def packed(data, first, begun=b""):
    """Every unit packed, none across a page, behind what the first page has: ({unit: (page, address)}, pages)."""
    pages, where = [bytearray(begun)], {}
    for u, d in sorted(((u, zxpack.encode(bytes(d), CAP)) for u, d in data.items()), key=lambda t: -len(t[1])):
        n = next((n for n, x in enumerate(pages) if len(x) + len(d) <= PAGE), None)
        if n is None:
            n = len(pages); pages.append(bytearray())
        where[u] = (n, 0xC000 + len(pages[n])); pages[n] += d
    nums = [first]
    while len(nums) < len(pages):
        nums.append(next_page(nums[-1]))
    return {u: (nums[n], a) for u, (n, a) in where.items()}, [bytes(x).ljust(PAGE, b"\0") for x in pages]


AHEAD = 6444, 8108                       # cart times between which patterns are unpacked ahead ..
EARLY = 9132, 10924                       # the cube: its two big patterns are unpacked long before it has the most holes
SLOW = 8300, 8620                         # the dot torus: no hurry, few bytes a frame
BUSY = 7468, 7480, 7750, 7785, 7940, 8065  # .. and nothing is, from .. to: src/hw/twist.asm changes its captions


def plan(od, data, at, start, ahead=False):
    """order.bin: the first unit's job, then per entry its frames, its bank and
    the job to run meanwhile (page 0 = none): the next unit, into the other bank.
    In AHEAD: two units a bank, and the jobs are where there is time."""
    job = lambda u, b, rate: bytes((at[u][0], at[u][1] & 255, at[u][1] >> 8, b, rate))
    over = {}                                                  # jobs that take more than their entry: how many
    rates = lambda u, n: max(8 if ahead and SLOW[0] <= t[n] < SLOW[1] else 24, -(-len(data[u]) // (sum(start[od[n + i]][2] for i in range(over.get(n, 1))) - 4)))
    t = [0]
    for u in od:
        t.append(t[-1] + start[u][2])
    slot, jobs = [], {}; held = [od[0], None]                  # each entry's unit is in this bank; entry: (unit, bank)
    def simple(n):                                             # as told above; the job in entry n
        nxt = od[(n + 1) % len(od)]; b = held.index(od[n])
        if nxt not in held:
            held[1 - b] = nxt; jobs[n] = nxt, BANKS[1 - b]
    n = 0
    while n < len(od):
        if ahead and t[n] == AHEAD[0]:
            z = t.index(AHEAD[1]); slot += tight(od, data, n, z, held, jobs, t); n = z
        if ahead and t[n] == EARLY[0]:
            z = t.index(EARLY[1]); slot += early(od, data, n, z, held, jobs, over); n = z
        slot.append(BANKS[held.index(od[n])]); simple(n); n += 1
    out, top = bytearray(job(od[0], BANKS[0], 255)), 0
    for n, u in enumerate(od):
        out += bytes((start[u][2], slot[n]))
        if n in jobs:
            r = rates(jobs[n][0], n); assert r < 256; top = max(top, r); out += job(*jobs[n], r)
        else:
            out += bytes(5)
    # back to the top: the first unit is in the bank the plan's start says, or the order cannot loop
    out += b"\xff\0" if held.index(od[0]) == 0 else b"\xff\1"     # 1: the banks have changed places: start afresh
    return bytes(out), top


def early(od, data, a, z, held, jobs, over):
    """Entries a .. z - 1: three small units, a middle one, two big ones: all are unpacked, behind each other, long before they
    play.  Each: its bank (0: that of the first one), where in it in 2K, the entry of its job, how many entries that has"""
    u = list(dict.fromkeys(od[a:z + 1])); x = held.index(u[0]); room = {}; out = []
    how = (0, 0, None, 0), (1, 0, 0, 1), (0, 1, 1, 1), (1, 5, 2, 1), (0, 2, 3, 2), (1, 0, 5, 2), (0, 0, z - 1 - a, 1); assert len(u) == len(how), u
    for v, (b, k, n, m) in zip(u, how):
        first = od.index(v, a) - a; last = max(i for i in range(a, z + 1) if od[i] == v) - a
        if n is not None:
            jobs[a + n] = v, BANKS[x ^ b] | k << 3; over[a + n] = m; assert n + m <= first
        me = b, 2048 * k, 2048 * k + len(data[v]), n or 0, last; assert me[2] <= 0x4000
        assert all(me[0] != o[0] or me[1] >= o[2] or me[2] <= o[1] or me[3] > o[4] for o in out), (v, out); out.append(me); room[v] = BANKS[x ^ b] | k << 3
    held[x] = u[-1]; held[1 - x] = None; return [room[od[n]] for n in range(a, z)]


def tight(od, data, a, z, held, jobs, t):
    """Entries a .. z - 1: every unit into a half of a bank, before its time, in as few entries that BUSY touches as
    can be (0xC6 is free from the second one on); at z the units are where plan()'s own way has them.  -> the entries' halves"""
    half = [b | h for h in (0, 0x20) for b in (*BANKS, 0xC6)]; assert all(len(data[u]) <= 0x2000 for u in od[a:z + 1])
    old = list(held)                                           # plan()'s own way
    for n in range(a, z):
        b = old.index(od[n]); nxt = od[n + 1]
        if nxt not in old:
            old[1 - b] = nxt
    busy = lambda n: any(t[n] < y and t[n + 1] > x for x, y in zip(BUSY[::2], BUSY[1::2]))
    now = {(held[0], held[1]) + (None,) * 4: (0, {}, [])}      # the units in the halves -> the best way there
    for n in range(a, z + 1):
        then = {}
        def put(h, v):
            if h not in then or v[0] < then[h][0]:
                then[h] = v
        for has, (cost, todo, where) in now.items():
            if od[n] not in has:
                continue
            w = where + [half[has.index(od[n])]]; put(has, (cost, todo, w))
            nxt = next((m for m in range(n + 1, z + 1) if od[m] not in has), None)
            if nxt is not None and n < z:
                keep = set(od[n:nxt])
                for i in range(6):
                    if has[i] not in keep and (n > a or i % 3 < 2):
                        put(has[:i] + (od[nxt],) + has[i + 1:], (cost + (100 if busy(n) else 1), {**todo, n: (od[nxt], half[i])}, w))
        now = then
    cost, todo, where = min((v for h, v in now.items() if h[old.index(od[z])] == od[z]), key=lambda v: v[0]); jobs.update(todo)
    held[:] = [od[z] if u == od[z] else None for u in old]; print(f"  unpacked ahead: {len(todo)} jobs in entries {sorted(todo)}, {cost // 100} of them where the captions change"); return where[:-1]


def main():
    od = order()
    bad = sorted({x for a, b in od for x in (a[0], b[0]) if x is not None} - set(ext().units))
    if bad:
        raise SystemExit(f"remix.txt: patterns not in the conversion: {bad}")
    regs, sid, lists, data, kept, clips, where, stats, start, want = compile_all(od)
    OUT.mkdir(exist_ok=True)
    st, ls = where; full = [x for x in st.parts() if x[2]]; tail = full.pop() if full[-1][0] >= DIGI_PAGE and full[-1][0] not in {h[0] for h in HOLES} else (DIGI_PAGE, 0, b"")
    at, pages = packed(data, tail[0], tail[2]); cart = {}
    holes = [x for x in full if x[0] in {h[0] for h in HOLES}] + [x for x in ls.parts() if x[2]]
    whole = [x[2] for x in full if x not in holes]
    (OUT / "music.bin").write_bytes(b"".join(whole) + b"".join(pages))
    names = []
    for p, a, d in holes:
        (OUT / f"mus_{p}.bin").write_bytes(d); names.append(f"{p}+{a:#x}:build/mus_{p}.bin"); cart[p] = bytes(a) + d
    (OUT / "mus_args.txt").write_text(" ".join(names) + "\n")   # for tools/mkxpr.py
    for p, a, d in [x for x in full if x not in holes] + [tail]:
        cart[p] = d
    got = b"".join(b"".join(played(r, cart)) for r in _drums.values())
    exact = got == b"".join(b"".join(bytes(c) if o is None else kept[o:o + c] for o, c in s) for _, _, s, _ in lists)
    for n in (0, *TESTS):              # the order; and from other entries on, for tools/test_hw.sh
        o, top = plan(od[n:] + od[:n], data, at, start, n == 0)
        (OUT / (f"order_{n}.bin" if n else "order.bin")).write_bytes(o)
    fr = sum(start[p][2] for p in od)
    print(f"  {len(start)} units; drums {len(kept)} + lists {len(ls.data)} bytes, {_pieces[2]} different frames (at most 1, 2 .. pieces: {[_pieces[3].count(i + 1) for i in range(PIECES)]}), {_pieces[0] / _pieces[1]:.2f} pieces a frame, "
          f"{sum(len(x[2]) for x in holes)} of it in holes; from page {DIGI_PAGE} on {len(whole)} + {len(pages)} pages (patterns packed from {sum(map(len, data.values())) // 1024} KB, "
          f"unpacking at most {top} bytes a frame); as the player reads them: {exact}; longest lists {stats[0]} / {stats[1]} words")
    print(f"  the remix: {len(od)} patterns = {fr} frames = {fr * LINES / 15625:.1f} s; its last 127 are the "
          f"tune as delivered: {[a[0] for a, b in od[-127:]] == MODULE and all(a == b for a, b in od[-127:])}")
    wrong = dbad = 0
    slip = {8: 0, 10: 0}; tot = {8: 0, 10: 0}; lvl = {8: 0, 10: 0}; ptr = {}; evs = {}; base = 0
    trig = ext().trig
    first = {kb: (k0, kd, 2 * f) for kb, k0, kd, f in want.values()}
    for at, psg in model(lists, kept):
        k, q = divmod(at, TICK)
        if q == 0 and k in first:      # the source's own time from here on
            ub, (k0, kd, un) = k, first[k]
            for r, ch in ((8, "A"), (10, "C")):
                evs[r] = sid_events(k0, k0 + un, sid, ch); ptr[r] = 0
            base = k0 * TICK
        line = at + (k0 - ub) * TICK; k += k0 - ub
        if kd is not None:
            dl = at + (kd - ub) * TICK
            a, off, c = trig[bisect.bisect_right(trig, [dl, 1 << 30, 0]) - 1]
            i = (dl - a) // 2
        w = 0 if kd is None or i >= c else (clips[off + i] >> 4 if (dl - a) % 2 == 0 else clips[off + i] & 15)
        dbad += psg[9] != w
        for r, ch in ((8, "A"), (10, "C")):
            e = evs[r]
            while ptr[r] < len(e) and base + e[ptr[r]][0] <= line:
                lvl[r] = e[ptr[r]][1]; ptr[r] += 1
            if (k, ch) in sid:
                tot[r] += 1; slip[r] += psg[r] != lvl[r]
        if q == 100:
            for r in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10):
                if (k, OWN.get(r)) not in sid:
                    wrong += psg[r] != regs[r][k]
    print(f"  {len(lists) * LINES} lines checked: PSG registers wrong {wrong}; drum lines wrong {dbad}; "
          f"SID lines off by a slip A {slip[8]}/{tot[8]}, C {slip[10]}/{tot[10]}")
    ok = exact and wrong == 0 and dbad == 0 and all(slip[r] <= tot[r] * 0.02 for r in slip) and max(stats) <= 120
    print("[hwmusic] VERIFIED" if ok else "[hwmusic] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
