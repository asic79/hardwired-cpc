#!/usr/bin/env python3
"""Hardwired's chequered valley: the picture and its rise (shown by src/hw/stars.asm while the stars go on), the balls' data for
src/hw/valley.asm, and a model.
The picture: mode 1, 108 lines from line 148 on, at 0x4580 (8 rows, then the 2K blocks begin again: 6 more from 0x4000), packed
row by row, column by column.  It rises by a screen split that goes up a line a frame.
data/valley/valley.xz: the recording's picture in 4 pens, the balls' starts and bounces from the original's memory."""
import functools
import json
import lzma
import pathlib
import sys

import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGE = 75
A2T = 1 - 4304
T_R0, T_R1, TOP, FIRST = 13240, 13345, 148, 254  # it comes up on line FIRST, is there from T_R1 on
T_LOW = 13292                                  # no stars below line 199 from this picture on (the valley's last rows are there)
T_BALLS, T_GO = 13473, 13494                   # page 75 takes over (the last stars stay, all but black); its first own frame
INKS = 0x000, 0x44A, 0xAAC, 0xDDF; ROWS = 14; AT = 0x4580


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/valley/valley.xz").read_bytes()))


@functools.lru_cache(None)
def lines(): p = data()["pen"][TOP - 144:]; return [[int(c) for c in l] for l in p] + [[0] * 320] * (8 * ROWS - len(p))


def top(t):
    """The valley's first line in frame t; None: not yet"""
    return None if t < T_R0 else TOP if t >= T_R1 else FIRST - (t - T_R0)


def rowbytes(y): p = lines()[y]; return bytes(sum((p[x + k] & 1) << 7 - k | (p[x + k] >> 1) << 3 - k for k in range(4)) for x in range(0, 320, 4))


def rows(): return [bytes(b for c in zip(*(rowbytes(8 * r + l) for l in range(8))) for b in c) for r in range(ROWS)]


def address(y): r = y >> 3; return 0x4000 + (AT + 80 * r & 0x7FF) + (y & 7) * 0x800


# ---- the balls: 32, moved live (x, y of 9.7 bits, a frame: + vx, + vy, vy + GRAV; a bounce puts a ball where the original's is).
# 16 sprites hold them, one to five each: who is where is reckoned here.  A sprite's picture is made again when a ball in
# it is more than a pixel off (three a frame, more if one has to)
GRAV = 0x1800 >> 9
T_FADE, T_FALL = 13501, 13530                  # they fade in where they are, 15 steps of two frames; the first picture they move in
BALL = (0x334, 0x556, 0xAAB)
RATE = 2.2                                     # new pictures a step the CPC has time for (3300 NOPs each)
SLACK = 5                                      # so far behind it takes three pixels for good, too
EXT = 8                                        # balls that far apart still share a sprite: squeezed to its 5 (16 - 11)


@functools.lru_cache(None)
def places():
    """-> each step's {ball: (x, y)}, its bounces [(ball, None or (x, y, vx, vy))], as the CPC reckons them; step 0: the start"""
    D = data(); q = lambda v: v + 256 >> 9; s = [[q(v) for v in (*p[:2], *p[2:])] for p in D["start"]]; on = [1] * 32; P = []; E = []; hold = {}
    for n, st in enumerate(D["steps"]):
        ev = {i: v for i, v in st}; e = []
        for i in range(32):
            if not on[i]: continue
            if i in ev and ev[i] is None: on[i] = 0; e.append((i, None)); continue
            if i in ev: s[i] = [q(v) for v in ev[i]]; e.append((i, tuple(s[i])))
            else: p = s[i]; p[0] += p[2]; p[1] += p[3]; p[3] += GRAV
        if n == 1: hold = {i: tuple(s[i]) for i in range(32)}     # they wait here while they fade in
        if n >= 1: P.append({i: (s[i][0] >> 7, s[i][1] >> 7) for i in range(32) if on[i]}); E.append(e if n > 1 else [])
    return P, E, hold


def spread(p, m): return max(max(v) - min(v) for v in ([p[i][k] for i in m] for k in (0, 1)))


def content(p, m):
    """A sprite's picture for the balls m: {ball: its place in it, 0-5}, the ball that places the sprite: the one that gives the least error"""
    o = []
    for k in (0, 1): v = [p[i][k] for i in m]; a, e = min(v), max(v) - min(v); o.append([x - a if e <= 5 else round((x - a) * 5 / e) for x in v])
    c = dict(zip(m, zip(*o))); return dict(c=c, a=min(m, key=lambda a: off(p, dict(c=c, a=a))))


def off(p, g):
    """The farthest a ball of sprite g is shown from where it is"""
    a = g["a"]; bx, by = p[a][0] - g["c"][a][0], p[a][1] - g["c"][a][1]; return max(max(abs(bx + x - p[i][0]), abs(by + y - p[i][1])) for i, (x, y) in g["c"].items())


def life(n, m):
    """For how many steps from n on the balls m stay near enough for one sprite (they are not: the less the farther)"""
    P = places()[0]
    if (d := spread(P[n], m)) > EXT: return -20 * d
    for j in range(n, min(n + 60, len(P))):
        q = [i for i in m if i in P[j]]
        if len(q) < 2: return 60
        if spread(P[j], q) > EXT: return j - n
    return 60


@functools.lru_cache(None)
def sprites():
    """-> for each step: [(sprite, its new picture or None: off)], all 16 sprites"""
    S = [None] * 16; out = []; frames = []; drawn = [None] * 16; debt = 0          # (debt: what the steps before have taken too much of, in pictures)
    for n, p in enumerate(places()[0]):
        G = [[] for _ in S]; new = []; dirty = set()
        for k, g in enumerate(S):
            if not g: continue
            m = [i for i in g["c"] if i in p]
            if len(m) < len(g["c"]):          # one is gone: nothing to do if another one is at its place
                if not m or g["a"] not in p or {g["c"][i] for i in g["c"]} != {g["c"][i] for i in m}: dirty.add(k)
                else: S[k] = dict(a=g["a"], c={i: g["c"][i] for i in m})
            while m and spread(p, m) > EXT: far = max(m, key=lambda i: (life(n, [j for j in m if j != i]), i)); m.remove(far); new.append(far); dirty.add(k)
            G[k] = m
        seen = {i for m in G for i in m} | set(new); new += [i for i in p if i not in seen]
        for i in new:
            near = max((spread(p, m + [i]) == 0, life(n, m + [i]), -k) for k, m in enumerate(G) if m or not any(G)); empty = [k for k, m in enumerate(G) if not m]
            if any(G) and near[0]: k = -near[2]
            elif empty: k = min(empty, key=lambda k: drawn[k] != ((0, 0), {(0, 0)}))
            else:
                l, a, b = max((life(n, G[a] + G[b]) - 6, a, b) for a in range(16) for b in range(a))     # (two sprites are made then, not one)
                if near[1] >= l: k = -near[2]
                else: G[a] += G[b]; dirty.add(a); k = b; G[b] = []
            G[k].append(i); dirty.add(k)
        must = [k for k in dirty if G[k]]
        for e, k in sorted(((off(p, g), k) for k, g in enumerate(S) if g and k not in dirty), reverse=True):
            if e > 3 or e > 2 and debt < SLACK or e > 1 and len(must) + debt < 3: must.append(k)
        o = []
        for k in dirty:
            if not G[k]:
                if S[k]: o.append((k, None))
                S[k] = None
        for k in must: S[k] = content(p, G[k]); g = S[k]; c = g["c"][g["a"]], set(g["c"].values()); g["same"] = c == drawn[k]; drawn[k] = c      # (nothing to draw then)
        o += [(k, S[k]) for k in sorted(must, key=lambda k: min(p[i][1] for i in G[k]))]     # (from the top on: the beam follows)
        debt = max(0, debt + sum(not S[k]["same"] for k in must) - RATE) if out else 0
        assert {i for g in S if g for i in g["c"]} == set(p); out.append(o); frames.append(list(S))
    return out, frames


@functools.lru_cache(None)
def stream():
    """The steps for the CPC (bank 6): name -> bytes.  A step: bounces n, n x ball (+ 0x80: gone, + 0x40: where the one before is), 8 bytes to add
    to where free flight takes it, field by field; sprites n, n x (sprite | balls << 4), the ball that places it, places x << 4 | y, its own first; + 0x80: only another ball, the picture stays"""
    o = {k: bytearray() for k in ("bn", "bw", "sn", "sk", "sb", "sp")}; f = [bytearray() for _ in range(8)]; s = {i: list(v) for i, v in places()[2].items()}
    for n, (e, r) in enumerate(zip(places()[1], sprites()[0])):
        if n:
            for p in s.values(): p[0] += p[2]; p[1] += p[3]; p[3] += GRAV
        o["bn"].append(len(e)); done = None
        for i, v in sorted(e, key=lambda q: (q[1] or (), q[0])):
            if v is None: o["bw"].append(i | 0x80); s.pop(i); continue
            o["bw"].append(i | (0x40 if v == done else 0))
            if v != done:
                for k, q in enumerate((2, 0, 3, 1)): d = v[q] - s[i][q] & 65535; f[2 * k].append(d & 255); f[2 * k + 1].append(d >> 8)
            done = v; s[i] = list(v)
        o["sn"].append(len(r))
        for k, g in r:
            if g is None: o["sk"].append(k); continue
            a = g["c"][g["a"]]; c = [a] + sorted(set(g["c"].values()) - {a}); c = c[:1] if g["same"] else c; o["sk"].append(k | (8 if g["same"] else len(c)) << 4); o["sb"].append(8 * g["a"] + 2); o["sp"] += bytes(x << 4 | y for x, y in c)
    return dict(o, bf=b"".join(f))


def picture(g):
    """A sprite's 16 x 16 pens"""
    o = [[0] * 16 for _ in range(16)]; a = g["c"][g["a"]]
    for bx, by in [a] + sorted(set(g["c"].values()) - {a}):
        for y, r in enumerate(data()["ball"]):
            for x, v in enumerate(r):
                if v: o[by + y][bx + x] = BALL.index(v) + 1
    return o


def shown(n):
    """Step n -> for each sprite None or its x, y (mode 1's pixels), its content"""
    p = places()[0][n]; return [g and (p[g["a"]][0] - 4 - g["c"][g["a"]][0], p[g["a"]][1] + 1 - g["c"][g["a"]][1], g) for g in sprites()[1][n]]


def step(t): return None if t < T_FADE else max(0, min(t - T_FALL + 1, len(places()[0]) - 1))


def overlay(t):
    """-> {line: 320 colours} of the valley in frame t"""
    a = top(t); return {} if a is None else {y: [INKS[p] for p in lines()[y - a]] for y in range(a, 256)}


def fade(t): k = max(0, min(15, (t - T_FADE) // 2)); return [sum(((c >> b & 15) * k * 2 + 15) // 30 << b for b in (8, 4, 0)) for c in BALL]


def frame(t, last=None):
    """-> 256 lines of 320 colours: the valley and the balls (LAST: this step at most)"""
    o = [[0] * 320 for _ in range(256)]; ink = fade(t); n = step(t)
    for y, l in overlay(t).items(): o[y] = list(l)
    for q in reversed(shown(n) if n is not None else []):          # sprite 0 is the one in front
        if q:
            for y, r in enumerate(picture(q[2])):
                for x, v in enumerate(r):
                    if v and q[1] + y < 256: o[q[1] + y][q[0] + x] = ink[v - 1]
    return o


def main():
    g = lambda c: (c >> 4 & 15) << 8 | (c >> 8) << 4 | c & 15; z = [zxpack.encode(r) for r in rows()]; at = [sum(map(len, z[:i])) for i in range(ROWS)]
    (B / "val_r.bin").write_bytes(b"".join(z))
    (B / "val_t.inc").write_text("v_rows: defw " + ",".join(f"val_r + {a}" for a in at) + "\n")
    (B / "val_n.inc").write_text("".join(f"{a:9}equ   {b}\n" for a, b in dict(VAL_PAGE=PAGE, VAL_R0=T_R0, VAL_R1=T_R1, VAL_TOP=TOP, VAL_FST=FIRST, VAL_LOW=T_LOW, VAL_AT=AT, VAL_ROWS=ROWS, VAL_I1=g(INKS[1]), VAL_I2=g(INKS[2]), VAL_I3=g(INKS[3])).items()))
    t = stream(); at = 0x4000; n = len(t["bf"]) // 8; c = f"VAL_NB   equ   {n}\n"
    for k, b in t.items(): c += f"VB_{k.upper():6}equ   0x{at:04X}\n"; at += len(b)
    c += f"VB_REC   equ   0x{at:04X}\n"; at += 8 * n; assert at <= 0x8000; q = zxpack.encode(b"".join(t.values())); (B / "val_s.zx").write_bytes(q)
    h = places()[2]; (B / "val_b.bin").write_bytes(b"".join((h[i][k] - GRAV * (k == 3) & 65535).to_bytes(2, "little") for i in range(32) for k in (2, 0, 3, 1)))
    img = data()["ball"]; o = []; at = 0          # the ball, 1-3 = D, E, C, from HL = its corner
    for y, r in enumerate(img):
        for x, v in enumerate(r):
            if v:
                d = 16 * y + x - at; at += d; o.append(("" if not d else " inc l\n" if d == 1 else f" ld a,l\n add a,{d}\n ld l,a\n") + f" ld (hl),{'dec'[BALL.index(v)]}")
    (B / "val_d.inc").write_text("\n".join(o) + "\n ret\n"); w = lambda c: g(c).to_bytes(2, "little")
    (B / "val_f.bin").write_bytes(b"".join(w(sum(((c >> b & 15) * k * 2 + 15) // 30 << b for b in (8, 4, 0))) for k in range(16) for c in BALL))
    (B / "val_n.inc").open("a").write(c + f"VAL_ST   equ   {len(places()[0])}\nVAL_GR   equ   {GRAV}\nVAL_GO   equ   {T_GO}\nVAL_FAD  equ   {T_FADE}\nVAL_FAL  equ   {T_FALL}\n")
    print("  the balls:", len(places()[0]), "steps,", n, "bounces,", len(q), "bytes")
    print("  the valley's rows:", sum(map(len, z)), "bytes")


if __name__ == "__main__":
    sys.exit(main())
