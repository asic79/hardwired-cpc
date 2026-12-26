#!/usr/bin/env python3
"""The big logo and the ship that flies over it (Amiga 28600-30930) -> build/logo_*.bin, .inc for src/hw/logo.asm.
A window of 256 x 256 in the middle, white all round.  The logo rises: off(t) = how many lines it still has to go.  The screen is a ring of 256 lines of 64 bytes:
the ring's line r is seen at line r + off (of the window), the logo's line L is always at r = L + 5; while it rises the last 8 lines are not shown: there the
new ones come.  The logo is stored once, mode 1, 3 greys, in columns.  Mode 1 stays on for the flight, and its four inks are the same
all the time: black, the ship's blue, its light grey, which is the logo's too, white; the ship's other colours are two inks in a pattern (PENS).
The ship: its shapes as in tools/hwship.py, but in the ring: a polygon that goes over the ring's end is cut in two."""
import functools
import lzma
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"; sys.path.insert(0, str(ROOT / "tools"))
import hwship as D  # noqa: E402

L = D.L
LAG, START = 9, 24932                                    # as hwship.LAG; from here on the ship can be seen
T0, END = 24300, 26627                                   # the first step up; all black
WHITE = 24298                                            # the doors are open: ship.asm ends
STILL = 2                                                # frames from the empty shape on until the logo has its greys back
PENS = (0, 0), (2, 3), (2, 3), (2, 2), (1, 2), (1, 1), (1, 2), (1, 1)     # the ship's colours: the inks of a pixel's two points; in the pair's second line the other way round
DITHER = 20                                              # NOPs more a run than hwship.COST: logofill.inc
GONE = 30030 - 4303                                      # nothing of the ship any more
FREE, LINE = 10800, 2500                                 # NOPs a frame for the drawing; a new line of the logo costs so many
POINTS = 64                                              # points a shape at most (C_PTS: 0xBF00-0xBF7F)
TALL = 104                                               # pairs an edge at most (cubedraw.inc)
PAGE, ORG, CODE = 62, 0xD000, 0x980                      # logo.asm: its page, where it begins, room for the program; the picture is behind it
ROOM = {62: (ORG + CODE - 0xC000, 0x4000), 81: (0x2700, 0x4000), 78: (0x2B00, 0x4000)}      # unused ends of pages


def off(t):
    f = t + 4303
    if f < 28603: return 250
    if f < 29471: return 249 - (f - 28603) // 4
    if f < 29522: return max(0, 32 - (f - 29472) // 5)
    return max(0, 21 - (f - 29522) // 5)


def split(p):
    """no edge taller than TALL pairs"""
    o = []
    for a, b in zip(p, p[1:] + p[:1]):
        o.append(a)
        if abs(a[1] - b[1]) > TALL: a, b = sorted((a, b)); o.append((round((a[0] + b[0]) / 2), (a[1] + b[1]) // 2))
    return tuple(o)


class Shape(D.Shape):
    wide = 128

    def __init__(self, points, o, slack):
        g = []; self.corner = {}; vis = 248 if o else 256
        for k, (x, y) in enumerate(points):
            if 0 <= y <= vis: self.corner.setdefault((round(x) - 32 >> 1, (round(y) - o) % 256 >> 1), k)
        for c, p in D.polygons(D.data(), points):
            for a, b, sh in ((max(0, o), vis, -o), (0, min(vis, o), 256 - o)):
                if b <= a: continue
                r = [(min(128, max(0, round(x) - 32 >> 1)), min(128, max(0, round(y + sh) >> 1))) for x, y in D.clip(p, (32, a, 288, b))]; r = tuple(u for u, w in zip(r, r[1:] + r[:1]) if u != w)
                if len(r) > 2: g.append((PENS.index(PENS[D.PEN[c]]), split(r), None))     # (equal colours: one pen, logo.asm compares the bytes)
        if any(max(y for _, y in q) > min(y for _, y in q) for _, q, _ in g): self.bands(g, slack)
        else: self.use, self.name, self.keys, self.xs, self.pairs, self.pts, self.lines, self.span, self.tabs = [], {}, [], [], 0, {}, [], {}, {}

    def naming(self, old, keep=True): return super().naming(old, keep, POINTS)


@functools.lru_cache(None)
def places(): return [(f + LAG - 4303, p) for f, p in D.data()["scenes"]["logo"]["points"]]


@functools.lru_cache(None)
def timeline():
    """-> [(t it comes, off then, its Shape)]"""
    P = places(); T = [t for t, _ in P]; at = lambda t: max((k for k, u in enumerate(T) if u <= t), default=0); t = START; o = []; old = [L.Empty, L.Empty]; was = off(START); up = 0      # (up: lines that come behind the shape before)
    while True:
        g = 2
        while True:
            h = off(t + g); k = at(t + g + (1 if g < 4 else g // 2)); s = Shape(P[k][1], h, 0)
            if cost(s, old[0]) + D.BUILD + up * LINE <= g * FREE: break
            g += 1
        if t + g >= GONE: break
        t += g
        for j in range(2 * len(D.SLACK)):
            s = Shape(P[k][1], h, D.SLACK[j >> 1])
            try: s.naming(old[1] if o else None, not j & 1)
            except (StopIteration, IndexError): continue     # (more tables or points than there are)
            if max(map(len, D.pages(s))) < 256: break
        else: raise ValueError(t)
        o.append((t, h, s)); old = [old[1], s]; up = was - h; was = h
    t = max(GONE, t + 2); o.append((t, off(t), Shape([(-9, -9)] * D.CORNERS, off(t), 0))); return o


@functools.lru_cache(None)
def picture(): d = lzma.decompress((ROOT / "data/logo/logo.xz").read_bytes()); return [d[256 * y:256 * y + 256] for y in range(250)]


def sharp(l): return bytes(sum((l[x + i] & 1) << 7 - i | (l[x + i] >> 1) << 3 - i for i in range(4)) for x in range(0, 256, 4))


def pen(p, second=0): a, b = PENS[p][::-1] if second else PENS[p]; return sum((q & 1) << 7 - i | (q >> 1) << 3 - i for i, q in enumerate((a, b, a, b)))


def inks():
    """-> the palettes: the logo's, with the ship"""
    return [[0, 0x368, 0x99A, 0xFFF] + [0xFFF] * 12] * 2


def cost(a, b): return D.cost(a, b) + DITHER * D.work(a, b)[6]


def records():
    """-> [(coordinates, the rest)] of every shape; the first byte of the rest: frames until the next | steps up with this one << 6"""
    tl = timeline(); o = []; was = {}; h = off(START)
    for (t, k, s), u in zip(tl, [t for t, _, _ in tl[1:]] + [tl[-1][0] + 2]):
        assert u - t < 64 and 0 <= h - k < 4, (t, u, h, k); o.append(D.record(s, u - t | h - k << 6, was)); h = k
    return o


def main():
    import zxpack
    pack = lambda b: zxpack.encode(b, 64); db = lambda v: "".join(f"        defb  {','.join(str(x) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16)); word = lambda c: bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15))
    rows = [sharp(l) for l in picture()]; pic = pack(bytes(rows[y][x] for x in range(64) for y in range(250))); room = {p: [a, b] for p, (a, b) in ROOM.items()}; out = {p: b"" for p in ROOM}; blobs = []; rec = records()

    def chunks(k):
        o = []; cur = b""; c = 0
        for r in [r[k] for r in rec] + [None]:
            if r is None or len(cur) + len(r) > D.HIST or c == 255: blobs.append((k, len(o), pack(cur))); o.append(c); cur = b""; c = 0
            if r is not None: cur += r; c += 1
        return o
    count = chunks(0), chunks(1); at = {}; assert max(len(D.bands(s)[0]) for _, _, s in timeline()) < 48

    def put(name, z):
        p = next(p for p in room if room[p][1] - room[p][0] >= len(z)); at[name] = p, 0xC000 + room[p][0]; room[p][0] += len(z); out[p] += z
    put("pic", pic); assert at["pic"] == (PAGE, ORG + CODE)
    for k, i, z in sorted(blobs, key=lambda b: -len(b[2])): put((k, i), z)
    (B / "logo_d.bin").write_bytes(out[PAGE]); args = [f"{PAGE}+{ORG - 0xC000:#x}:build/logo_o.bin"]
    for p in out:
        if p != PAGE and out[p]: (B / f"logo_{p}.bin").write_bytes(out[p]); args.append(f"{p}+{ROOM[p][0]:#x}:build/logo_{p}.bin")
    (B / "logo_args.txt").write_text(" ".join(args) + "\n")
    t = "".join(f"o_ch{'ab'[k]}:\n" + "".join(f"        defb  {at[k, i][0]}\n        defw  {at[k, i][1]}\n        defb  {c}\n" for i, c in enumerate(count[k])) for k in (0, 1)) + "o_pal:\n" + "".join(db(b"".join(word(c) for c in p)) for p in inks())
    (B / "logo_t.inc").write_text(t + "o_pen:\n" + db(bytes(map(pen, range(8)))))
    tl = timeline(); eq = dict(LOG_D=ORG + CODE, LOG_T0=T0, LOG_OFF=off(START), LOG_F0=tl[0][0], LOG_N=len(tl), LOG_NA=max(len(a) for a, _ in rec), LOG_NB=max(len(b) for _, b in rec), LOG_END=END, LOG_T1=tl[-1][0] + STILL)
    (B / "logo_n.inc").write_text("".join(f"{k:12} equ   {v}\n" for k, v in eq.items())); (B / "logo_j.inc").write_text(f"SHT_END equ {WHITE}\nLOG_PAGE equ {PAGE}\nLOG_ORG equ {ORG}\nsj_logo: defb  {PAGE}\n        defw  {ORG + CODE}\n        defb  0xC6,255\n")
    print(f"  the logo: {len(pic)} bytes, {len(tl)} shapes, {sum(len(z) for _, _, z in blobs)} bytes; the longest records {eq['LOG_NA']}, {eq['LOG_NB']}; left in the pages {[(p, b - a) for p, (a, b) in room.items()]}")


if __name__ == "__main__":
    main()
