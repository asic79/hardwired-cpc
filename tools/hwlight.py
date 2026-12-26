#!/usr/bin/env python3
"""The light cubes (Amiga 23055-25035): data and exact model for src/hw/light.asm.  A big cube, a small one that turns round it and throws shadows on
its sides, and the light: a ball.  data/light/light.xz (tools/amiga/light_data.py) has every frame's polygons, colours and the ball.
A shape every few frames in 2 x 2 pixels (mode 0, line pairs), drawn by cubedraw.inc: only what differs from the buffer's last shape.  A shape is cut into
bands of line pairs in which the same edges come in the same order; the edges are stepped live, the ball is a hardware sprite, 50 Hz.
The window is 256 Amiga pixels wide: where the small cube would leave it, or the ball beside it (LEFT), everything moves aside a little; a ball near the
window's sides moves less than the original's.  Where the ball is partly behind a cube (BEHIND) its picture is cut, row by row: clip()."""
import collections
import functools
import json
import lzma
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
T_0, X0, Y0, PAIRS = 23106 - 4303, 32, 1, 128            # the first frame with a picture; the window's corner in the Amiga's picture
FREE = 12000                                             # NOPs a frame for the drawing, a little to spare
COST = 0, 175, 113, 16, 58, 7.8, 260                    # a shape, a run, an edge in it, an edge's pair, a fill, its bytes; an edge (+ 10.6 a pair): fitted to test_hwlight_z80.py
HIST, LONG = 0x2C00, 255                                 # the unpacked history; the longest record
BUILD = 5000                                             # NOPs to unpack a shape and put it together
BALLS = 7, 9, 11, 13
LEFT = 20400 - T_0, 20480 - T_0                          # the ball comes from behind the small cube, at the window's left end
BEHIND = (18800 - T_0, 18884 - T_0), (20317 - T_0, 20419 - T_0)   # the ball is behind the cubes
SLACK = 2, 4, 6                                          # so many pixels of a pair may be another side's: less bands; more where a record gets too long


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/light/light.xz").read_bytes()))["frames"]


@functools.lru_cache(None)
def aside():
    """-> for every frame how far everything moves to the left"""
    need = [max(0, max(x for _, p, _ in f[0] for x, _ in p) - 286) for f in data()]; n = len(need); W = 40
    top = [max(need[max(0, i - 2 * W):i + 2 * W + 1]) for i in range(n)]
    far = [max(0, X0 + 7 - f[2][0]) if LEFT[0] <= i < LEFT[1] else 0 for i, f in enumerate(data())]; left = [max(far[max(0, i - 2 * W):i + 2 * W + 1]) for i in range(n)]
    for _ in range(2): top, left = ([sum(v[min(n - 1, max(0, j))] for j in range(i - W, i + W + 1)) / (2 * W + 1) for i in range(n)] for v in (top, left))
    return [round(a - b) for a, b in zip(top, left)]


@functools.lru_cache(None)
def balls():
    """-> for every frame the ball's middle in the window, its size (-1: hidden, or behind a cube: see clip())"""
    o = []; near = lambda v: v if v >= 22 else round(22 - (22 - v) * .47)      # it goes out with the original's
    for i, ((_, _, (x, y, s)), d) in enumerate(zip(data(), aside())):
        v = x - d - X0; v = v if LEFT[0] <= i < LEFT[1] else near(v) if v < 128 else 255 - near(255 - v)
        o.append((v, y - Y0, -1 if any(a <= i < b for a, b in BEHIND) else s))
    return o


@functools.lru_cache(None)
def clip():
    """-> {frame: (size, 13 rows: first column, how many)} where the ball is partly behind the cubes, as they are drawn"""
    o = {}; tl = timeline(); D = data(); pic = sprites()
    for a, b in BEHIND:
        for i in range(max(0, a), b):
            x, y, _ = balls()[i]; xs = [s for t, _, s in tl if t - T_0 <= i][-1].xs
            k = next((D[j][2][2] for j in range(b if i > b - 25 or not a > 0 else a - 1, len(D)) if D[j][2][2] >= 0)); r = []
            for q in range(13):
                line = pic[112 * k + 16 * min(q, 12 - q):][:13]; Y = y - 6 + q; pens = paint(xs[Y >> 1]) if 0 <= Y >> 1 < len(xs) else [0] * 128
                see = [p and not (0 <= x - 6 + c < 256 and pens[x - 6 + c >> 1]) for c, p in enumerate(line)]; best = 0, 0
                for c in range(13):
                    n = next((n for n in range(13 - c) if not see[c + n]), 13 - c)
                    if n > best[1]: best = c, n
                r.append(best)
            if sum(n for _, n in r) > 2: o[i] = k, r
    return o


def edge(a, b):
    """-> its first pair, its x in every pair (as the Z80 steps it: 8.8, + a half)"""
    (x0, y0), (x1, y1) = a, b
    if y0 > y1: x0, y0, x1, y1 = x1, y1, x0, y0
    if y0 == y1: return y0, []
    d = abs(x1 - x0) * 256 // (y1 - y0); d = -d if x1 < x0 else d; return y0, [x0 * 256 + 128 + d * i >> 8 for i in range(y1 - y0)]


def rows(polys):
    """-> for every pair the edges from left to right with the pen behind each, and the edges"""
    E = {}; sp = []; n = max(y for _, p, _ in polys for _, y in p)

    def span(p):
        o = {}
        for a, b in zip(p, p[1:] + p[:1]):
            e = min(a, b), max(a, b); y0, xs = E.setdefault(e, edge(*e))
            for j, x in enumerate(xs):
                r = o.get(y0 + j); v = x, e; o[y0 + j] = (v, v) if r is None else (min(r[0], v), max(r[1], v))
        return o
    for c, p, f in polys:
        s = span(p)
        if f:                                            # a shadow ends where its side does
            g = span(f); t = {}
            for y, (a, b) in s.items():
                if y in g:
                    ga, gb = g[y]; a = ga if a[0] <= ga[0] + 1 else a; b = gb if b[0] >= gb[0] - 1 else b
                    if a[0] < b[0]: t[y] = a, b
            s = t
        sp.append((c, s))
    out = []
    for y in range(n):
        iv = [(s[y], c) for c, s in sp if y in s]; l = []; q = []; pc = 0
        for v in sorted({v for (a, b), _ in iv for v in (a, b)}):
            c = 0
            for (a, b), k in iv:
                if a[0] <= v[0] < b[0]: c = k
            if l and l[-1][0][0] == v[0]: l[-1] = l[-1][0], c
            else: l.append((v, c))
        for v, c in l:
            if c != pc: q.append((v[1], c)); pc = c
        out.append(tuple(q))
    return out, E


def paint(l, wide=128):
    """a pair's [(x, pen behind it)] -> its pens"""
    r = [0] * wide
    for (x, c), (z, _) in zip(l, l[1:]): r[x:z] = [c] * (z - x)
    return r[:wide]


class Shape:
    """use: its edges; name: edge -> table; keys: every pair's order ((table, pen) ..); xs: every pair's [(x, pen)]"""
    tables, wide = 12, 128

    def __init__(self, i, slack):
        grid = lambda p, d: tuple((min(128, max(0, x - X0 - d >> 1)), min(PAIRS - 1, y - Y0 >> 1)) for x, y in p); f, d = data()[i][0], aside()[i]; polys = []
        for c, p, k in f:
            g = grid(p, d); g = tuple(a for a, b in zip(g, g[1:] + g[:1]) if a != b)
            if len(g) > 2: polys.append((c, g, grid(f[k][1], d) if k >= 0 else None))
        self.bands(polys, slack)

    def bands(self, polys, slack):
        out, E = rows(polys); o = []; at = lambda l, y: [(E[e][1][y - E[e][0]], c) for e, c in l]
        for y, l in enumerate(out):                      # a pair keeps the order above if that draws (nearly) the same
            if o and o[-1] and all(0 <= y - E[e][0] < len(E[e][1]) for e, _ in o[-1]):
                q = at(o[-1], y)
                if q == sorted(q, key=lambda v: v[0]) and sum(a != b for a, b in zip(paint(q, self.wide), paint(at(l, y), self.wide))) <= slack: l = o[-1]
            o.append(l)
        self.use = list(dict.fromkeys(e for l in o for e, _ in l)); self.span = {e: (E[e][0], E[e][0] + len(E[e][1])) for e in self.use}; self.lines = o
        self.xs = [at(l, y) for y, l in enumerate(o)]; self.pairs = sum(b - a for a, b in self.span.values()); self.naming(None)

    def naming(self, old):
        """points, edges and tables in the order of the shape before as far as they are the same: that packs well.  pts: point -> its number;
        name: edge -> table (two edges may share one if their pairs do not overlap); keys: every pair's order ((table, pen) ..)"""
        new = sorted({v for e in self.use for v in e}, key=lambda v: (v[1], v[0])); at = {}; was = dict(old.pts) if old else {}
        for d, _, v, q in sorted((abs(v[0] - q[0]) + abs(v[1] - q[1]), k, v, q) for v in new for q, k in was.items()):
            if d <= 14 and v not in at and was[q] not in at.values(): at[v] = was[q]
        free = [k for k in range(64) if k not in at.values()]
        for v in new:
            if v not in at: at[v] = free.pop(0)
        self.pts = {v: k for k, v in enumerate(sorted(at, key=at.get))}; num = lambda s, e: tuple(sorted(s.pts[v] for v in e))    # no gaps
        rank = {num(old, e): k for k, e in enumerate(old.use)} if old else {}; tabs = {num(old, e): old.name[e] for e in old.use} if old else {}
        self.use = sorted(self.use, key=lambda e: rank.get(num(self, e), 99)); self.name = {}; ends = [[] for _ in range(self.tables)]
        fits = lambda k, e: all(b <= self.span[e][0] or a >= self.span[e][1] for a, b in ends[k])
        for e in sorted(self.use, key=lambda e: num(self, e) not in tabs):
            k = tabs.get(num(self, e)); k = k if k is not None and fits(k, e) else next(k for k in range(self.tables) if fits(k, e)); self.name[e] = k; ends[k].append(self.span[e])
        self.keys = [tuple((self.name[e], c) for e, c in l) for l in self.lines]; return self


class Empty: use, name, keys, xs, pairs, pts = [], {}, [], [], 0, {}


@functools.lru_cache(None)
def shape(i, k=0): return Shape(i, SLACK[k])


def named(i, old):
    """shape i with names like the ones of the shape before, short enough"""
    return next(s for s in (shape(i, k).naming(old) for k in range(len(SLACK))) if len(record(s, 0, [0] * 9)[0]) <= LONG)


def greedy(n, o):
    """what the Z80 does with a run's new and old edges: (new, old) indices, left to right"""
    i = j = 0; p = [(0, 0)]; N, O = len(n) - 1, len(o) - 1
    while i < N or j < O:
        if i < N and j < O and n[i][1] == o[j][1]: i += 1; j += 1
        elif j == O or i < N and N - i >= O - j: i += 1
        else: j += 1
        p.append((i, j))
    return p


def work(a, b):
    """-> how often each of COST's kinds comes when shape a is drawn over b"""
    f = [1, 0, 0, 0, 0, 0, len(a.use)]; prev = None; at = lambda l, y: l[y] if y < len(l) else ()
    for y in range(max(len(a.keys), len(b.keys))):
        k, o = at(a.keys, y), at(b.keys, y); x, w = at(a.xs, y), at(b.xs, y)
        if not k and not o: prev = None; continue
        if k and o: ops = [(x[i][0], w[j][0]) for i, j in greedy(k, o)]
        elif k: ops = [(u[0], v[0]) for u, v in zip(x, x[1:])]
        else: ops = [(w[0][0], w[-1][0])]
        if (k, o) != prev: f[1] += 1; f[2] += len(ops); prev = k, o
        f[3] += len(ops)
        for p, q in ops:
            if p != q: p, q = sorted((p, q)); f[4] += 1; f[5] += max(0, (q >> 1) - (p + 1 >> 1))
    return f


cost = lambda a, b: sum(p * q for p, q in zip(COST, work(a, b))) + 10.6 * a.pairs + BUILD + 1500


@functools.lru_cache(None)
def timeline():
    """-> [(t it comes, its frame in the data, its Shape)]: a shape comes as soon as it can be drawn, shows the middle of its time; at the end nothing"""
    n = len(data()); o = [(0, 0, shape(0))]; old = [Empty, shape(0)]; t = 0
    while True:
        for g in range(2, 41):                           # (nothing for a picture that is the one before)
            f = min(n - 1, t + g + 1); s = shape(f)
            if cost(s, old[0]) <= g * FREE and (s.xs != old[1].xs or colours()[f] != colours()[o[-1][1]]): break
        if t + g >= n: break
        t += g; s = named(f, old[1]); o.append((t, f, s)); old = [old[1], s]
    return [(T_0 + t, f, s) for t, f, s in o + [(n, n - 1, Empty), (n + 4, n - 1, Empty)]]


@functools.lru_cache(None)
def colours():
    """-> for every frame the 9 pens' colours: what is not seen keeps its last one"""
    o = []; c = [0] * 9
    for f in data(): c = [v if v >= 0 else w for v, w in zip(f[1], c)]; o.append(c)
    return o


def colour(p): f = (p & 1) << 7 | (p >> 1 & 1) << 3 | (p >> 2 & 1) << 5 | (p >> 3 & 1) << 1; return f | f >> 1


def record(s, wait, cols, old=None):
    """a shape's data as the drawing wants it, a page at most: where its bands begin, frames until the next, 9 colours (their places in the list), how
    many edges, the points, the edges: two points (places in here), table; the bands: first pair, how many edges, each: table and pen .. the end, 0, 255.
    -> it, and as it is packed: the coordinates (a point: its step from the one of that number before: (x + 8) << 4 | (y + 8), or 0, x, y; the bands' first
    pairs), and the rest"""
    pts = sorted(s.pts, key=s.pts.get); at = {v: 12 + 2 * k for v, k in s.pts.items()}; tab = lambda t: (t & 1) << 7 | t >> 1; ys = []; ks = []; prev = None; xy = b""
    ed = bytes(v for e in s.use for v in (at[e[0]], at[e[1]], tab(s.name[e]))); head = bytes([wait, *cols, len(s.use)])
    for y, k in enumerate(s.keys):
        if k != prev: ys.append(y); ks.append(bytes([len(k)] + [tab(t) | c << 3 for t, c in k])); prev = k
    for k, (x, y) in enumerate(pts):
        dx, dy = (x - old[k][0] + 8, y - old[k][1] + 8) if old and k in old else (0, 0); xy += bytes([dx << 4 | dy]) if 0 <= dx < 16 and 0 <= dy < 16 and dx | dy else bytes([0, x, y])
    if old is not None: old.update(enumerate(pts))
    page = head + bytes(v for p in pts for v in p) + ed; ys.append(len(s.keys))
    return bytes([1 + len(page)]) + page + b"".join(bytes([y]) + k for y, k in zip(ys, ks)) + bytes([ys[-1], 0, 255]), xy + bytes(ys), bytes([len(pts)]) + head + ed + bytes([len(ks)]) + b"".join(ks)


def path():
    """the ball: a byte a frame: its step (x + 8) << 4 | (y + 4) << 1 | another size now; where it starts; the sizes: 0-3, 5: hidden; 8 + size: cut, and
    then its 13 rows: first column << 4 | how many"""
    b = balls(); x, y, _ = b[0]; start = x, y; o = bytearray(); size = []; last = None
    for i, (u, v, s) in enumerate(b):
        dx, dy = min(7, max(-8, u - x)), min(3, max(-4, v - y)); x += dx; y += dy; cut = clip().get(i); assert s < 0 and not cut or (x, y) == (u, v), (len(o), x, u)
        new = cut or s; o.append(dx + 8 << 4 | dy + 4 << 1 | (new != last))
        if new != last: size += [8 + cut[0]] + [c << 4 | n for c, n in cut[1]] if cut else [s if s >= 0 else 5]; last = new
    return bytes(o), start, size


# the ball as the original draws it, the upper half and the middle row; pen: INKS
PICS = ("0034300 0468640 3579753 4599954", "002343200 035565530 256696652 356797653 456999654", "00024542000 00456665400 04466766440 24567976542 34579997543 34579997543",
        "0000224220000 0023456543200 0234567654320 0345678765430 1455799975541 2456899986542 3456999996543")
INKS = 0xB72, 0xC82, 0xD92, 0xFB2, 0xFD5, 0xFE8, 0xFFA, 0xFFD, 0xFFF


def sprites():
    """-> 4 x 7 rows of 16 pens: the upper halves and the middle rows, below the middle they come again from there up"""
    o = b""
    for p, n in zip(PICS, BALLS): r = p.split(); assert len(r) == n + 1 >> 1 and len(r[0]) == n; o += b"".join(bytes(int(c) for c in "0" * (6 - n // 2) + l).ljust(16, b"\0") for l in ["0"] * (7 - len(r)) + r)
    return o


def chunks(recs):
    """-> [(shapes in it, bytes, packed)]: each at most HIST bytes unpacked, 255 shapes (a byte counts them)"""
    import zxpack
    o = []; cur = b""; n = 0
    for r in recs + [None]:
        if r is None or len(cur) + len(r) > HIST or n == 255: o.append((n, len(cur), zxpack.encode(cur, 64))); assert zxpack.decode(o[-1][2]) == cur; cur = b""; n = 0
        if r is not None: cur += r; n += 1
    return o


def main():
    tl = timeline(); pal = sorted({c for f in colours() for c in f}); end = tl[-1][0] + 2; old = {}; recs = [record(s, n[0] - t, [2 * pal.index(c) for c in colours()[f]], old) for (t, f, s), n in zip(tl, tl[1:] + [(end,)])]
    A, B_ = chunks([r[1] for r in recs]), chunks([r[2] for r in recs]); gaps = collections.Counter(b[0] - a[0] for a, b in zip(tl, tl[1:])); size = lambda k: sum(len(r[k]) for r in recs)
    print(f"  the light cubes: {len(tl)} shapes, frames each {sorted(gaps.items())}; records up to {max(len(r[0]) for r in recs)} bytes; coordinates {size(1)} bytes, packed {[len(c[2]) for c in A]}, the rest {size(2)}, packed {[len(c[2]) for c in B_]}: {sum(len(c[2]) for c in A + B_)}; up to {max(len(r[1]) for r in recs)}, {max(len(r[2]) for r in recs)} each; aside at most {max(aside())}")
    print(f"  tables {max(max(s.name.values(), default=0) for _, _, s in tl) + 1}, edges {max(len(s.use) for _, _, s in tl)}, in a row {max(len(k) for _, _, s in tl for k in s.keys)}, bands {max(sum(a != b for a, b in zip(s.keys, s.keys[1:])) for _, _, s in tl if s.keys)}")
    word = lambda c: ((c >> 8) << 4 | c & 15, c >> 4 & 15); path_, (bx, by), size = path(); lut = [0] * 256
    for v in range(256): lut[v] = colour(v >> 3 & 15) if (v >> 3 & 15) < 10 else 0
    here = bytearray(); there = bytearray(); at = []
    for n, _, z in [*A, *B_]:                                 # the second page first, the rest behind the code
        q, name = (there, "0xC000") if len(there) + len(z) <= 0x4000 else (here, "li_dat"); at.append(f"        defb  {'LIG_P2' if q is there else 'LIG_PAGE'}\n        defw  {name} + {len(q)}\n        defb  {n}\n"); q += z
    (B / "light_p.bin").write_bytes(there); (B / "light_d.bin").write_bytes(here); (B / "light_b.bin").write_bytes(path_); (B / "light_s.bin").write_bytes(sprites())
    db = lambda v: "".join(f"        defb  {','.join(str(x) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16))
    (B / "light_n.inc").write_text(f"LIG_T0  equ   {T_0}\nLIG_TE  equ   {tl[-1][0]}\nLIG_N   equ   {len(tl)}\nLIG_LONG equ  {LONG}\nLIG_BX  equ   {bx}\nLIG_BY  equ   {by}\nLIG_BN  equ   {len(path_)}\n")
    (B / "light_l.inc").write_text("        align 256\nc_lut:\n" + db(lut)); (B / "light_t.inc").write_text("li_pal:\n" + db([v for c in pal for v in word(c)]) + "li_ink:\n" + db([v for c in INKS for v in word(c)]) + "li_siz:\n" + db(size) + "li_cha:\n" + "".join(at[:len(A)]) + "li_chb:\n" + "".join(at[len(A):]))
    print(f"  page 2: {len(there)} bytes, behind the code {len(here)}, the ball's path {len(path_)}, {len(size)} sizes, {len(pal)} colours")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools")); main()
