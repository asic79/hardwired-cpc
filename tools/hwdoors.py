"""The doors behind the flyby (Amiga 28256 on), a pixel of mode 0 (2 of the Amiga's) every 2 frames: ready-made code for tools/hwship.py and src/hw/ship.asm.

Buffer 0 always holds the picture moved by 4 q pixels, buffer 1 by 4 q + 2: so each only ever moves by a byte, and what has to be written is the same in every
step: the bytes that differ from their neighbour.  They are written by code made here, a piece for every column of bytes, from the middle outwards; a step begins
at the light and ends (a RET put there) where the column has left the screen.  HL walks down a column, a bit of H at a time through the 8 lines, + BC = 80 to the
next row.  IXL: q.  D, E, A: values, reloaded where that pays.
What the picture loses for it: five shades that hardly differ from another (NEAR)."""
import collections
import functools

D_L, D_R = 37, 43                                        # byte columns: the left half's end, the right half's start
STEPS = 74                                               # so many steps of 2 pixels until nothing is left
LEFT, RIGHT = tuple(range(D_L, -1, -1)), tuple(range(D_R - 1, 80))      # (the last of each: only for buffer 1's first step)


NEAR = {0x324: 0x223, 0x112: 0x223, 0x346: 0x335, 0x659: 0x558, 0x657: 0x558}
ALONE = 6; WHERE = (0, 60, 130, 256),                     # the rings at the lower left


def simpler(pens, pal, light):
    """the picture as it is used: NEAR, and nothing buffer 1 could not take over from the closed doors (a pixel pattern that repeats itself)"""
    at = {c: k for k, c in reversed(list(enumerate(pal)))}; o = [[at[NEAR.get(pal[c], pal[c])] for c in l] for l in pens]
    rgb = lambda c: (pal[c] >> 8 & 15, pal[c] >> 4 & 15, pal[c] & 15); far = lambda a, b: sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b)))
    for y, l in enumerate(o):                            # in WHERE a single pixel close to the one beside it in colour: the same
        for x in range(1, 159):
            if not any(a <= x < b and c <= y < d for a, b, c, d in WHERE): continue
            if l[x - 1] != l[x] != l[x + 1]:
                v = min((l[x - 1], l[x + 1]), key=lambda c: far(c, l[x]))
                if far(v, l[x]) <= ALONE: l[x] = v
    for l in o:
        l[159] = l[158]                                  # (a dark rim in the original's last column)
        for left in (1, 0):
            for j in (sorted(LEFT)[1:] if left else sorted(RIGHT, reverse=True)[1:]):
                f = lambda k, p=1: content(l, p, left, k, light)
                if f(j) == f(j - 1 if left else j + 1) and f(j) != f(j, 0): x = 2 * j + (1 if left else -1); l[x] = l[x + 1] = l[x - 1]
    return o


def moved(pens, n, light):
    """the picture with both halves N pixels (of mode 0) from their place"""
    def px(l, x):
        if x + n < 2 * D_L + n % 2: return l[min(x + n, 2 * D_L - 1)]     # (n odd, buffer 1: a pixel more on each side, behind the edges: content())
        return l[max(x - n, 2 * D_R)] if x - n >= 2 * D_R - n % 2 else light
    return [[px(l, x) for x in range(160)] for l in pens]


def content(l, phase, left, j, light):
    """byte j of a half's line as this buffer holds it (its place when q = 0), as two pens"""
    def px(x):
        if x == 2 * D_L and phase and left: return l[x - 1]                  # half a byte that the edges' sprites always hide: whatever is cheapest
        if x == 2 * D_R - 1 and phase and not left: return l[x + 1]
        return (l[x] if x < 2 * D_L else light) if left else (l[x] if x >= 2 * D_R else light)
    x = 2 * j + (phase if left else -phase); return px(min(159, max(0, x))), px(min(159, max(0, x + 1)))


@functools.lru_cache(None)
def walk(lines, start, end):
    """the shortest way through these lines -> (bits changed, the lines in their order)"""
    if len(lines) == 1: return (bin(start ^ lines[0]).count("1"), lines) if lines[0] == end else (99, ())
    best = (99, ())
    if end not in lines: return best
    for v in lines:
        if v == end: continue
        n, w = walk(tuple(x for x in lines if x != v), v, end); n += bin(start ^ v).count("1")
        if n < best[0]: best = n, (v,) + w
    return best


def way(rows):
    """rows: [(row, lines)] -> their order in every row, the fewest bits changed in all; the first line is free"""
    st = {None: (0, ())}
    for _, ls in rows:
        new = {}
        for s, (c, w) in st.items():
            for e in ls:
                n, o = min((walk(ls, v, e) for v in ls), key=lambda q: q[0]) if s is None else walk(ls, s, e)
                if n < 99 and (e not in new or c + n < new[e][0]): new[e] = c + n, w + (o,)
        st = new
    return min(st.values(), key=lambda q: q[0])[1]


def column(todo, sign, j, bases, regs):
    """todo: {line: value}.  -> code, NOPs.  bases: where rows 0-24 and 25-31 begin; regs: what D and E hold (changed)"""
    c = bytearray(); n = 0
    if not todo: return b"", 0
    cnt = collections.Counter(todo.values()); cnt.pop(0, None)
    for v, k in cnt.most_common(2):
        if v not in regs.values() and k > 3:
            r = min(regs, key=lambda r: cnt.get(regs[r], 0))
            if k - cnt.get(regs[r], 0) > 2: regs[r] = v; c += bytes([0x16 if r == "D" else 0x1E, v]); n += 2
    rest = [(v, k) for v, k in cnt.most_common() if v not in regs.values()]; acc = rest[0][0] if rest and rest[0][1] > 2 * sum(1 for p in (0, 1) if any((y >= 200) == p for y in todo)) else None
    for part in (0, 1):
        rows = collections.defaultdict(list)
        for y in todo:
            if (y >= 200) == part: rows[(y >> 3) - 25 * part].append(y & 7)
        rows = [(r, tuple(sorted(l))) for r, l in sorted(rows.items())]
        if not rows: continue
        order = way(rows); base = bases[part]; first = rows[0][0]
        while (base + 80 * first & 255) + 79 > 255: first -= 1          # (the low byte alone is reckoned)
        s = order[0][0]; a = base + 80 * first + j
        c += bytes([0x3E, a & 255, 0xDD, 0x95 if sign < 0 else 0x85, 0x6F, 0x26, (a >> 8) + 8 * s]); n += 7
        if acc is not None and any(todo[200 * part + 8 * r + y] == acc for r, l in rows for y in l): c += bytes([0x3E, acc]); n += 2
        at = first
        for (r, _), o in zip(rows, order):
            c += b"\x09" * (r - at); n += 3 * (r - at); at = r
            for y in o:
                for b in range(3):
                    if (y ^ s) >> b & 1: c += bytes([0xCB, (0xC4 if y >> b & 1 else 0x84) + 8 * (b + 3)]); n += 2
                s = y; v = todo[200 * part + 8 * r + y]
                if v == regs["D"]: c.append(0x72); n += 2
                elif v == regs["E"]: c.append(0x73); n += 2
                elif v == acc: c.append(0x77); n += 2
                elif v == 0: c.append(0x70); n += 2
                else: c += bytes([0x36, v]); n += 3
    return bytes(c), n


def program(pens, phase, light, colour, cut=None):
    """-> {(left, j): (code, NOPs)} in the order they run, for buffer PHASE; from the right column CUT on another piece"""
    byte = lambda p: colour(p[0]) & 0xAA | colour(p[1]) & 0x55; bases = ((0x4000, 0x0230) if phase else (0xC000, 0x0000)); o = {}; regs = dict(D=None, E=None)
    for left, cols in ((1, LEFT), (0, RIGHT)):
        regs.update(D=None, E=None)
        for j in cols:
            if not left and j == cut: regs.update(D=None, E=None)
            todo = {}
            for y, l in enumerate(pens):
                a, b = byte(content(l, phase, left, j, light)), byte(content(l, phase, left, j - 1 if left else j + 1, light) if 0 < j < 79 else content(l, 0, left, j, light))
                if a != b: todo[y] = a
            o[left, j] = column(todo, -1 if left else 1, j, bases, regs)
    return o


def cost(prog, q): return sum(n for (left, j), (_, n) in prog.items() if (j >= q if left else j < 80 - q))


PLACE = ((0xC6, 0x4000, 0xC5, 0x6000, 0x8000), (0xC1, 0xC000, 0xC1, 0xA200, 0xB100))      # buffer 0's code, buffer 1's: bank, address; the second piece's, its end
RETURN = b"\xC9"


def build(pens, light, colour):
    """-> for both buffers: its two pieces, the first right column of the second, where the left and the right half begin, where they end at every q"""
    o = []
    for phase, (_, a1, _, a2, end) in enumerate(PLACE):
        prog = program(pens, phase, light, colour); n = sum(len(c) for (l, _), (c, _) in prog.items() if l) + 2
        for cut in RIGHT:
            if n + len(prog[0, cut][0]) > 0x3900: break
            n += len(prog[0, cut][0])
        prog = program(pens, phase, light, colour, cut); one = b""; at = {}
        for j in LEFT: at[1, j] = a1 + len(one); one += prog[1, j][0]
        one += RETURN; right = a1 + len(one)
        for j in RIGHT[:RIGHT.index(cut)]: at[0, j] = a1 + len(one); one += prog[0, j][0]
        one += RETURN; two = b""
        for j in RIGHT[RIGHT.index(cut):]: at[0, j] = a2 + len(two); two += prog[0, j][0]
        last = a1 + right - a1 - 1, a2 + len(two); two += RETURN; assert len(one) <= 0x4000 and a2 + len(two) <= end, (len(one), len(two))
        o.append(dict(code=(one, two), cut=cut, right=right, ends=([at.get((1, q - 1), last[0]) for q in range(D_L + 1)], [at.get((0, 80 - q), last[1]) for q in range(D_L + 1)]), cost=[cost(prog, q) for q in range(D_L + 1)]))
    return o


LONGEST = 24                                             # bytes a phrase has at most: the chain of LDIs in ship.asm (p_c)


def phrases(parts):
    """parts: bytes -> (the dictionary for the Z80: three tables of 256: where in the chain, the phrase's address low, high (at 0xA200 + 768); the phrases), the parts
    as numbers of phrases.  Code repeats itself in short pieces: a third longer than zxpack.py's, but undone in 1 NOP a bit instead of 4.  The last number: the end"""
    text = [bytes([v]) for v in range(256)]; seq = [list(p) for p in parts]
    while len({t for s in seq for t in s}) < 255:
        n = collections.Counter()
        for s in seq:
            last = None
            for q in zip(s, s[1:]):
                if q == last: last = None; continue
                last = q
                if len(text[q[0]]) + len(text[q[1]]) <= LONGEST: n[q] += 1
        (a, b), _ = min(n.items(), key=lambda q: (-q[1], q[0])); text.append(text[a] + text[b])
        for i, s in enumerate(seq):
            o = []; j = 0
            while j < len(s):
                if s[j:j + 2] == [a, b]: o.append(len(text) - 1); j += 2
                else: o.append(s[j]); j += 1
            seq[i] = o
    used = sorted({t for s in seq for t in s}); num = {t: k for k, t in enumerate(used)}; tab = [bytearray(256) for _ in range(3)]; body = b""
    for t, k in num.items():
        z = text[t]; at = 0xA200 + 768 + (body.find(z) if z in body else len(body)); body += b"" if z in body else z
        tab[0][k] = 2 * (LONGEST - len(z)); tab[1][k] = at & 255; tab[2][k] = at >> 8
    tab[0][255] = 2 * LONGEST + 3; return b"".join(tab) + body, [bytes(num[t] for t in s) for s in seq]
