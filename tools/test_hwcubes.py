#!/usr/bin/env python3
"""[hwcubes]: screenshots of the glass cubes (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against
tools/hwcubes.py's model, every pixel of lines 0-255 and the border beside them: the shape the timeline gives, at most SLIP frames late, at the
frame's own place.  A shot may be of the frame before, AceDL's of three before; the beam may cut one."""
import collections
import functools
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwcubes as D  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR, SLIP, FLOOR, GREEN = 14, 1, 121, 121
UP, LOW, BLUE = (0x152, 0x263, 0x374, 0x485, 0x596), (0x254, 0x365, 0x476, 0x587, 0x698), 0x105
TL, MOVES = D.timeline(), D.moves()


@functools.lru_cache(None)
def shape(i): _, _, o, x = TL[i][2]; return [D.paint(l, x, y) for y, l in enumerate(o)]


@functools.lru_cache(256)
def frame(i, u):
    """shape i (-1: none yet) at frame u's place -> 256 lines of 160 colours"""
    s = shape(i) if i >= 0 else []; top, low, seam = MOVES[u - D.T_0] if 0 <= u - D.T_0 < len(MOVES) else (0, 0, 0); o = []
    for y in range(256):
        bg = BLUE if y >= FLOOR else 0; k = y - (low if seam and y >= seam else top) >> 1; pal = LOW if y >= GREEN else UP
        o.append(tuple(pal[c] if c >= 0 else bg for c in s[k]) if 0 <= k < len(s) else (bg,) * 160)
    return o


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; n = collections.Counter(); bad = cut = 0; late = collections.Counter(); lag = collections.Counter()
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and D.T_0 - 130 <= t < D.T_END: shots.append((m[1], t, fn))
    for kind, t, fn in sorted(shots, key=lambda q: q[1]):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0
        got = [[a[i:i + 3] for i in range(0, 1920, 12)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox + 2) * 3:][:1920]]]
        side = [[d[((oy + 2 * y) * w + x) * 3:][:3] for x in (ox - 12, ox + 648)] for y in range(256)]

        @functools.lru_cache(None)
        def same(c, k): return all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
        fits = {}; now = max([i for i in range(len(TL)) if TL[i][0] <= t], default=-1); old = 3 if ace else 1
        for u in range(t, t - old - 1, -1):
            due = max([i for i in range(len(TL)) if TL[i][0] <= u], default=-1); before = max([i for i in range(len(TL)) if TL[i][0] <= u - SLIP], default=-1)
            for i in range(before, due + 1): fits[u, i] = [y for y in range(256) if not all(same(c, k) for c, k in set(zip(got[y], frame(i, u)[y])))]
        (u, i), off = min(fits.items(), key=lambda q: (len(q[1]), t - q[0][0]))
        if len(off) > 1:                         # cut by the beam: one frame's lines above, another's below
            for a in fits.values():
                for b in fits.values():
                    y = min((y for y in b), default=256); e = max((y for y in a), default=-1)
                    if e <= y + 1 and a is not b: off = []; cut += 1; break
                if not off: break
        off = off if len(off) > 1 else []        # (the beam within a line)
        edge = [y for y in range(256) if not all(same(c, BLUE if y >= FLOOR else 0) for c in side[y]) and y not in (FLOOR - 1, FLOOR)]
        lag[t - u] += 1; late[now - i] += 1
        if off or edge: bad += 1; print(f"  {pathlib.Path(fn).name} (frame {t}): {len(off)} lines differ, {off[:12]}; border {edge[:6]}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} cut by the beam; shown is the frame .. before {dict(lag)}, shapes behind {dict(late)}"); ok = shots and not bad
    print("[hwcubes]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
