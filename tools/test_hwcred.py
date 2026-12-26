#!/usr/bin/env python3
"""[hwcredits]: screenshots of the credits (hw_probe.py / acerun.py, TAG
c = build/hwc.xpr, t / ace = the whole cart) = the picture tools/hwcred.py
plays for that very frame: all 320 x 256 pixels."""
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwcred as H  # noqa: E402


def intro():
    return int(re.search(r"INTRO_N equ\s+(\d+)", (ROOT / "build/intro_n.inc").read_text())[1])


def main():
    d = (ROOT / "build/cred.bin").read_bytes()
    pages = [d[i:i + H.PAGE] for i in range(0, len(d), H.PAGE)]
    N = intro(); shots = []
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/(c|t|ace|acec)_(\d+)\.png$", fn):
            t = int(m[2]) - (2 if m[1] in ("c", "acec") else N)
            if 0 < t < H.HAND - 3:                # (then test_hwzoom.py's)
                shots.append((t, m[1], fn))
    want = {t + d for t, _, _ in shots for d in (-3, -2, -1, 0, 1)}
    pic, last = {}, max(want, default=0) + 1
    for t, inks, rows in H.play(pages, last):
        if t in want:
            c = [(0, 0, 0)] + [tuple(17 * v for v in H.rgb(i)) for i in inks]
            pic[t] = [b"".join(bytes(c[p]) for p in H.pens(r)) for r in rows]
    bad, lag, n = 0, {}, {}
    for t, kind, fn in sorted(shots):
        im = Image.open(fn).convert("RGB")
        ace = kind.startswith("ace")
        ox, oy = (64, int(H.ACE_Y)) if ace else (64, 8)
        p = im.load()
        got = b"".join(bytes(p[ox + 2 * x, oy + 2 * y]) for y in range(256) for x in range(320))
        got = [got[y * 960:y * 960 + 960] for y in range(256)]
        if ace:                                   # its colours are a little off
            near = lambda a, b: all(abs(x - y) <= 12 for x, y in zip(a, b))
        else:
            near = lambda a, b: a == b
        rows = lambda q: [not near(a, b) for a, b in zip(got, pic[q])] if q in pic else [True] * 256
        off = {q: sum(rows(t + q)) for q in (-1, 0, -2, 1)}
        if ace and min(off.values()):              # halted while the beam draws, two buffers in turns
            for q in (-2, -1, 0):
                hi = rows(t + q + 1)
                for lo in (rows(t + q), rows(t + q - 1)):
                    off[q] = min([off[q]] + [sum(hi[:y]) + sum(lo[y + 1:]) for y in range(256)])
        q = min(off, key=lambda q: (off[q], abs(q + 1)))
        lag[q] = lag.get(q, 0) + 1; n[kind] = n.get(kind, 0) + 1; bad += off[q] > 0
        if off[q]:
            r = rows(t + q)
            print(f"  {kind} frame {t}: {off[q]} of 256 lines off (nearest {q:+d}): {[y for y in range(256) if r[y]][:12]}")
    print(f"  {n} frames, {bad} not pixel-exact; offsets {lag}")
    ok = n and not bad
    print("[hwcredits] VERIFIED" if ok else "[hwcredits] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
