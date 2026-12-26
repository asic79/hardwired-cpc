#!/usr/bin/env python3
"""[hwcaps]: how the captions below the field leave, in the screenshots of
consecutive frames (build/shots/TAG_N.png, konCePCja's: hw_probe.py).

    test_hwcaps.py TAG ...

A caption is typed (its pixels only get more) and then leaves (they only get
fewer).  Once some are gone nothing may light up until its lines are empty: the
original pushes a caption out downwards in 8 frames, and copied as it was that
left text nobody could read.  Each run of frames in which one leaves is judged; it is
DIVERGED too if none does.  The bubbles' texts are test_hwbubbles.py's."""
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
SPANS = (2016, 3240), (4640, 5100), (6440, 8318)      # the parts with such captions
Y0, Y1 = 218, 256
ROW = 90                                              # so many pixels at once: a row goes (a white letter turning grey may lose a few)


def lit(f):
    """Which pixels of the caption's lines are lit: a mask 0 / 255."""
    im = Image.open(f).convert("RGB").crop((64, 8 + 2 * Y0, 704, 8 + 2 * Y1)).resize((320, Y1 - Y0), Image.NEAREST)
    r, g, b = im.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 * (v > 40))


def count(m):
    return m.histogram()[255]


def judge(shots):
    """{t: mask} -> how many captions left, [(t, pixels lit while one was leaving)]."""
    left, bad, was, going = 0, [], None, False
    for t in sorted(shots):
        m = shots[t]
        if was is None or was[0] != t - 1:
            was, going = (t, m), False
            continue
        new, gone = count(ImageChops.subtract(m, was[1])), count(ImageChops.subtract(was[1], m))
        if gone >= ROW:
            going = True
        if going and new:
            bad.append((t, new))
        if going and not count(m):
            left += 1; going = False
        was = t, m
    return left, bad


def main():
    ok = True
    for tag in sys.argv[1:]:
        shots = {}
        for f in (ROOT / "build/shots").glob(f"{tag}_*.png"):
            m = re.fullmatch(re.escape(tag) + r"_(\d+)\.png", f.name)
            if m and any(a <= int(m[1]) - 2 < b for a, b in SPANS):
                shots[int(m[1]) - 2] = lit(f)
        left, bad = judge(shots)
        print(f"  {tag}: {len(shots)} frames, {left} captions leave; lit up while one was leaving: {bad[:12] or 'nothing'}")
        ok &= left > 0 and not bad
    print("[hwcaps]", "VERIFIED" if ok and len(sys.argv) > 1 else "DIVERGED")
    return not ok


if __name__ == "__main__":
    sys.exit(main())
