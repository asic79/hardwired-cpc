#!/usr/bin/env python3
"""The Amiga original's elastic vector spline -> data/elastic/elastic.xz for
tools/hwelastic.py.  Needs puae.py's core and numpy.
    elastic_data.py DISK1.adf DISK2.adf

Not pictures but the original's own numbers, read from its memory every frame:
the three points its closed curve goes through (x, y; it draws them 2-3 frames
later).  The text is the picture's.

file: "HWE1"; the first frame, frames (words); a frame: 3 points (x, y: words);
then the text's changes as in bobs_frames.py."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC, X0, TEXT_Y = 37, 20, 231          # as in bobs_frames.py
FRAMES, POINTS = (4500, 5108), 0x6A884


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_elastic"))
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); mem = a.maps[1][2]; first, black, out, text, last, t = None, 0, [], [], None, 0
    for f in range(2000, 12000):
        a.run(1)
        if first is not None and f < first + FRAMES[0] - MUSIC:
            continue
        im = a.rgb()[..., :3]
        if first is None:                  # (as credits_frames.py: after a long black)
            if not im.any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        if t >= FRAMES[1]:
            break
        out.append(C.string_at(mem + POINTS, 12))
        if t < 4635:                       # (the curve is over the text's lines until then)
            continue
        p = (im >> 4)[TEXT_Y:TEXT_Y + 40, X0:X0 + 320, 1].astype(np.uint8)
        if last is None:
            last = np.zeros_like(p)
        d = p != last
        for y0 in (3, 15, 27):
            e = d[y0:y0 + 8]
            if e.any():
                x = np.nonzero(e.any(0))[0]; l, r = x[0] // 4, x[-1] // 4 + 1; q = p[y0:y0 + 8, l * 4:r * 4]
                text.append(struct.pack("<H4B", t, l, y0, r - l, 8) + (q[:, ::2] << 4 | q[:, 1::2]).tobytes())
        last = p
    if t != FRAMES[1] or not text:
        sys.exit(f"nothing written: the demo did not get there (frame {t})")
    P = np.frombuffer(b"".join(out), ">i2")
    blob = b"HWE1" + struct.pack("<HH", FRAMES[0], len(out)) + P.astype("<i2").tobytes() + struct.pack("<H", len(text)) + b"".join(text)
    p = ROOT / "data/elastic"; p.mkdir(exist_ok=True); (p / "elastic.xz").write_bytes(lzma.compress(blob, preset=9))
    print(len(out), "frames,", len(text), "changes of the text,", (p / "elastic.xz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
