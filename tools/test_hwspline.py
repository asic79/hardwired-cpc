#!/usr/bin/env python3
"""[hwsplined]: screenshots of the bouncing B-splines (hw_probe.py / acerun.py,
TAG b / aceb = build/hwc.xpr, t / ace = the whole cart) = the very picture
tools/hwspline.py plans for that frame, all 320 x 256 pixels and the border left
of every line.  Two screens: nothing half drawn may show.  The text is written
while it is on: there a byte may be as before or after the change under way.
AceDL's screenshots are taken while its beam is under way, from a buffer a frame
old: there the frame may be cut once, that frame above, the one before it below."""
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwbobs as B  # noqa: E402
import hwspline as S  # noqa: E402
from test_hwcred import intro  # noqa: E402

FROM, TO = B.TEND + 1, 3240               # (before that: test_hwbobs.py's; after it: test_hwglenz.py's)
RGB = [bytes(17 * (c >> k & 15) for k in (8, 4, 0)) for c in range(4096)]


def mode1(row, ink):
    return b"".join(RGB[ink[(v >> 7 - i & 1) | (v >> 3 - i & 1) << 1]] for v in row for i in range(4))


def main():
    N = intro(); shots = []
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/(b|t|ace|aceb)_(\d+)\.png$", fn):
            t = int(m[2]) - (2 if m[1] in ("b", "aceb") else N)
            if FROM <= t < TO:
                shots.append((t, m[1], fn))
    pics, text = S.shown()
    # the text's rows as they were at the bobs' end
    base = {y: bytearray(80) for y in range(218, 256)}
    for t, x, y, w, px in B.load()[4]:
        if t - 1 < B.TEND:
            for i in range(8):
                base[y + i][x:x + w] = B.Bobs.mode1(px[2 * w * i:2 * w * (i + 1)])

    def rows(t):
        """-> 256 lines, each the set of what may be seen in frame t."""
        now = [p for p in pics if p[0] <= t][-1:]; px, ink = (now[0][1], [0x104] + now[0][2]) if now else (bytes(16000), [0x104] * 4)
        out = []
        for y in range(256):               # (the last text of the bobs: written as this part begins)
            if y == 3 or y == 217:
                out.append([RGB[0] + RGB[0xFFF] * 320])
            elif y < 3:
                out.append([bytes(963)])
            elif y < 217:
                q = px[(y - 8) * 80:(y - 7) * 80] if 8 <= y < 208 else bytes(80)
                out.append([RGB[0x104] + mode1(q, ink)])
            else:
                a = bytearray(base[y]); v = [bytes(a)]
                for on, l, x, w, d in text:
                    if on <= t + 1 and l <= y < l + 8:
                        a[x:x + w] = d[w * (y - l):w * (y - l + 1)]
                        if on < t - 4:
                            v = []
                        v.append(bytes(a))
                out.append([RGB[0] + mode1(r, B.TXT) for r in v])
        return out
    memo, bad, lag, n, cut = {}, 0, {}, {}, 0
    for t, kind, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = 64, 12 if ace else 8
        d, w = im.tobytes(), im.size[0]; got = []
        for y in range(256):
            a = ((oy + 2 * y) * w + ox) * 3
            got.append(d[a - 60:a - 57] + b"".join(d[a + 6 * x:a + 6 * x + 3] for x in range(320)))
        tol = 14 if ace else 0

        def same(g, want, y):
            near = lambda a, b: a == b or tol and max(abs(p - q) for p, q in zip(a, b)) <= tol
            if any(near(g, v) for v in want):
                return True
            return y > 217 and all(any(near(g[i:i + 3], v[i:i + 3]) for v in want) for i in range(0, 963, 3))
        off = {}
        for q in (-1, -2, 0):
            r = memo.setdefault(t + q, rows(t + q)); off[q] = [y for y in range(256) if not same(got[y], r[y], y)]
            if not off[q]:
                break
        for q in (0, -1, -2) if ace and all(off.values()) else ():
            r = [memo.setdefault(t + k, rows(t + k)) for k in (q, q - 1)]
            new = next((y for y in range(256) if not same(got[y], r[0][y], y)), 256)
            if all(same(got[y], r[1][y], y) for y in range(new, 256)):
                off = {q: []}; cut += 1
                break
        q = min(off, key=lambda q: (len(off[q]), abs(q + 1)))
        lag[q] = lag.get(q, 0) + 1; n[kind] = n.get(kind, 0) + 1; bad += bool(off[q])
        if off[q]:
            print(f"  {kind} frame {t}: {len(off[q])} of 256 lines off (nearest {q:+d}): {off[q][:12]}")
    print(f"  {n} frames, {bad} not pixel-exact; {cut} of AceDL's cut by the beam; offsets {lag}")
    ok = n and not bad
    print("[hwsplined] VERIFIED" if ok else "[hwsplined] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
