#!/usr/bin/env python3
"""[hwvalleyd]: screenshots of the chequered valley's balls (hw_probe.py / acerun.py, TAG b / aceb = build/hwc.xpr, t / ace = the
whole cart) against tools/hwvalley.py's model, every pixel of lines 0-255.  A shot may be of the frame before, AceDL's of three
before, and cut once by its beam: the newer frame above, an older one below."""
import collections
import glob
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwvalley as V  # noqa: E402
from test_hwcred import intro  # noqa: E402

NEAR = 14                                 # AceDL's colours are a little off


def main():
    N = intro(); shots = []; kinds = sys.argv[1:] or ["b", "t", "ace", "aceb"]; end = V.T_FALL + len(V.places()[0])
    for fn in glob.glob(str(ROOT / "build/shots/*.png")):
        if m := re.search(r"/([a-z]+)_(\d+)\.png$", fn):
            t = int(m[2]) - (N if m[1] in ("t", "ace") else 2)
            if m[1] in kinds and V.T_GO + 4 <= t < end: shots.append((m[1], t, fn))
    bad = cut = 0; n = collections.Counter(); ages = collections.Counter()
    for kind, t, fn in sorted(shots):
        im = Image.open(fn).convert("RGB"); ace = kind.startswith("ace"); ox, oy = (63, 12) if ace else (64, 8); d, w = im.tobytes(), im.size[0]; n[kind] += 1; tol = NEAR if ace else 0; seen = []; best = None
        got = [[a[i:i + 3] for i in range(0, 1920, 6)] for y in range(256) for a in [d[((oy + 2 * y) * w + ox) * 3:][:1920]]]; known = {}

        def same(c, k):
            if (c, k) not in known: known[c, k] = all(abs(c[j] - (k >> s & 15) * 17) <= tol for j, s in enumerate((8, 4, 0)))
            return known[c, k]
        for T in (t, t - 1, *((t - 2, t - 3) if ace else ())):
            off = [y for y, l in enumerate(V.frame(T)) if not all(same(c, k) for c, k in set(zip(got[y], l)))]; seen.append(off)
            if not off: best = t - T; break
        if best is None and ace and any(new[0] >= old[-1] for i, new in enumerate(seen) for old in seen[i + 1:]): cut += 1
        elif best is None: bad += 1; m = min(seen, key=len); print(f"  {pathlib.Path(fn).name} (frame {t}): {len(m)} lines differ, {m[:12]}")
        else: ages[kind, best] += 1
    print(f"  {dict(n)} frames, {bad} wrong; {cut} of AceDL's cut by the beam; ages {dict(ages)}"); ok = shots and not bad
    print("[hwvalleyd]", "VERIFIED" if ok else "DIVERGED"); return not ok


if __name__ == "__main__":
    sys.exit(main())
