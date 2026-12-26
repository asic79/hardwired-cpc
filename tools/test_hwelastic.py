#!/usr/bin/env python3
"""[hwelasticd]: screenshots of the elastic vector spline (hw_probe.py / acerun.py,
TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) against tools/hwelastic.py's
model.  Lines 4-207, on two screens: the very picture of one of the frames around that
one (how long a picture takes is the machine's matter; how late it is is printed).  The
other lines are there once: 208-215 may be of a picture before.  The
text: as it was a few frames around.  Nothing else may show.  AceDL's screenshots may be
cut once by its beam, as in test_hwspline.py."""
import collections
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwelastic as E  # noqa: E402
from hwbobs import Bobs  # noqa: E402
from hwbubbles import TAKE  # noqa: E402  (the bubbles go on from there)
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB, mode1  # noqa: E402

FROM, LATE = 4470, 9                      # (before that: test_hwglenz.py's)
F0, P, TEXT = E.load()
GREY = [0, 0x777, 0xAAA, 0xFFF]


@functools.lru_cache(None)
def lines(t):
    """The 256 lines of the picture for frame t, the text's without it."""
    if E.START <= t < E.END:
        r = E.lines_of(P[t - E.LAG - F0], t >= E.TRI)
    else:
        r = [b"\xFF" * 80 if y in (3, 217) else bytes(80) for y in range(256)]
    return [(RGB[E.INKS[0]] + mode1(r[y], E.INKS)) if 4 <= y < 217 else (RGB[0] + mode1(r[y], GREY)) for y in range(256)]


def text(t):
    """-> lines 218-255 with the text of frame t."""
    a = {y: bytearray(80) for y in range(218, 256)}
    for on, x, y, w, px in TEXT:
        if on <= t:
            for i in range(8):
                a[y + i][x:x + w] = Bobs.mode1(px[2 * w * i:2 * w * (i + 1)])
    return {y: RGB[0] + mode1(r, GREY) for y, r in a.items()}


def main():
    N = intro(); shots = []
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/(b|t|ace|aceb)_(\d+)\.png$", fn):
            t = int(m[2]) - (2 if m[1] in ("b", "aceb") else N)
            if FROM <= t < TAKE:
                shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); late = collections.Counter(); seen = {}
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = 64, 12 if ace else 8
        d, w = im.tobytes(), im.size[0]; got = []; tol = 14 if ace else 0
        for y in range(256):
            a = ((oy + 2 * y) * w + ox) * 3
            got.append(d[a - 60:a - 57] + b"".join(d[a + 6 * x:a + 6 * x + 3] for x in range(320)))
        same = lambda g, r: g == r or tol and max(abs(p - q) for p, q in zip(g, r)) <= tol
        n[kind] += 1
        cand = [q for q in sorted(range(-LATE, LATE + 1), key=abs)]
        off = {q: [y for y in range(4, 208) if not same(got[y], lines(t + q)[y])] for q in cand}
        hit = next((q for q in cand if not off[q]), None); err = None
        if hit is None and ace:           # one picture above, another below
            for q in cand:
                y0 = off[q][0]
                if y0 > 4 and any(all(same(got[y], lines(t + k)[y]) for y in range(y0 + 1, 208)) for k in cand):      # (line y0 itself may be cut)
                    hit = q; cut += 1
                    break
        if hit is None:
            q = min(off, key=lambda q: len(off[q])); err = f"{len(off[q])} of 204 lines off: {off[q][:8]}"
        else:
            if E.START + LATE <= t < 4960:
                late[t < E.TRI, -hit] += 1; seen.setdefault(kind, {})[t] = t + hit
            near = [lines(t + q) for q in range(-2 * LATE, LATE + 1)]
            tx = [text(t + q) for q in range(-LATE, LATE)]
            rows = [y for y in [*range(4), *range(208, 256)] if not any(same(got[y], v[y]) for v in near) and not (y >= 218 and any(same(got[y], v[y]) for v in tx))]
            if rows:
                err = f"{len(rows)} of the other lines off: {rows[:8]}"
        if err:
            bad += 1
            if bad < 13:
                print(f"  {kind} frame {t}: {err}")
    f = collections.Counter(); s = collections.Counter()
    for v in seen.values():
        for t in v:
            if t + 1 in v:
                k = "before the triangle" if t < E.TRI else "with it"; f[k] += 1; s[k] += v[t] != v[t + 1]
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; behind the original, before the triangle: { {k[1]: v for k, v in sorted(late.items()) if k[0]} }, with it: { {k[1]: v for k, v in sorted(late.items()) if not k[0]} }; frames a picture: " + ", ".join(f"{k} {f[k] / max(s[k], 1):.2f}" for k in f))
    ok = n and not bad
    print("[hwelasticd] VERIFIED" if ok else "[hwelasticd] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
