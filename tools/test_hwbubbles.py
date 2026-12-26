#!/usr/bin/env python3
"""[hwbubblesd]: screenshots of the bubbles (hw_probe.py / acerun.py, TAG b / aceb =
build/hwc.xpr, t / ace = the whole cart) against tools/hwbubbles.py's model, every pixel
of the 256 lines.  Searched for each: the frames its sprites (exact, or halfway between
two exact ones), its small balls, its text and its fade are of; the offsets are printed.
Where two sprites overlap either may be in front; a ball that is missing or still
has its old picture (many new ones in a frame) is counted: in 1 shot of 40, at most 3 of the 16.
The small balls' second frame may be cut once by the beam: old places above it, new ones below; it can also meet a ball just being moved: then one line
of it, in the upper part (TOP: the interrupt is through by then), is neither; counted, in 1 shot of 25 at most.
Line 216 has no sprites: they are switched off before the rule (u_bot).  AceDL's screenshots may be cut once by its beam, as in test_hwspline.py."""
import collections
import functools
import glob
import multiprocessing
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwbubbles as U  # noqa: E402
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB, mode1  # noqa: E402

BG, LATE, TOP = 0x104, 8, 70


@functools.lru_cache(None)
def wide(ink):
    """-> a mode 1 byte's 8 pixels of 640, for each byte"""
    return [b"".join(q[i:i + 3] * 2 for i in range(0, 12, 3)) for v in range(256) for q in (mode1((v,), ink),)]


# bounded: the frames come in order, and all of them kept took every byte of a 16 GB machine
shown = functools.lru_cache(400)(U.shown)


def letters(t):
    """-> which text, how many of its letters"""
    return next(((i, min(20, (t - a) // 2 + 1)) for i, (a, e) in enumerate(U.TEXTS) if a <= t < e), None)


@functools.lru_cache(200)
def ground(t, at, band, second, txt, lev):
    """-> lines 4-216, 640 pixels each: the small balls of frame t (second: the picture's second frame, the dots moved), the text of frame txt."""
    ink, tink = wide((BG, *(U.ink(c, lev) for c in U.INKS))), wide((BG, *U.TINKS)); a, b = shown(t, at, band, False, second, (at - 2, band)), shown(txt, txt); r = {y: RGB[BG] * 640 for y in range(4, 217)}
    text = letters(txt)
    for y in range(8, 208):
        r[y] = b"".join([tink[v] for v in b[y - 8]] if 94 <= y < 109 and text else [ink[v] for v in a[y - 8]])
    return r


@functools.lru_cache(100)
def sprites(s, half):
    if not half:
        return list(U.near(s).values()) if s > U.TAKE else []
    a, b = (U.near(q) if q > U.TAKE else {} for q in (s - 1, s + 1))
    return U.between(a, b, s + 1)


def look(job):
    kind, t, fn = job; im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; tol = 14 if ace else 0
    got = [d[((oy + 2 * y) * w + ox) * 3:][:1920] for y in range(256)]; pics = U.data()[5]; inks = U.data()[6]
    same = lambda g, r: g == r or bool(tol) and max(abs(p - q) for p, q in zip(g, r)) <= tol
    if any(not same(got[y], RGB[0xFFF if y in (3, 217) else 0] * 640) for y in range(256) if not 4 <= y < 217):
        return kind, t, "a rule or what is outside them", None, 0, 0
    if any(not same(d[((oy + 2 * y) * w + ox) * 3 - 60:][:3], RGB[BG]) for y in range(5, 216)):
        return kind, t, "the border", None, 0, 0
    near = lambda k: sorted(range(-k, k + 1), key=abs); worst = (999, None); first, last = {}, {}
    for lev in sorted({U.level(t + q) for q in near(3)}, reverse=True):
        pal = [RGB[U.ink(c, lev)] for c in inks]; have = got
        if ace:                           # its colours -> the nearest there can be
            know = {*pal, *(RGB[c] for c in (BG, *U.TINKS, *(U.ink(c, lev) for c in U.INKS)))}
            to = lambda c: next((q for q in sorted(know, key=lambda q: sum(abs(a - b) for a, b in zip(q, c))) if same(c, q)), c)
            tab = {c: to(c) for c in {g[x:x + 3] for g in got for x in range(0, 1920, 3)}}; have = [b"".join(tab[g[x:x + 3]] for x in range(0, 1920, 3)) for g in got]
        # the grounds by how many lines are right even without sprites, the sprites by their own pixels
        texts = list({letters(t + q): t + q for q in near(LATE)}.values()); off = lambda r, ys: sum(have[y] != r[y] for y in ys)
        txt = sorted(texts, key=lambda q: off(ground(t, t, True, False, q, lev), range(94, 109)))[:2]
        gr = sorted(((t + q, t + q + k, b, z) for q in near(LATE) for k in near(3) for z in (False, True) for b in {U.banded(t + q + v) for v in (-2, 0, 2)}), key=lambda v: off(ground(*v, txt[0], lev), range(4, 217)))
        if not ace: gr = list({tuple(ground(*v, txt[0], lev).values()): v for v in reversed(gr)}.values())[::-1][:6]    # each look once: its first
        sp = []
        for q in near(5):
            for half in (0, 1):
                cover = collections.defaultdict(dict); gone = wrong = 0
                balls = sprites(t + q, half)
                for x, y, p in balls:
                    c = []
                    for v in (p, p ^ 1, *(range(p // 2 * 2 - 1, -1, -1) if ace else ())):  # the other picture of the same size may be there; (AceDL) a larger one: the one before, the beam was faster
                        px = [(y + r, x + 2 * i + k, pal[v]) for r, row in enumerate(pics[v]) for i, v in enumerate(row) if v for k in (0, 1) if 4 <= y + r < 216 and 0 <= x + 2 * i + k < 640]
                        c.append((sum(have[a][3 * b:3 * b + 3] != v for a, b, v in px if a > 4), px))
                    e, px = min(c[:2], key=lambda v: v[0])
                    if e and (old := next((v for v in c[2:] if not v[0]), None)):
                        (e, px), gone = old, gone + 1
                    wrong += e
                    if not ace and e > .6 * len(px) and sum(abs(x - u) < 32 and abs(y - v) < 16 for u, v, _ in balls) == 1:
                        gone += 1         # not there, or still the picture before: its square is not looked at
                        for a in range(max(4, y), min(216, y + 16)):
                            for b in range(max(0, x), min(640, x + 32)):
                                cover[a].setdefault(b, []).append(None)
                        continue
                    for a, b, v in px if not e else c[0][1] + c[1][1]:   # (partly hidden: either picture)
                        cover[a].setdefault(b, []).append(v)
                        if a == 4:        # just being switched on
                            cover[a][b].append(RGB[BG])
                sp.append((wrong, abs(q), q, half, gone, cover))
        grounds = {}                      # (one of each look)
        for sm in gr:
            for tx in txt:
                r = ground(*sm, tx, lev); grounds.setdefault(tuple(r.values()), (sm, tx, r, {y for y in r if have[y] != r[y]}))
                old, new = (ground(*sm[:3], z, tx, lev) for z in (False, True))      # the dots move while the beam is here: above it not yet
                for c in [] if ace else [y + 1 for y in r if old[y] != new[y]][:-1]:
                    r = {y: (old if y < c else new)[y] for y in r}; grounds.setdefault(tuple(r.values()), (sm, tx, r, {y for y in r if have[y] != r[y]}))
        for _, _, q, half, gone, cover in sorted(sp, key=lambda v: v[:4])[:None if ace else 4]:
            know = {}

            def right(y, line):           # line y with these sprites over it
                if (y, line) not in know:
                    g = bytearray(have[y])
                    for x, v in cover[y].items():
                        if None in v or have[y][3 * x:3 * x + 3] in v:
                            g[3 * x:3 * x + 3] = line[3 * x:3 * x + 3]
                    know[y, line] = g == line
                return know[y, line]

            for sm, tx, r, off_ in grounds.values():
                bad = sorted([y for y in off_ if y not in cover] + [y for y in cover if not right(y, r[y])]); k = (q, half, sm[0] - t)
                if not bad:
                    return kind, t, None, k, gone, 0
                worst = min(worst, (len(bad), (*k, bad[:6])), key=lambda v: v[0]); k += (*sm, tx, lev)
                first[k], last[k] = bad[0], bad[-1]
    if ace and first and max(first.values()) >= min(last.values()):  # (the line it cuts is part of both)
        return kind, t, None, max(first, key=first.get)[:3], 0, 1
    if ace and first and min(last.values()) - max(first.values()) <= 3 and min(last.values()) < TOP:      # (both: the cut and the balls being moved)
        return kind, t, None, max(first, key=first.get)[:3], 0, 2
    if not ace and worst[0] == 1 and worst[1][3][0] < TOP:
        return kind, t, None, worst[1][:3], 0, 2
    more = f"; above {max(first.values())}, below {min(last.values())}" if ace else ""
    return kind, t, f"{worst[0]} of 213 lines off, nearest {worst[1]}{more}", None, 0, 0


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and U.START <= t < U.END - 1:
                shots.append((m[1], t, fn))
    with multiprocessing.Pool(2) as pool:
        R = pool.map(look, sorted(shots), 1)
    bad = [r for r in R if r[2]]; ok = [r for r in R if not r[2]]
    for r in bad[:12]:
        print(f"  {r[0]} frame {r[1]}: {r[2]}")
    n = collections.Counter(r[0] for r in R); s = collections.Counter(r[3][0] for r in ok); b = collections.Counter(r[3][2] for r in ok)
    print(f"  {dict(n)} frames, {len(bad)} wrong; {sum(r[5] == 1 for r in ok)} of AceDL's cut by the beam, {sum(r[5] == 2 for r in ok)} with a ball's line met by it; {sum(r[4] for r in ok)} balls missing or with an old picture, in {sum(r[4] > 0 for r in ok)}; sprites ahead by {dict(sorted(s.items()))}, small balls by {dict(sorted(b.items()))}")
    good = n and not bad and sum(r[5] == 2 for r in ok) <= 1 + len(ok) // 25 and sum(r[4] > 0 for r in ok) <= 1 + len(ok) // 40 and max(r[4] for r in ok) <= 3
    print("[hwbubblesd] VERIFIED" if good else "[hwbubblesd] DIVERGED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
