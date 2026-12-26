#!/usr/bin/env python3
"""The ship of the still pictures (Amiga 25960-28240): data and exact model for src/hw/ship.asm.  data/ship/ship.xz (tools/amiga/ship_data.py) has the original's
own polygons, in the two orders it draws them in, and their projected points in every frame.
As the light cubes (tools/hwlight.py): shapes in 2 x 2 pixels, drawn by cubedraw.inc: only what differs from the buffer's last shape.  Behind the ship is a
picture: pen 0 is the clean picture's bytes."""
import functools
import json
import lzma
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"; sys.path.insert(0, str(ROOT / "tools"))
import hwdoors as H  # noqa: E402
import hwlight as L  # noqa: E402
PAIRS, WIDE = 100, 160
SLACK = 2, 4, 6, 9
PEN = 0, 1, 2, 3, 4, 5, 6, 7                             # the original's colours 1-7


def cross(p): (x0, y0), (x1, y1), (x2, y2) = p[:3]; return (x0 - x1) * (y1 - y2) - (x1 - x2) * (y0 - y1)


def polygons(ship, P):
    """what the original draws with the points P: [(colour, points)], the last on top"""
    o = []
    for v, c in ship["A" if cross([P[k] for k in (0, 2, 22)]) > 0 else "B"]:
        p = [P[k] for k in v[:-1]]
        if cross(p) > 0: o.append((c, p))
    return o


def clip(p, box):
    for ax, lim, s in ((0, box[0], 1), (0, box[2], -1), (1, box[1], 1), (1, box[3], -1)):
        q = []
        for a, b in zip(p, p[1:] + p[:1]):
            ia, ib = (a[ax] - lim) * s >= 0, (b[ax] - lim) * s >= 0
            if ia: q.append(tuple(a))
            if ia != ib: t = (lim - a[ax]) / (b[ax] - a[ax]); c = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; c[ax] = lim; q.append(tuple(c))
        p = q
        if not p: break
    return p


class Shape(L.Shape):
    tables, wide = 14, WIDE

    def __init__(self, polys, slack, points=()):
        g = []; self.corner = {}
        for k, (x, y) in enumerate(points): self.corner.setdefault((round(x) >> 1, round(y) >> 1), k)
        for c, p in polys:
            q = [(min(WIDE, max(0, round(x) >> 1)), min(PAIRS, max(0, round(y) >> 1))) for x, y in clip(p, (0, 0, 2 * WIDE, 2 * PAIRS))]; q = tuple(a for a, b in zip(q, q[1:] + q[:1]) if a != b)
            if len(q) > 2: g.append((PEN[c], q, None))
        if any(max(y for _, y in p) > min(y for _, y in p) for _, p, _ in g): self.bands(g, slack)
        else: self.use, self.name, self.keys, self.xs, self.pairs, self.pts, self.lines, self.span, self.tabs = [], {}, [], [], 0, {}, [], {}, {}


    def again(self): import copy; return copy.copy(self)

    def naming(self, old, keep=True, room=48):
        """the ship's 33 corners have their own numbers, points at the window's border get others; edges and tables as in the shape before where they are the same:
        that packs well"""
        new = sorted({v for e in self.use for v in e}, key=lambda v: (v[1], v[0])); at = {v: self.corner[v] for v in new if v in self.corner}; was = {v: k for v, k in old.pts.items() if k >= CORNERS} if old else {}
        for d, _, v, q in sorted((abs(v[0] - q[0]) + abs(v[1] - q[1]), k, v, q) for v in new if v not in at for q, k in was.items()):
            if v not in at and was[q] not in at.values(): at[v] = was[q]
        free = [k for k in range(CORNERS, room) if k not in at.values()]
        for v in new:
            if v not in at: at[v] = free.pop(0)
        self.pts = at; num = lambda s, e: tuple(sorted(s.pts[v] for v in e)); rank = {num(old, e): k for k, e in enumerate(old.use)} if old else {}; tabs = dict(old.tabs) if old and keep else {}
        self.use = sorted(self.use, key=lambda e: (rank.get(num(self, e), 99), num(self, e))); self.name = {}; ends = [[] for _ in range(self.tables)]; fits = lambda k, e: all(b <= self.span[e][0] or a >= self.span[e][1] for a, b in ends[k])
        for e in sorted(self.use, key=lambda e: num(self, e) not in tabs):
            k = tabs.get(num(self, e)); k = k if k is not None and fits(k, e) else next(k for k in range(self.tables) if fits(k, e)); self.name[e] = k; ends[k].append(self.span[e]); tabs[num(self, e)] = k
        self.tabs = tabs; self.keys = [tuple((self.name[e], c) for e, c in l) for l in self.lines]; return self


CORNERS = 33
HEAD = 12                                                # bytes before the points in their page; the last of them: how many edges


def bands(s):
    """-> [(first pair, the order's bytes: how many edges, each: table and pen)] and behind the last one"""
    o = []; prev = None; tab = lambda t: (t & 1) << 7 | t >> 1
    for y, k in enumerate(s.keys):
        if k != prev: o.append((y, bytes([len(k)] + [tab(t) | c << 3 for t, c in k]))); prev = k
    return o, len(s.keys)


def edges(s): return bytes(v for e in s.use for v in (HEAD + 2 * s.pts[e[0]], HEAD + 2 * s.pts[e[1]], (s.name[e] & 1) << 7 | s.name[e] >> 1))


def pages(s):
    """-> the page of the points and edges, the page of the bands, as the drawing wants them"""
    n = max(s.pts.values(), default=-1) + 1; p = bytearray(2 * n)
    for (x, y), k in s.pts.items(): p[2 * k:2 * k + 2] = bytes((x, y))
    b, end = bands(s); return bytes(HEAD - 1) + bytes([len(s.use)]) + bytes(p) + edges(s), b"\1" + b"".join(bytes([y]) + k for y, k in b) + bytes([end, 0, 255])


def record(s, wait, was):
    """a shape as it is packed: the coordinates (how many points; each its step from the one of that number before: (x + 8) << 4 | (y + 8), or 0, x, y; the bands'
    first pairs and the end), the rest (frames until the next; how many edges, the edges: two points, table: 255 if they are the ones before; how many bands,
    their orders).  was: what the Z80 has: {point: x, y}, "edges" """
    n = max(s.pts.values(), default=-1) + 1; at = {k: v for v, k in s.pts.items()}; a = bytearray([n]); b, end = bands(s); e = edges(s)
    for k in range(n):
        x, y = was.get(k, (0, 0)); u, v = at.get(k, (x, y)); dx, dy = u - x + 8, v - y + 8; a += bytes([dx << 4 | dy]) if 0 <= dx < 16 and 0 <= dy < 16 and dx | dy else bytes([0, u, v]); was[k] = u, v
    r = bytes([wait]) + (b"\xFF" if was.get("edges") == (n, e) else bytes([len(s.use)]) + e) + bytes([len(b)]) + b"".join(k for _, k in b); was["edges"] = n, e         # (they are behind the points)
    return bytes(a) + bytes(y for y, _ in b) + bytes([end]), r


LAG = dict(hangar=9, castle=8, machine=8)                # the original shows a place so many frames after it has reckoned it
FREE = dict(hangar=12000, castle=10800, machine=10500)   # NOPs a frame for the drawing, a little to spare; less where the next picture is unpacked meanwhile
READY = dict(castle=22800, machine=23600)                  # until then the pictures are unpacked and copied; of the ship there is nothing to see but specks
RATE = dict(castle=40, machine=85); BIG = 23720                       # so many bytes of it a frame
BUILD = 6000                                             # to unpack a shape and put it together
# a shape, an edge, its pair, a run, an edge in it, its pair; a fill, its bytes; a copy, its bytes: fitted to tools/test_hwship_z80.py
COST = 174.9, 275.9, 27.9, 84.9, 117.6, -1.4, 72.2, 3.5, 138.7, 6.5


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/ship/ship.xz").read_bytes()))


@functools.lru_cache(None)
def places(scene):
    """-> [(frame of the demo - 4303 in which the original shows it, the points)]"""
    return [(f + LAG[scene] - 4303, p) for f, p in data()["scenes"][scene]["points"]]


@functools.lru_cache(None)
def shape(scene, k, slack=0): p = places(scene)[k][1]; return Shape(polygons(data(), p), SLACK[slack], p)


def named(scene, k, old):
    for j in range(2 * len(SLACK)):
        s = shape(scene, k, j >> 1)
        try: s.naming(old, not j & 1)
        except StopIteration: continue                   # (more tables than there are)
        if max(map(len, pages(s))) < 256: return s
    raise ValueError((scene, k))


def work(a, b):
    """-> how often each of COST's kinds comes when shape a is drawn over b"""
    f = [1, len(a.use), a.pairs, 0, 0, 0, 0, 0, 0, 0]; prev = None; at = lambda l, y: l[y] if y < len(l) else ()
    for y in range(max(len(a.keys), len(b.keys))):
        k, o = at(a.keys, y), at(b.keys, y); x, w = at(a.xs, y), at(b.xs, y)
        if not k and not o: prev = None; continue
        if k and o: ops = [(x[i][0], w[j][0], i, j) for i, j in L.greedy(k, o)]
        elif k: ops = [(u[0], v[0], i, None) for i, (u, v) in enumerate(zip(x, x[1:]))]
        else: ops = [(w[0][0], w[-1][0], None, 0)]
        if (k, o) != prev: f[3] += 1; f[4] += len(ops); prev = k, o
        f[5] += len(ops)
        for n, (p, q, i, j) in enumerate(ops):
            if p == q: continue
            if k and o: pen = (x[i][1] if q > p else x[i - 1][1] if i else 0)   # it went left: the colour behind it, right: the one before
            else: pen = x[i][1] if k else 0
            p, q = sorted((p, q)); v = 6 if pen else 8; f[v] += 1; f[v + 1] += max(0, (q >> 1) - (p + 1 >> 1))
    return f


def cost(a, b): return 1.03 * sum(p * q for p, q in zip(COST, work(a, b))) + 1500


@functools.lru_cache(None)
def timeline(scene):
    """-> [(t it comes, which place, its Shape)]; as soon as it can be drawn, with the place of the middle of its time"""
    P = places(scene); T = [t for t, _ in P]; end = data()["scenes"][scene]["last"] + LAG[scene] - 4303; at = lambda t: max((k for k, u in enumerate(T) if u <= t), default=0)
    t = max(T[0], READY.get(scene, 0)); last = at(t); o = [(t, last, named(scene, last, None))]; old = [L.Empty, o[0][2]]
    while True:
        g = 2
        while t + g < end:
            k = at(t + g + (1 if g < 4 else g // 2)); s = shape(scene, k)
            if k != last and s.xs != old[1].xs and cost(s, old[0]) + BUILD <= g * FREE[scene]: break
            g += 1
        if t + g >= end: break
        t += g; s = named(scene, k, old[1]); o.append((t, k, s)); old = [old[1], s]; last = k
    if len(o) % 2 != (scene != "castle"): o.append((t + 6, k, s.again()))    # the last one is to be in the buffer at 0x4000
    return o


PAGE = 63                                                # ship.asm; behind its code: DATA
DATA = 0xE000
PAGES = 65, 66, 67, 81                                   # what is packed
HIST = 0x2000                                            # a stream's unpacked history: 0x6000 on in banks 4, 5 (before it the music's pieces: up to 0x1FE6 bytes, at the machine)
MAG = 9
T = dict(title=20747, black=21618, hangar=21644, hangar_o=22456, planet=22482, planet_o=22743, castle=22773, castle_o=23527, machine=23556, doors=23952)      # (the doors: 9 frames later than the original's: until then they are unpacked)


@functools.lru_cache(None)
def pics():
    p = json.loads(lzma.decompress((ROOT / "data/ship/pics.xz").read_bytes())); d = p["pics"]["doors"]
    d["pens"] = ["".join(f"{c:x}" for c in l) for l in H.simpler([[int(c, 16) for c in l] for l in d["pens"]], d["pals"][0], D_LIGHT)]; return p


def mode0(n):
    """-> a picture's bytes in columns: the upper 200 lines, the lower 56"""
    r = [[L.colour(int(l[x], 16)) & 0xAA | L.colour(int(l[x + 1], 16)) & 0x55 for x in range(0, 160, 2)] for l in pics()["pics"][n]["pens"]]
    return bytes(r[y][x] for x in range(80) for y in range(200)), bytes(r[y][x] for x in range(80) for y in range(200, 256))


def title():
    """-> mode 1 bytes, rows; x in bytes, y, bytes a row, rows"""
    t = pics()["title"]; o = b""; w = len(t["pens"][0]) // 4
    for l in t["pens"]:
        for x in range(0, 4 * w, 4): v = [int(c) for c in l[x:x + 4]]; o += bytes([sum((p & 1) << 7 - i | (p >> 1) << 3 - i for i, p in enumerate(v))])
    return o, t["x"] // 4, t["y"], w, len(t["pens"])


def inks(): c = sorted({v for m in pics()["man"] for r in m[3] for v in r if v >= 0}); assert len(c) <= 15; return c


def man():
    """-> the man's pictures: [(t it comes, record)]: how many sprites, each: x (half pixels, 2 bytes), y, 128 bytes: 16 rows of 16 inks"""
    ink = {c: k + 1 for k, c in enumerate(inks())}; o = []
    for f, x, y, r in pics()["man"]:
        sp = []
        for j in range(0, len(r), 16):
            q = r[j:j + 16]; on = [i for i in range(len(r[0])) if any(l[i] >= 0 for l in q)]
            for a in (range(on[0], on[-1] + 1, 16) if on else ()):
                px = [[ink.get(l[i], 0) if i < len(l) else 0 for i in range(a, a + 16)] for l in q] + [[0] * 16] * (16 - len(q)); sp.append(struct.pack("<HB", 2 * (x + a), y + j) + bytes(l[i] << 4 | l[i + 1] for l in px for i in range(0, 16, 2)))
        assert len(sp) <= 8; o.append((max(f - 4303, T["hangar"] - 1) if o else T["hangar"] - 2, bytes([len(sp)]) + b"".join(sp)))
    return o


TINY = "............g... .....d..bb.bWg.. ............g...", ".............g... ......d.bb.bWg.. ............g...", "............g... .....d..bbb.Wg.. ............g...", "............g... ......d..bbbWg.. ............g..."
TINYC = dict(W=0xDDF, b=0x09D, d=0x069, g=0x446)
TINY_T, TINY_X, TINY_Y, TINY_N = 26794 - 4303, 185, 194, 142


def fire(a): return (a >> 1) + (a >> 3) & 3              # which of the four, a frames after TINY_T


def tiny():
    """the small ship before the planet: 4 sprites (256 bytes each) that differ in the fire, its middle row the 8th; its nose at x 12"""
    o = b""
    for t in TINY: r = t.split(); o += b"".join(bytes((" WbdgX".index(c) if c != "." else 0) for c in l[:16].ljust(16, ".")) for l in ["." * 16] * 7 + r + ["." * 16] * 6)
    return o


SEAM = (0, 166), (5, 166), (20, 151), (38, 151), (53, 166), (71, 166), (85, 152), (171, 152), (185, 166), (238, 166), (252, 152), (256, 152)
EDGES = 23977                                            # the edges' sprites are on
OPEN, D_L, D_R, D_LIGHT, D_LAST = 23993, H.D_L, H.D_R, 13, 180                 # the doors: one pixel a frame each from then on; byte columns; the light's pen


def seam(y): a, b = next((a, b) for a, b in zip(SEAM, SEAM[1:]) if a[0] <= y <= b[0]); return a[1] + (b[1] - a[1]) * (y - a[0]) // (b[0] - a[0])


def moved(t): return min(max(t - OPEN, 0), D_LAST)                             # both halves, Amiga pixels
def light(t): return min(max((t - 24002) // 8 + 1, 0), 15)


def edge_sprites():
    """the doors' edges, 8 sprites each, a pixel 2 x 2 Amiga pixels, 32 lines: the left one from x 148 on, the right one from 140 on; what lies beyond is clear"""
    r = pics()["pics"]["doors"]["pens"]; o = b""
    for x0, left in ((148, 1), (140, 0)): o += bytes((int(r[y][x // 2], 16) or 8) if (x < seam(y)) == left else 0 for y in range(0, 256, 2) for x in range(x0, x0 + 32, 2))
    return o


def doors():
    """the doors' pictures: [(t, pixels of mode 0 both halves have moved)]: one every 2 frames; the edges move a pixel (of the Amiga's) in every frame"""
    return [(EDGES, 0)] + [(OPEN + 2 * n, n) for n in range(1, H.STEPS + 1)]


HOLES = (19, 0x3560), (83, 0x3758), (81, 0x3798), (81, 0x1E10), (10, 0x3B58), (5, 0x3BD0), (2, 0x3C00), (1, 0x3C58), (6, 0x3C78), (7, 0x3CA0), (9, 0x3D50), (78, 0x27A0)      # what other parts left of their pages: the doors' code


def door_screen():
    """the closed doors' lines 0-199 as they are on the screen"""
    o = bytearray(16384); l = pics()["pics"]["doors"]["pens"]
    for y in range(200):
        for x in range(80): o[(y >> 3) * 80 + (y & 7) * 2048 + x] = L.colour(int(l[y][2 * x], 16)) & 0xAA | L.colour(int(l[y][2 * x + 1], 16)) & 0x55
    for g in range(0, 16384, 2048): o[g + 2000:g + 2048] = o[g + 1999:g + 2000] * 48
    return bytes(o[:-48])


@functools.lru_cache(None)
def door_code(more=()):
    """-> hwdoors.build(); its pieces in HOLES (and MORE of them): for the Z80 {name: (bank, address, [(page, address)])}: the code for buffer 0 (its first piece is
    unpacked behind the flight through the machine), the picture, the phrases; the rest of the code as phrases"""
    import zxpack
    o = H.build([[int(c, 16) for c in l] for l in pics()["pics"]["doors"]["pens"]], D_LIGHT, L.colour); room = [[p, a, {(78, 0x27A0): 0x2B00, (81, 0x1E10): 0x2700}.get((p, a), 0x4000) - a] for p, a in (*HOLES, *more)]; files = {}; jobs = {}
    book, (b1, a2, b2) = H.phrases([o[1]["code"][0], o[0]["code"][1], o[1]["code"][1]]); assert len(a2) and len(o[0]["code"][1]) <= 0x1000 and len(book) < 0xF00

    def put(name, bank, to, raw, enc):
        at = 0; l = []; jobs[name] = bank, to, l
        while at < len(raw):
            rest = enc(raw[at:]); fit = [r for r in room if r[2] >= len(rest)]
            if fit: r = min(fit, key=lambda r: r[2]); z, n = rest, len(raw) - at
            else:
                r = max(room, key=lambda r: r[2]); lo, hi = 0, len(raw) - at
                if r[2] < 100: raise SystemExit("hwship: no room for the doors' code")
                while hi - lo > (16 if hi - lo > 64 and enc is zx else 1):
                    mid = (lo + hi) // 2
                    if len(enc(raw[at:at + mid])) <= r[2]: lo = mid
                    else: hi = mid
                n = lo; z = enc(raw[at:at + n])
            l.append((r[0], 0xC000 + r[1])); files[r[0], r[1]] = z; r[1] += len(z); r[2] -= len(z); at += n
    zx = lambda b: zxpack.encode(b, 64); ph = lambda b: b + b"\xFF"
    put("a1", 0xC6, 0x4000, o[0]["code"][0], zx); put("pic", 0xC3, 0x4000, door_screen(), zx); put("book", 0xC5, 0xA200, book, zx)
    put("b1", 0xC7, 0x4000, b1, ph); put("a2", 0xC5, 0x6000, a2, ph); put("b2", 0xC5, 0x7000, b2, ph)
    return o, jobs, files, sum(r[2] for r in room)


def script():
    """what the frame's interrupt does by itself: [(t, command, a, b, c)]: 1: palettes a, level b, c: 1 out (max(0, colour - b)), 0 in (min(colour, b));
    2: the screen: a: CRTC register 12, b: which lower part, + 128: mode 1; c: the line from which on the second palette is; 3: the doors' light a"""
    o = [(T["title"], 2, 0x30, 128, 0), (T["title"], 1, 5, 15, 0), (T["black"], 1, 5, 0, 0)]
    two = lambda n: pics()["pics"][n]["split"]
    for k, (n, crt, slot, din, step, out, dout) in enumerate((("hangar", 0x10, 0, 2, 1, "hangar_o", 2), ("planet", 0x30, 1, 2, 1, "planet_o", 1), ("castle", 0x10, 0, 1, 4, "castle_o", 2), ("machine", 0x30, 1, 1, 4, None, 0), ("doors", 0x30, 0, 0, 0, None, 0))):
        o.append((T[n], 2, crt, slot, two(n)))
        if not din: o.append((T[n], 1, k, 15, 0)); continue
        o += [(T[n] + step * i, 1, k, v, 0) for i, v in enumerate([*range(1, 15, din), 15])]
        if out: o += [(T[out] + i, 1, k, v, 1) for i, v in enumerate([*range(1, 15, dout), 15])]
    o += [(24002 + 8 * k, 3, k + 1, 0, 0) for k in range(15)]; return sorted(o, key=lambda v: (v[0], v[1]))    # (a frame's palettes are made the frame before: they come first)


def main():
    import zxpack
    pack = lambda b: zxpack.encode(b, 64); word = lambda c: bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15)); db = lambda v: "".join(f"        defb  {','.join(str(x) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16))
    blobs = []; A, C = [], []; was = {}; n = {}
    for scene in LAG:
        tl = timeline(scene); n[scene] = tl; r = [record(s, min(255, u - t), was) for (t, _, s), u in zip(tl, [t for t, _, _ in tl[1:]] + [tl[-1][0] + 2])]; k = 0
        if scene == "hangar": A.append([r[0][0]]); C.append([r[0][1]]); m = man(); C += [[bytes([v - t]) + b for (t, b), v in zip(m, [t for t, _ in m[1:]] + [m[-1][0] + 1])]]; k = 1
        A.append([a for a, _ in r[k:]]); C.append([c for _, c in r[k:]])

    def chunks(L_, name):
        o = []
        for recs in L_:
            cur = b""; c = 0
            for r in recs + [None]:
                if r is None or len(cur) + len(r) > HIST or c == 255: z = pack(cur); o.append((name + str(len(o)), c)); blobs.append((o[-1][0], z)); cur = b""; c = 0
                if r is not None: cur += r; c += 1
        return o
    assert max(len(bands(s)[0]) for v in n.values() for _, _, s in v) < 48
    ca, cc = chunks(A, "a"), chunks(C, "b"); ship = sum(len(z) for _, z in blobs)
    for p in pics()["pics"]: u, d = mode0(p); blobs += ([(p + "_u", pack(u))] if p != "doors" else []) + [(p + "_d", pack(d))]      # (the doors: door_screen())
    ti, tx, ty, tw, th = title(); blobs += [("title", pack(ti)), ("edges", pack(edge_sprites()))]
    room = {p: 0x4000 for p in PAGES} | {PAGE: 0x10000 - DATA}; pages = {p: bytearray() for p in room}; at = {}
    for name, z in sorted(blobs, key=lambda b: -len(b[1])):
        p = min((q for q in room if room[q] - len(pages[q]) >= len(z)), key=lambda q: room[q] - len(pages[q])); at[name] = p, (DATA if p == PAGE else 0xC000) + len(pages[p]); pages[p] += z
    for p in PAGES: (B / f"ship_{p}.bin").write_bytes(pages[p])
    (B / "ship_d.bin").write_bytes(pages[PAGE]); lut = bytes(L.colour(v >> 3 & 15) for v in range(256)); (B / "ship_y.bin").write_bytes(tiny())
    job = lambda name, rate: f"sj_{name}: defb  {at[name][0]}\n        defw  {at[name][1]}\n        defb  0xC6,{rate}\n"
    t = "".join(job(p + e, 255 if e == "_d" else r) for p, r in (("hangar", 255), ("planet", 255), ("castle", 255), ("machine", RATE["castle"]), ("doors", 255)) for e in ("_u", "_d") if p + e != "doors_u")    # (the upper parts of the last two come during a flight)
    t += job("title", 255) + ""; code, jobs, files, left = door_code(tuple((p, len(pages[p])) for p in PAGES if p != 81 and len(pages[p]) < 0x3F00)); jobs = dict(jobs, edges=(0xC7, 0x4000, [at["edges"]])); args = []
    for name in ("edges", "a1", "pic", "book", "b1", "a2", "b2"):
        bank, at_, l = jobs[name]; t += "sh_ded:\n" if name == "edges" else "sh_da1:\n" if name == "a1" else "sh_dpc:\n" if name == "pic" else ""; t += f"        defb  {bank}\n        defw  {at_}\n" + "".join(f"        defb  {p}\n        defw  {a}\n" for p, a in l) + "        defb  0\n"
    for k, ((p, a), z) in enumerate(sorted(files.items())): (B / f"door_{k}.bin").write_bytes(z); args.append(f"{p}+{a:#x}:build/door_{k}.bin")
    (B / "door_args.txt").write_text(" ".join(args) + "\n"); d = ""
    for k, o in enumerate(code):
        (b1, a1, b2, a2, _) = H.PLACE[k]; d += f"n_p{k}:   defb  {b1},{b2},{80 - o['cut'] + 1}\n        defw  {a1},{o['right']},{a2},n_l{k},n_r{k}\n"
    d += "".join(f"n_{'lr'[h]}{k}:\n" + "".join(f"        defw  {','.join(map(str, v[i:i + 10]))}\n" for i in range(0, len(v), 10)) for k, o in enumerate(code) for h, v in enumerate(o["ends"]))
    (B / "door_t.inc").write_text(d); print(f"  the doors: code {[len(c) for o in code for c in o['code']]}, packed {sum(map(len, files.values()))} in {len(files)} holes, {left} left; a step at most {[max(o['cost']) for o in code]} NOPs")
    t += "sh_cha:\n" + "".join(f"        defb  {at[k][0]}\n        defw  {at[k][1]}\n        defb  {c}\n" for k, c in ca) + "sh_chb:\n" + "".join(f"        defb  {at[k][0]}\n        defw  {at[k][1]}\n        defb  {c}\n" for k, c in cc)
    t += "sh_scr:\n" + "".join(f"        defw  {u}\n        defb  {c},{a},{b},{d}\n" for u, c, a, b, d in script()) + "        defw  0xFFFF\n"
    pal = b""; man_i = inks(); tin = [TINYC[c] for c in "Wbdg"]
    for k, (name, p) in enumerate(pics()["pics"].items()):
        if name == "doors": p = dict(p, pals=[[c if i != D_LIGHT else 0 for i, c in enumerate(p["pals"][0])]])
        spr = man_i if k == 0 else tin if k == 1 else p["pals"][0][1:] if name == "doors" else []; pal += b"".join(word(c) for c in p["pals"][0]) + b"".join(word(c) for c in p["pals"][-1]) + b"".join(word(c) for c in (spr + [0] * 15)[:15]) + b"\0\0"
    pal += b"".join(word(c) for c in (pics()["title"]["pal"] + [0] * 44)); t += "sh_pal:\n" + db(pal)
    (B / "ship_t.inc").write_text(t); (B / "ship_l.inc").write_text("        align 256\nc_lut:\n" + db(lut)); eq = dict(SHT_X=tx, SHT_Y=ty, SHT_W=tw, SHT_H=th, TIN_T=TINY_T, TIN_X=2 * (TINY_X - 12), TIN_Y=TINY_Y - 8, TIN_N=TINY_N, SHM_N=len(man()), SHM_T=man()[0][0], SHM_L=max(len(b) for _, b in man()) + 1,
              SHA_L=max(len(r) for a in A for r in a), SHB_L=max(len(r) for a in [C[0], *C[2:]] for r in a), SHIP_D=DATA, SHY_L=48, D_OPEN=OPEN, D_LAST=D_LAST, D_STP=H.STEPS, D_EDG=EDGES, SHB_MACHINE=sum(t < BIG for t, _, _ in n["machine"]), D_RTE=RATE["machine"], D_LIGHT=D_LIGHT, D_LBY=L.colour(D_LIGHT), D_L=D_L, D_R=D_R, **{"SHT_" + k.upper(): v for k, v in T.items()})
    for s, tl in n.items(): k = s == "hangar"; eq |= {"SHN_" + s.upper(): len(tl) - k, "SHF_" + s.upper(): tl[k][0], "SHE_" + s.upper(): tl[-1][0]}
    (B / "ship_n.inc").write_text("".join(f"{k:12} equ   {v}\n" for k, v in eq.items()))
    print(f"  the ship: {[len(v) for v in n.values()]} shapes, {ship} bytes with the man's {len(man())} pictures; the pictures {sum(len(z) for k, z in blobs if k[-2:] in ('_u', '_d'))}, the title {len(blobs[-1][1])}; free in the pages {[(p, room[p] - len(v)) for p, v in pages.items()]}; longest records {eq['SHA_L']}, {eq['SHB_L']}, {eq['SHM_L']}")


if __name__ == "__main__":
    main()
