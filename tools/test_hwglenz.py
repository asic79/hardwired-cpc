#!/usr/bin/env python3
"""[hwglenzd]: screenshots of the glenz vectors (hw_probe.py / acerun.py, TAG b /
aceb = build/hwc.xpr, t / ace = the whole cart) = the titles with their fades, the
empty field, or one of the very pictures tools/hwglenz.py's model has for the frames
around that one (how long a picture takes is the machine's matter: how far behind
the original it is shown is printed, and may be 4 frames).  All 320 x 256 pixels and
the border left of every line; nothing half drawn may show.  AceDL's screenshots
may be cut once by its beam, as in test_hwspline.py."""
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwglenz as G  # noqa: E402
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB, mode1  # noqa: E402

LATE = 4                                  # frames a picture may be behind (or ahead)
END = G.OBJ + G.N + 14
TITLES = G.titles(); SPRING = G.spring()
DEC = {G.BITS[p] | G.BITS[q] >> 1: (p, q) for p in range(16) for q in range(16)}


def frame(field, ink, mode):
    row = [RGB[0] + RGB[0xFFF] * 320 if y in (3, 217) else bytes(963) for y in range(256)]
    row[4:217] = [RGB[0x104] * 321] * 213
    for y in range(200):
        r = field[80 * y:80 * y + 80]
        if any(r):
            row[y + 8] = RGB[0x104] + (mode1(r, ink) if mode else b"".join(RGB[ink[p]] * 2 for v in r for p in DEC[v]))
    return row


@functools.lru_cache(None)
def title(k, c):
    y, d = TITLES[k]
    return frame((bytes(80 * y) + d).ljust(16000, b"\0"), [0x104, c, 0, 0], 1)


@functools.lru_cache(None)
def obj(n):
    c = G.corners(n, *SPRING[n])
    return frame(G.screen(G.picture(c, G.edges(c))[0]), G.INKS, 0)


EMPTY = frame(bytes(16000), [], 1)


def may(t):
    """-> [(how late, picture)]: what may be seen in frame t."""
    k, i = divmod(t - G.T0, G.STEP)
    if 0 <= k < 4:
        return [(0, title(k, G.FADE[i]))]
    n = t - G.OBJ; out = [(d, obj(n - d)) for d in sorted(range(-LATE, LATE + 1), key=abs) if 0 <= n - d < G.N]
    return out + ([(0, EMPTY)] if n < LATE or t >= G.OBJ + G.N else [])


def main():
    N = intro(); shots = []
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/(b|t|ace|aceb)_(\d+)\.png$", fn):
            t = int(m[2]) - (2 if m[1] in ("b", "aceb") else N)
            if G.T0 + 2 <= t < 4470:       # (then: test_hwelastic.py's)
                shots.append((t, m[1], fn))
    bad, cut, n, lag, late, seen = 0, 0, {}, {}, {}, {}
    for t, kind, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = 64, 12 if ace else 8
        d, w = im.tobytes(), im.size[0]; got = []; tol = 14 if ace else 0
        for y in range(256):
            a = ((oy + 2 * y) * w + ox) * 3
            got.append(d[a - 60:a - 57] + b"".join(d[a + 6 * x:a + 6 * x + 3] for x in range(320)))
        same = lambda g, r: g == r or tol and max(abs(p - q) for p, q in zip(g, r)) <= tol
        n[kind] = n.get(kind, 0) + 1; best, hit = (999, []), None
        cand = [(q, e, p) for q in (-1, -2, 0) for e, p in may(t + q)]
        for q, e, p in cand:
            off = [y for y in range(256) if not same(got[y], p[y])]
            best = min(best, (len(off), off))
            if not off:
                hit = q, e, p
                break
        if not hit and ace:                # one picture above, another below
            for q, e, p in cand:
                new = next((y for y in range(256) if not same(got[y], p[y])), 256)
                if new and any(all(same(got[y], r[y]) for y in range(new, 256)) for _, _, r in cand):
                    hit = q, e, p; cut += 1
                    break
        if not hit:
            bad += 1; print(f"  {kind} frame {t}: {best[0]} of 256 lines off: {best[1][:12]}")
        elif G.OBJ <= t < G.OBJ + G.N and hit[2] is not EMPTY:
            late[hit[0] + 1 - hit[1]] = late.get(hit[0] + 1 - hit[1], 0) + 1; seen.setdefault(kind, {})[t] = id(hit[2])
        else:
            lag[hit[0]] = lag.get(hit[0], 0) + 1
    # how many frames a picture stays, from runs of consecutive screenshots
    f = s = 0
    for k, v in seen.items():
        for t in v:
            if t + 1 in v:
                f += 1; s += v[t] != v[t + 1]
    print(f"  {n} frames, {bad} not pixel-exact; {cut} of AceDL's cut by the beam; titles' offsets {lag}; the object is ahead of the original by {dict(sorted(late.items()))} frames; {f / max(s, 1):.2f} frames a picture ({s} changes)")
    ok = n and not bad
    print("[hwglenzd] VERIFIED" if ok else "[hwglenzd] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
