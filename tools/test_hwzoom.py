#!/usr/bin/env python3
"""[hwzoomed]: screenshots of the zooming logos (hw_probe.py / acerun.py, TAG
z / acez = build/hwc.xpr, t / ace = the whole cart) = the original's frame of
that moment (data/zoom/zoom.xz; the zooms with every line twice, in the
pictures tools/hwzoom.py planned): all 320 x 200 pixels and the border."""
import functools
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwzoom as H  # noqa: E402
from test_hwcred import intro  # noqa: E402

KC_Y, ACE_Y = 72, 76                      # the top line in their screenshots

PIX = [bytes(v >> 7 - i & 1 for i in range(4)) for v in range(256)]


@functools.lru_cache(16)
def wanted(z, t):                         # (from the credits' end on: black)
    rows, soft, bord = z.picture(t + H.A0)
    n = (soft & 15) // 4; b = b"\1" if bord else b"\0"
    out = []
    for r in rows:
        p = b"".join(map(PIX.__getitem__, r))
        out.append((b * (2 * n) + p)[:320] if n else p)
        if soft & 0x80:
            out[-1] = b * 8 + out[-1][8:]
    return out, bord


def main():
    z = H.planned(); N = intro(); bad = 0; n, lag = {}, {}
    for fn in sorted(glob.glob(str(ROOT / "build/shots/*.png"))):
        m = re.search(r"/(z|t|ace|acez)_(\d+)\.png$", fn)
        t = m and int(m[2]) - (2 if m[1] in ("z", "acez") else N)
        if not m or t < H.START - 5 or t > H.END - H.A0 + 60:
            continue
        ace = m[1].startswith("ace")
        im = Image.open(fn).convert("L").point(lambda v: v > 127); d, w0 = im.tobytes(), im.size[0]; oy = ACE_Y if ace else KC_Y
        got = [d[(oy + 2 * y) * w0 + 64:(oy + 2 * y) * w0 + 704:2] for y in range(200)]
        edge = d[(oy + 200) * w0 + 40]
        off = {}
        for q in (-1, 0, -2, 1):
            w, b = wanted(z, t + q)
            r = [g != v for g, v in zip(got, w)]
            off[q] = sum(r) + (b != edge) * (not ace)
            if ace and off[q]:            # halted while the beam draws: two frames, one above the other
                for w2 in (wanted(z, t + q - 1)[0], wanted(z, t + q - 2)[0]):
                    r2 = [g != v for g, v in zip(got, w2)]
                    off[q] = min([off[q]] + [sum(r[:y]) + sum(r2[y + 1:]) for y in range(200)])
        q = min(off, key=lambda q: (off[q], abs(q + 1)))
        n[m[1]] = n.get(m[1], 0) + 1; lag[q] = lag.get(q, 0) + 1; bad += off[q] > 0
        if off[q]:
            print(f"  {m[1]} frame {t}: {off[q]} of 200 lines off (nearest {q:+d})")
    print(f"  {n} frames, {bad} not pixel-exact; offsets {lag}")
    ok = n and not bad
    print("[hwzoomed] VERIFIED" if ok else "[hwzoomed] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
