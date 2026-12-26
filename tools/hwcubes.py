#!/usr/bin/env python3
"""The green glass cubes (Amiga 21964-23011): data and exact model for src/hw/cubes.asm.  Two cubes of jelly seen from one side; data/ice/cubes.xz has
their 8 corners for every frame of the recording, smoothed in time (tools/amiga/cubes_smooth.py).  A shape every few frames in 2 x 2 pixels (mode 0, line pairs), its place at 50 Hz by the CRTC
and the ASIC's scroll.  A shape is cut into bands of line pairs in which the same edges come in the same order: data; the edges themselves are live.
Shade = front face + back face: left side 2, right side 1, lids 0."""
import collections
import functools
import json
import lzma
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAIRS = 104                               # 26 of a buffer's 32 rows
FACES = [((0, 3, 7, 4), 2, 0), ((3, 2, 6, 7), 1, 0), ((0, 1, 5, 4), 2, 1), ((1, 2, 6, 5), 1, 1), ((0, 1, 2, 3), 0, 2), ((4, 5, 6, 7), 0, 3)]  # corners, shade, layer
EDGES = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/ice/cubes.xz").read_bytes()))["parts"]


def shape(q):
    """8 corners (pixels, lines) -> the top line, 8 corners in mode 0 pixels and line pairs from the top on"""
    top = min(y for _, y in q); return top, [(x >> 1, min(PAIRS - 1, y - top >> 1)) for x, y in q]


def steady(c, was):
    """8 corners (fractions) -> the same in the drawing's steps of 2 x 2 pixels from the top line on, and how far each is off.  Which way a corner is rounded
    follows the last shape's (was: how far its corners were off): rounded each for itself they jump to and fro, seen at the top face's edges"""
    pick = lambda v, o, base: min((base + 2 * k for k in ((v - base) // 2, (v - base) // 2 + 1)), key=lambda q: ((q - v - o) ** 2 + .3 * (q - v) ** 2, q)); best = None
    xs = [pick(x, o[0], 0) for (x, _), o in zip(c, was or [(0, 0)] * 8)]; t0 = round(min(y for _, y in c))
    for top in (t0 - 1, t0, t0 + 1):
        ys = [max(top, pick(y, o[1], top)) for (_, y), o in zip(c, was or [(0, 0)] * 8)]; i = min(range(8), key=lambda i: c[i][1]); ys[i] = top
        e = sum((y - v - o[1]) ** 2 + .3 * (y - v) ** 2 for y, (_, v), o in zip(ys, c, was or [(0, 0)] * 8))
        if best is None or e < best[0]: best = e, ys
    q = [(int(x), int(y)) for x, y in zip(xs, best[1])]; return q, [(x - u, y - v) for (x, y), (u, v) in zip(q, c)]


def edge(p, e):
    """-> its first pair, its x in every pair (as the Z80 steps it: 8.8, + a half)"""
    (x0, y0), (x1, y1) = (p[i] for i in EDGES[e])
    if y0 > y1: x0, y0, x1, y1 = x1, y1, x0, y0
    if y0 == y1: return y0, []
    d = abs(x1 - x0) * 256 // (y1 - y0); d = -d if x1 < x0 else d; x = x0 * 256 + 128; return y0, [x + d * i >> 8 for i in range(y1 - y0)]


def lines(p):
    """-> for every pair the edges from left to right and the shades between them: ((edge, shade behind it: -1 = nothing) ..), and the edges' x"""
    ed = [edge(p, e) for e in range(12)]; n = max(y for _, y in p); x = {(e, a + i): v for e, (a, l) in enumerate(ed) for i, v in enumerate(l)}; o = []
    near = lambda e, y: ed[e][1][min(len(ed[e][1]) - 1, max(0, y - ed[e][0]))]
    for y in range(n):
        ev = []
        for c, s, layer in FACES:
            hit = sorted((x[e, y], e) for e in range(12) if (e, y) in x and set(EDGES[e]) <= set(c) and any({c[i], c[(i + 1) % 4]} == set(EDGES[e]) for i in range(4)))
            if len(hit) >= 2: ev += [(hit[0], s, 1), (hit[-1], -s, -1)]
        byx = collections.OrderedDict()
        for (v, e), s, c in sorted(ev): a = byx.setdefault((v, e), [0, 0]); a[0] += s; a[1] += c
        s = c = 0; l = []
        for (v, e), (ds, dc) in byx.items():
            s += ds; c += dc; sh = min(s, 4) if c else -1
            if l and l[-1][1] == sh: continue
            l.append((e, sh))
        o.append(tuple(l))
    return o, x


def bands(q):
    """lines() with as few changes from pair to pair as can be: a pair keeps the order of the one above if that draws the same"""
    top, p = shape(q); o, x = lines(p); out = []; row = lambda l, y: tuple(paint(l, x, y))
    for y, l in enumerate(o):
        if out and all((e, y) in x for e, _ in out[-1]) and all(x[a[0], y] <= x[b[0], y] for a, b in zip(out[-1], out[-1][1:])) and row(out[-1], y) == row(l, y): l = out[-1]
        out.append(l)
    return top, p, out, x


def paint(l, x, y):
    r = [-1] * 160; at = [x[e, y] for e, _ in l] + [160]
    for i, (_, s) in enumerate(l):
        for c in range(max(0, at[i]), at[i + 1]): r[c] = s
    return r


T_0, T_END, FREE = 17661, 18712, 11600    # FREE: NOPs a frame for the drawing, a little to spare
COST = 2200, 228, 116, 30, 55, 7.3       # a shape, a run, an edge in it, an edge's pair, a fill, its bytes


def greedy(n, o):
    """what the Z80 does with a run's new and old edges: (new, old) indices, left to right"""
    i = j = 0; p = [(0, 0)]; N, O = len(n) - 1, len(o) - 1
    while i < N or j < O:
        if i < N and j < O and n[i][1] == o[j][1]: i += 1; j += 1
        elif j == O or i < N and N - i >= O - j: i += 1
        else: j += 1
        p.append((i, j))
    return p


def work(new, old):
    """-> how often each of COST's kinds comes when bands()' new becomes this buffer's picture after old"""
    _, _, a, x = new; _, _, b, w = old; n = max(len(a), len(b)); f = [1, 0, 0, 0, 0, 0]; at = lambda l, y: l[y] if y < len(l) else (); y = 0
    while y < n:
        e = y + 1; k, o = at(a, y), at(b, y)
        while e < n and at(a, e) == k and at(b, e) == o: e += 1
        if k and o: ops = [((x, k[i][0]), (w, o[j][0])) for i, j in greedy(k, o)]
        elif k: ops = [((x, k[i][0]), (x, k[i + 1][0])) for i in range(len(k) - 1)]
        else: ops = [((w, o[0][0]), (w, o[-1][0]))]
        f[1] += 1; f[2] += len(ops); f[3] += len(ops) * (e - y)
        for (d, u), (g, v) in ops:
            for l in range(y, e):
                q, r = sorted((d[u, l], g[v, l]))
                if q != r: f[4] += 1; f[5] += max(0, (r >> 1) - (q + 1 >> 1))
        y = e
    return f


cost = lambda new, old: sum(a * b for a, b in zip(COST, work(new, old)))
EMPTY = (0, [(0, 0)] * 8, [], {})


@functools.lru_cache(None)
def timeline():
    """-> [(t it comes, its frame in the recording, bands()' result)]: a shape comes as soon as it can be drawn, shows the middle of its time"""
    o = []
    for part in data():
        first, c = part["first"], part["corners"]; t = first; old = [EMPTY, EMPTY]; off = None
        def get(f): q, e = steady(c[min(len(c) - 1, max(0, f - first))], off); return bands(q), e
        s, off = get(t + 1); o.append((t, t + 1, s)); old = [old[1], s]
        while True:
            for g in range(2, 9):
                f = t + g + 1; s, e = get(f)
                if cost(s, old[0]) <= g * FREE: break
            t += g
            if t >= first + len(c): break
            off = e; o.append((t, min(f, first + len(c) - 1), s)); old = [old[1], s]
        t = first + len(c)
        for g in (0, 4): o.append((t + g, t + g, EMPTY))
    return o


@functools.lru_cache(None)
def shapes():
    """-> [(t, corners, orders of the pairs)]; the orders by number (1 ..)"""
    num = {}; return [(t, p, [num.setdefault(k, len(num) + 1) for k in b]) for t, _, (_, p, b, _) in timeline()], num


def pack(p, b):
    d = [v for c in p for v in c]; i = 0
    while i < len(b):
        n = next((j for j in range(i, len(b)) if b[j] != b[i]), len(b)); d += [n - i, b[i]]; i = n
    assert len(d) < 16 + 30; return bytes(d + [0])


def colour(s): p = s + 1; f = (p & 1) << 7 | (p >> 1 & 1) << 3 | (p >> 2 & 1) << 5 | (p >> 3 & 1) << 1; return f | f >> 1


def orders(num):
    """cub_ord: 256 low bytes, 256 high bytes, the orders: edges after the first; per edge its table (2 a page of the set), the colour behind it"""
    at = 512; ad = [0] * 256; d = b""
    for k, n in num.items():
        ad[n] = at + len(d); d += bytes((len(k) - 1,)) + b"".join(bytes(((e & 1) << 7, e >> 1, colour(s))) for e, s in k)
    return ad, d


SEAMS = [y for a, b in ((7, 25), (32, 116), (126, 221), (228, 253)) for y in range(a, b + 1)]      # lines a split can be before: the other interrupts need theirs
S_PAGE, S_AT = 77, 0x3B70                 # the split's table, behind the vector ice


@functools.lru_cache(None)
def moves():
    """-> for every frame (the first line's place, the lower part's place, its first line on the screen; 0: no lower part).  A shape is shown for some frames, but the
    jelly goes on: the big cube's top face goes its way and its bottom another, and in between, where only the upright edges are, the split screen leaves out
    some lines or shows them again.  Before all of it went the corners' middle way, and the top face jumped at every new shape"""
    o = [(0, 0, 0)] * (T_END - T_0); tl = timeline(); C = {part["first"] + i: q for part in data() for i, q in enumerate(part["corners"])}; big = data()[1]["first"]; mean = lambda q: sum(y for _, y in q) / len(q); last = 128
    for (t, f, s), n in zip(tl, tl[1:]):
        if s is EMPTY: continue
        a, b = 2 * max(y for _, y in s[1][:4]) + 2, 2 * min(y for _, y in s[1][4:]) - 2
        for u in range(t, n[0]):
            q, r = C[u], C[f]; m = round(s[0] + mean(q) - mean(r)); o[u - T_0] = m, m, 0
            if t < big: continue
            hi, lo = s[0] + mean(q[:4]) - mean(r[:4]), s[0] + mean(q[4:]) - mean(r[4:]); most = max(0, b - a - 4); over = max(0, abs(lo - hi) - most) * (1 if lo > hi else -1) / 2
            hi, lo = round(hi + over), round(lo - over); ys = [y for y in SEAMS if a + max(hi, lo) <= y <= b + min(hi, lo)]
            if hi == lo or b + min(hi, lo) < 7: o[u - T_0] = lo, lo, 0
            elif a + max(hi, lo) > 253: o[u - T_0] = hi, hi, 0
            elif ys: last = min(ys, key=lambda y: abs(y - last)); o[u - T_0] = hi, lo, last
    assert all(0 <= v + 64 < 256 for p in o for v in p[:2]); return o


def wrapped():
    """The picture is a ring: a low cube's last lines come at the screen's top.  They are black there until line 26, from line 64 on until 60 (cf_7) -> the
    frames in which more would be seen, also with the shape or the place of the frame before or after"""
    tl = timeline(); mv = moves(); bad = []
    for (t, _, s), n in zip(tl, tl[1:]):
        if s is EMPTY: continue
        h = 2 * max(y for _, y in s[1]) + 2
        for u in range(max(T_0, t - 1), min(n[0] + 1, T_END)):
            a, b, _ = mv[u - T_0]; top = a + h - 256
            if top > (60 if a >= 64 else 26 if a >= 40 else 0) or b < 0 and 256 + b < 222: bad.append((u, a, b, h))
    return bad


def tops():
    """-> cub_y: the first line's places + 64; cub_s: the big cube's lower parts: the place + 64, its first line"""
    o = moves(); k = data()[1]["first"] - T_0; return bytes(a + 64 for a, _, _ in o), b"".join(bytes((b + 64, y)) for _, b, y in o[k:])


def main():
    l, num = shapes(); assert len(num) < 256; ad, d = orders(num); tp, sp = tops(); assert not wrapped(), wrapped()[:5]; assert S_AT + len(sp) <= 0x4000, len(sp)
    raw = b"".join(bytes((n - t,)) + pack(p, b) for (t, p, b), n in zip(l, [t for t, _, _ in l[1:]] + [T_END + 2])) ; assert all(n[0] - t[0] < 256 for t, n in zip(l, l[1:]))
    db = lambda v: "".join(f"        defb  {','.join(str(x) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16))
    dw = lambda n: "".join(f"        defb  {','.join(f'cub_ord + {v} {n}' if v else '0' for v in ad[i:i + 8])}\n" for i in range(0, 256, 8))
    ed = "".join(f"        defb  C_CRN + {2 * a} & 255,C_CRN + {2 * b} & 255,{(e & 1) << 7},{e >> 1}\n" for e, (a, b) in enumerate(EDGES))
    import zxpack
    (B / "cub_t.inc").write_text(f"CUB_T0  equ   {T_0}\nCUB_T1  equ   {l[0][0]}\nCUB_TE  equ   {T_END}\nCUB_N   equ   {len(l)}\nCUB_RAW equ   {len(raw)}\nCUB_S   equ   {S_AT + 0xC000}\nCUB_SP  equ   {S_PAGE}\nCUB_T2  equ   {data()[1]['first']}\nCUB_SN  equ   {len(sp) // 2}\n        align 256\ncub_ord:\n" + dw("& 255") + dw(">> 8") + db(d) + "c_edg:\n" + ed)
    (B / "cub_y.bin").write_bytes(tp); (B / "cub_s.bin").write_bytes(sp); z = zxpack.encode(raw); (B / "cub_d.zx").write_bytes(z)
    gaps = collections.Counter(b[0] - a[0] for a, b in zip(l, l[1:])); print(f"  the glass cubes: {len(l)} shapes, frames each {sorted(gaps.items())}, {len(raw)} bytes, packed {len(z)}; {len(num)} orders, {len(d)} bytes")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools")); main()
