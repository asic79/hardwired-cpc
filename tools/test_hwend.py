#!/usr/bin/env python3
"""[hwend]: screenshots of the end credits (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against tools/hwend.py's model, every
Amiga pixel: pictures and their fades, every line of a text on its way, THE END, HARDWIRED, black, the closing picture.  Nothing may be late: a shot may be of the frame before,
AceDL's of three before; the beam may cut one."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwend as E  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR = 14; FROM = E.G.END + 10
D = E.data(); PIC = {p["name"]: p for p in D["pics"]}; START = [p["start"] - 4303 for p in D["pages"]]; TEXT = [E.text(n) for n in range(len(START))]
sub = lambda c, l: max(0, c - l); low = min; high = max


def inks(pal, rule, lv):
    """12-bit colours, changed by rule with a level each for red, green, blue -> RGB"""
    return tuple(bytes(17 * rule(c >> s & 15, l) for s, l in zip((8, 4, 0), lv)) for c in list(pal) + [0] * (16 - len(pal)))


def turns(order, steps, first, by):
    """the three levels after so many steps, one of them a frame"""
    lv = [first] * 3
    for k in range(steps): lv[order[k % 3]] += by
    return lv


def state(t):
    """-> what frame t shows: (picture, inks, text's inks, old text, new text, step)"""
    none = inks([], low, [0] * 3)
    if t >= E.T_LAST: return "last", inks(E.last()["pal"], low, [min(15, (t - E.T_LAST) // E.SLOW + 1)] * 3), None, 0, 0, 0
    if t < E.FIRST or t >= E.T_HWO + 44: return None, none, none, 0, 0, 0
    if t < E.OFF:
        n = max((k for k, s in enumerate(START) if k and s <= t), default=0); k = t - START[n] if n else 99
        if not n: return None, none, inks([0] + D["inks"], low, [min(15, t - E.FIRST + 1)] * 3), 0, 0, 0
        new = k >= 15; name = D["pages"][n if new else n - 1]["name"]; q = PIC.get(name); return name if q else None, inks(q["pal"] if q else [], low if new else sub, [min(15, k - 15) if new else k + 1] * 3), inks([0] + D["inks"], low, [15] * 3), n - 1, n, min(k, E.STEPS + 1)
    if t < E.T_END - 2: k = min(15, t - E.OFF + 1); n = len(START) - 1; name = D["pages"][n]["name"]; return name, inks(PIC[name]["pal"], sub, [k] * 3), inks([0] + D["inks"], sub, [k] * 3), n, n, 0
    if t < E.T_HW - 2:
        a = turns((0, 2, 1), max(0, min(45, t - E.T_END + 1)), 15, -1) if t < E.T_ENDO else [min(15, t - E.T_ENDO + 1)] * 3; return "theend", inks(PIC["theend"]["pal"], high if t < E.T_ENDO else sub, a), None, 0, 0, 0
    a = turns((1, 0, 2), max(0, min(45, t - E.T_HW + 1)), 15, -1) if t < E.T_HWO else turns((2, 1, 0), t - E.T_HWO + 1, 0, 1); return "hardwired", inks(E.hw_pal(), high if t < E.T_HWO else sub, a), None, 0, 0, 0


@functools.lru_cache(None)
def pens(name):
    """a picture as the screen's 256 lines of 160 pens"""
    o = [[0] * 160 for _ in range(256)]
    if name == "hardwired":
        s = bytes.fromhex(E.hardwired()["screen"]); dec = {E.L.colour(p) & 0xAA: p for p in range(16)}
        for y in range(E.HW_Y, 216): l = s[((y - E.HW_Y) >> 3) * 80 + (y - E.HW_Y & 7) * 0x800:][:80]; o[y] = [dec[v] for b in l for v in (b & 0xAA, (b & 0x55) << 1)]
    elif name:
        p = PIC[name]
        for y, l in enumerate(p["pens"]): o[p["y"] + y][p["x"] // 2:p["x"] // 2 + len(l)] = [int(c, 16) for c in l]
    return o


@functools.lru_cache(64)
def frame(name, up, down, old, new, k):
    if name == "last":
        q = E.last(); out = [[up[0]] * 320 for _ in range(256)]
        for y, l in enumerate(q["pens"]): out[q["y"] + y][q["x"]:q["x"] + len(l)] = [up[int(c)] for c in l]
        return out
    out = [[up[p] for p in l for _ in (0, 1)] for l in pens(name)]
    if down is None: return out
    for y in range(130, 256): out[y] = [down[0]] * 320
    way = E.way(k if k <= E.STEPS else 0)
    for i, (n, dx, isnew) in enumerate(way):
        if n is not None:
            l = TEXT[new if isnew or k > E.STEPS else old][n]; r = [0] * 320
            for x, p in enumerate(l):
                if 0 <= 32 + x + dx < 320: r[32 + x + dx] = p
            out[E.TOP + i] = [down[p] for p in r]
    return out


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; n = collections.Counter(); bad = cut = 0; late = collections.Counter()
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and t >= FROM: shots.append((m[1], t, fn))
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]

        @functools.lru_cache(None)
        def same(a, b): return all(abs(x - y) <= tol for x, y in zip(a, b))
        fits = {}
        for u in range(t, t - (3 if ace else 1) - 1, -1):
            k = state(u)
            if k not in fits: fits[k] = [y for y in range(256) if not all(same(a, b) for a, b in set(zip(got[y], frame(*k)[y])))]
        k, off = min(fits.items(), key=lambda q: len(q[1])); late[list(fits).index(k)] += 1
        if len(off) > 1 and any(a is not b and max(a, default=-1) <= min(b, default=256) + 1 for a in fits.values() for b in fits.values()): off = []; cut += 1
        if len(off) > 1: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}, {k[0]}, texts {k[3:]}): {len(off)} lines differ, {off[:12]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; states behind {dict(late)}"); ok = shots and not bad
    print("[hwend]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
