#!/usr/bin/env python3
"""[hwlight]: screenshots of the light cubes (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against
tools/hwlight.py's model, every Amiga pixel of the 256 x 256 window and the border beside it: the shape the timeline gives, at most SLIP frames late, in
its colours, with the ball at the frame's own place.  A shot may be of the frame before, AceDL's of three before; the beam may cut one."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwlight as D  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, SLIP, DARK = 14, 1, 18752
TL, PATH = D.timeline(), D.balls(); LEFT = 64                       # the window begins 4 characters right of a normal picture
SPR = [[r[16 * y:16 * y + 16] for y in [*range(7), *range(5, -1, -1)]] for r in (D.sprites()[112 * k:112 * k + 112] for k in range(4))]


@functools.lru_cache(None)
def shape(i):
    """-> the 256 lines' colours, 128 a line"""
    _, f, s = TL[i]; pal = [0] + D.colours()[f]; o = [tuple(pal[c] for c in D.paint(l)) for l in s.xs]; o += [(0,) * 128] * (128 - len(o)); return o


@functools.lru_cache(256)
def frame(i, u):
    """shape i (-1: none yet) and the ball of frame u -> 256 lines of 256 colours"""
    o = [[c for c in (shape(i)[y >> 1] if i >= 0 else (0,) * 128) for _ in (0, 1)] for y in range(256)]; k = u - D.T_0
    if 0 <= k < len(PATH) and (PATH[k][2] >= 0 or k in D.clip()):
        x, y, n = PATH[k]; pic = SPR[n] if n >= 0 else [[p if c <= a < c + m else 0 for a, p in enumerate(l)] for (c, m), l in zip(D.clip()[k][1], SPR[D.clip()[k][0]])]
        for b, row in enumerate(pic):
            for a, p in enumerate(row):
                if p and 0 <= x - 6 + a < 256 and 0 <= y - 6 + b < 256: o[y - 6 + b][x - 6 + a] = D.INKS[p - 1]
    return [tuple(l) for l in o]


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; n = collections.Counter(); bad = cut = 0; late = collections.Counter(); lag = collections.Counter()
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and DARK + 4 <= t < D.T_0 + len(PATH) + 8: shots.append((m[1], t, fn))
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); ox += LEFT; d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1536, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1536]]]
        side = [[d[((oy + 2 * y) * w + x) * 3:][:3] for x in (ox - 12, ox + 524)] for y in range(256)]

        @functools.lru_cache(None)
        def same(c, k): return all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
        fits = {}; old = 3 if ace else 1; now = max([i for i in range(len(TL)) if TL[i][0] <= t], default=-1)
        for u in range(t, t - old - 1, -1):
            due = max([i for i in range(len(TL)) if TL[i][0] <= u], default=-1); before = max([i for i in range(len(TL)) if TL[i][0] <= u - SLIP], default=-1)
            for i in range(before, due + 1): fits[u, i] = [y for y in range(256) if not all(same(c, k) for c, k in set(zip(got[y], frame(i, u)[y])))]
        (u, i), off = min(fits.items(), key=lambda q: (len(q[1]), t - q[0][0]))
        if len(off) > 1:                         # cut by the beam: one frame's lines above, another's below
            for a in fits.values():
                for b in fits.values():
                    if a is not b and max(a, default=-1) <= min(b, default=256) + 1: off = []; cut += 1; break
                if not off: break
        off = off if len(off) > 1 else []        # (the beam within a line)
        edge = [y for y in range(256) if not all(same(c, 0) for c in side[y])]
        lag[t - u] += 1; late[now - i] += 1
        if off or edge: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}): {len(off)} lines differ, {off[:12]}; border {edge[:6]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; shown is the frame .. before {dict(lag)}, shapes behind {dict(late)}"); ok = shots and not bad
    print("[hwlight]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
