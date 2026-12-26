#!/usr/bin/env python3
"""[hwtwistd]: screenshots of the twist scroller (hw_probe.py / acerun.py, TAG b / aceb =
build/hwc.xpr, t / ace = the whole cart) against tools/hwtwist.py's model, every pixel of
the 256 lines: the ribbons of that very frame (50 Hz), the statue in front, flipping between its two places, and its fades, the
captions, which may come LATE frames late, and a picture may show one half done: each byte as
it was at one of those times.  AceDL's may be cut once by its beam, as in
test_hwspline.py."""
import collections
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwtwist as M  # noqa: E402
from test_hwcred import intro  # noqa: E402
from test_hwspline import RGB  # noqa: E402

FROM, TO, LATE = 6400, 8318, 8
TEXT = [RGB[c] for c in (0, 0x777, 0xAAA, 0xFFF)]


@functools.lru_cache(None)
def below(t):
    """-> lines 208-255 at frame t, 320 pixels each, but for the field's end and the rule"""
    ev, cells = M.captions(); g = [[0] * 320 for _ in range(48)]
    for u, r in ev:
        if u > t:
            break
        for y, x, w, c, white in r:
            for l in range(9):
                for i in range(w):
                    v = 0 if c is None else cells[c][l * w + i]
                    for j in range(4):
                        p = v >> 7 - j & 1 | (v >> 3 - j & 1) << 1; g[y - 208 + l][4 * (x + i) + j] = 3 if white and p else p
    return [b"".join(TEXT[p] for p in r) for r in g]


def level(t):
    return max(0, min(32, t - M.FADE_IN)) if t < M.FADE_OUT else max(0, 32 - (t - M.FADE_OUT))


@functools.lru_cache(300)
def above(t):
    """-> lines 0-217 at frame t, 320 pixels each"""
    k = [RGB[c] * 2 for c in M.level(level(t))]; r = [k[0]] + [RGB[c] * 2 for c in M.pens()[1:]]; z = k[0] * 160
    f = [b"".join([k[s] if s else r[v] for s, v in zip(a, b)]) for a, b in zip(M.statue(1 - t % 2), M.shown(t))]
    return [RGB[0] * 320] * 3 + [RGB[0xFFF] * 320] + [z] * 4 + f + [z] * 9 + [RGB[0xFFF] * 320]


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and FROM <= t < TO:
                shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); late = collections.Counter(); offs = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; got = []
        for y in range(256):              # both half pixels of each have to be the same
            a = d[((oy + 2 * y) * w + ox) * 3:][:1920]; q = b"".join(a[i:i + 3] for i in range(0, 1920, 6)); got.append(q if a == b"".join(q[i:i + 3] * 2 for i in range(0, 960, 3)) else b"")
        view = {o: got for o in ((0, -1, 1, -2, 2) if ace else (0, -1, 1))}      # (the fades and captions: the frame, as test_hwspline.py)
        if ace:                           # its colours -> the nearest of ours at that frame's level
            for o in view:
                know = {*TEXT, *(RGB[c] for c in M.level(level(t + o)) + M.pens())}; tab = {}
                for c in {g[i:i + 3] for g in got for i in range(0, len(g), 3)}:
                    k = min(know, key=lambda k: sum(abs(a - b) for a, b in zip(k, c))); tab[c] = k if max(abs(a - b) for a, b in zip(k, c)) <= 14 else c
                view[o] = [b"".join([tab[g[i:i + 3]] for i in range(0, len(g), 3)]) for g in got]
        best = None; seen = []
        for o in view:
            g = view[o]; old = [below(t + o - l) for l in range(LATE + 1)]; up = [y for y, r in enumerate(above(t + o)) if g[y] != r]
            txt = [y for y in range(218, 256) if any(g[y][x:x + 12] not in [b[y - 208][x:x + 12] for b in old] for x in range(0, 960, 12))]; l = next((l for l, b in enumerate(old) if g[218:] == b[10:]), "half done")
            seen.append(up)
            if best is None or len(up) + len(txt) < len(best[0]):
                best = up + txt, l, o
            if not best[0]:
                break
        off, p, o = best
        if off and ace and any(seen) and max(v[0] for v in seen if v) >= min(v[-1] for v in seen if v):
            cut += 1
            continue
        err = f"{len(off)} lines off: {off[:8]}" if off else None
        if not off:
            offs[kind, o] += 1; late[p] += 1
        if err:
            bad += 1
            if bad < 13:
                print(f"  {kind} frame {t}: {err}")
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; captions late: {dict(sorted(late.items(), key=str))}; offsets {dict(offs)}")
    ok = n and not bad; print("[hwtwistd] VERIFIED" if ok else "[hwtwistd] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
