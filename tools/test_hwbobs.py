#!/usr/bin/env python3
"""[hwbobbed]: screenshots of the wire box and the shade bobs (hw_probe.py /
acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the whole cart): the box = the
original's frame of that moment (tools/hwzoom.py's plan), the bobs = the
picture tools/hwbobs.py plays for that very frame - all 320 x 256 pixels and
the border left of every line.  The bobs have one screen, drawn on while the
beam is under way: there a pixel may be as before or after any of the frame's
discs, but no line anything else."""
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwbobs as B  # noqa: E402
import hwzoom as Z  # noqa: E402
from test_hwcred import intro  # noqa: E402

FROM = Z.BOX0 + 2 - Z.A0                  # (before that: test_hwzoom.py's)


def lines(rows):
    """-> 256 lines: the border's colour + 320 colours, as 3 bytes each."""
    rgb = [bytes(17 * (c >> k & 15) for k in (8, 4, 0)) for c in range(4096)]
    return [rgb[b] + b"".join(map(rgb.__getitem__, r)) for b, r in rows]


def wanted(want):
    out = {}
    box = Z.planned().box if any(t < B.T0 for t in want) else None
    for t in want:
        if t < B.T0:
            out[t] = [lines([(0, [(0, 0xFFF, 0, 0x104)[(v >> 7 - i & 1) | (v >> 3 - i & 1) << 1] for v in r for i in range(4)])
                            for r in box.picture(t + Z.A0)[0]] + [(0, [0] * 320)] * 56)]
    P = B.params(); b = B.Bobs(); d = (ROOT / "build/bobs_t.bin").read_bytes(); n = len(b.tables()); m = len(b.displays())
    last = max(want)
    for t, rows, inks in b.play(d[n + m:], d[n:n + m], want):
        if t in want or t == last:
            f = B.rgb(rows, inks)
            out.setdefault(t, []).append(lines([(0x104 if 4 <= y < 217 else 0, r) for y, r in enumerate(f)]))
        keep = rows, inks
        if t > last:
            break
    for t in want:                        # after the script's end the picture stays
        if t not in out:
            out[t] = [lines([(0x104 if 4 <= y < 217 else 0, r) for y, r in enumerate(B.rgb(*keep))])]
    return out


def main():
    N = intro(); shots = []
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/(b|t|ace|aceb)_(\d+)\.png$", fn):
            t = int(m[2]) - (2 if m[1] in ("b", "aceb") else N)
            if FROM + 2 <= t <= B.TEND:   # (then: test_hwspline.py's)
                shots.append((t, m[1], fn))
    pic = wanted({t + d for t, _, _ in shots for d in (-2, -1, 0, 1, 2)}) if shots else {}
    bad, lag, n = 0, {}, {}
    for t, kind, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = 64, 12 if ace else 8
        d, w = im.tobytes(), im.size[0]
        got = []
        for y in range(256):
            a = ((oy + 2 * y) * w + ox) * 3
            got.append(d[a - 60:a - 57] + b"".join(d[a + 6 * x:a + 6 * x + 3] for x in range(320)))
        tol = 14 if ace else 0
        near = lambda a, b: a == b or tol and max(abs(x - y) for x, y in zip(a, b)) <= tol

        def rows(q):
            """Which lines are neither picture q's nor on the way to q + 1's."""
            s = [p for k in (q, q + 1, q + 2)[:2 + ace] for p in pic.get(k, [])][0 if ace else len(pic.get(q, [])) - 1:]
            out = []
            for y in range(256):
                g = got[y]; v = {p[y] for p in s}
                ok = any(near(g, p) for p in v)
                if not ok and len(v) > 1:          # (pixel by pixel: a disc is drawn across the line meanwhile)
                    ok = all(any(near(g[i:i + 3], p[i:i + 3]) for p in v) for i in range(0, 963, 3))
                out.append(not ok)
            return out
        off = {}
        for q in (-1, 0, -2):
            off[q] = sum(rows(t + q))
            if not off[q]:
                break
        q = min(off, key=lambda q: (off[q], abs(q + 1)))
        lag[q] = lag.get(q, 0) + 1; n[kind] = n.get(kind, 0) + 1; bad += off[q] > 0
        if off[q]:
            r = rows(t + q)
            print(f"  {kind} frame {t}: {off[q]} of 256 lines off (nearest {q:+d}): {[y for y in range(256) if r[y]][:12]}")
    print(f"  {n} frames, {bad} not pixel-exact; offsets {lag}")
    ok = n and not bad
    print("[hwbobbed] VERIFIED" if ok else "[hwbobbed] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
