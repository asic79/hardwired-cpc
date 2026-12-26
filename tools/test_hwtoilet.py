#!/usr/bin/env python3
"""[hwtoiletd]: screenshots of the raytraced toilet (hw_probe.py / acerun.py, TAG b / aceb =
build/hwc.xpr, t / ace = the whole cart) against tools/hwtoilet.py's model, every pixel of
the 256 lines: the very picture that is due, or its neighbour (how late is printed; more
than LATE frames is wrong but at the beginning, where both screens are cleared first).
AceDL's screenshots may be cut once by its beam, as in test_hwspline.py."""
import collections
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwtoilet as M  # noqa: E402
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB  # noqa: E402

FROM, TO, LATE = 5655, 6422, 3            # (before that: test_hwbubbles.py's; then test_hwtwist.py's)
INK = [RGB[c] for c in M.pens()[0]]
PIX = {b: tuple(INK[(b >> 7 - i & 1) | (b >> 3 - i & 1) << 1 | (b >> 5 - i & 1) << 2 | (b >> 1 - i & 1) << 3] for i in (0, 1)) for b in range(256)}


@functools.lru_cache(None)
def lines(n):
    """-> lines 0-255 of picture n, 160 pixels each"""
    r = [RGB[0xFFF if y in (3, 217) else 0 if y < 4 or y > 217 else M.BG] * 160 for y in range(256)]
    for y, b in enumerate(M.shown(n)):
        l = INK[0] * (2 * M.X) + b"".join(c for v in b for c in PIX[v]) + INK[0] * (160 - 2 * M.X - 2 * M.W)
        r[M.Y + 2 * y] = r[M.Y + 2 * y + 1] = l
    return r


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < TO:
                shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); late = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1
        got = []
        for y in range(256):              # all four half pixels of each have to be the same
            a = d[((oy + 2 * y) * w + ox) * 3:][:1920]; q = b"".join(a[i:i + 3] for i in range(0, 1920, 12))
            got.append(q if a == b"".join(q[i:i + 3] * 4 for i in range(0, 480, 3)) else b"")
        if ace:                           # its colours -> the nearest of ours
            know = {*INK, RGB[0], RGB[0xFFF]}; tab = {}
            for c in {g[i:i + 3] for g in got for i in range(0, len(g), 3)}:
                k = min(know, key=lambda k: sum(abs(a - b) for a, b in zip(k, c))); tab[c] = k if max(abs(a - b) for a, b in zip(k, c)) <= 14 else c
            got = [b"".join(tab[g[i:i + 3]] for i in range(0, len(g), 3)) for g in got]
        due = min((t - M.T0) // 3, M.LAST + 1); cand = [k for k in (due, due - 1, due - 2, due + 1, due - 3) if k >= 0]
        off = {k: [y for y in range(256) if got[y] != lines(k)[y]] for k in cand}; hit = next((k for k in cand if not off[k]), None)
        if hit is None and ace and max(v[0] for v in off.values()) >= min(v[-1] for v in off.values()):
            cut += 1
            continue
        if hit is None:
            k = min(off, key=lambda k: len(off[k])); err = f"picture {k}: {len(off[k])} lines off: {off[k][:8]}"
        else:
            l = max(0, t - (M.T0 + 3 * hit + 2)) if hit <= M.LAST else 0; late[l] += 1; err = f"picture {hit} is {l} frames late" if l > LATE and t > FROM + 12 else None
        if err:
            bad += 1
            if bad < 13:
                print(f"  {kind} frame {t}: {err}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; frames late: {dict(sorted(late.items()))}")
    ok = n and not bad; print("[hwtoiletd] VERIFIED" if ok else "[hwtoiletd] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
