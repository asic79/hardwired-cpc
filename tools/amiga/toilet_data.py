#!/usr/bin/env python3
"""The Amiga original's raytraced toilet -> data/toilet/toilet.xz for tools/hwtoilet.py.
Needs puae.py's core and numpy.
    toilet_data.py DISK1.adf DISK2.adf

One turn: 36 pictures of 172 x 140 pixels, three frames each, over and over in a window
that opens and closes a line above and below a frame.
file: "HWT1"; the inks (a count, words 0xRGB); 36 x 172 x 140 bytes: their numbers."""
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC, X, Y, W, H, N = 37, 100, 53, 172, 140, 36          # the window in puae.py's picture
FIRST = 5760                                              # a frame of picture 0 (cart time 5652 + 3 x 36)


def write(shots):
    """36 pictures of 0xRGB words"""
    v = np.array(shots); inks = np.unique(v); assert v.shape == (N, H, W) and len(inks) <= 256
    blob = b"HWT1" + struct.pack(f"<H{len(inks)}H", len(inks), *inks) + np.searchsorted(inks, v).astype(np.uint8).tobytes()
    p = ROOT / "data/toilet"; p.mkdir(exist_ok=True); (p / "toilet.xz").write_bytes(lzma.compress(blob, preset=9))
    print(f"data/toilet/toilet.xz: {len(inks)} inks, {len(blob)} bytes, packed {(p / 'toilet.xz').stat().st_size}")


def rgb(a):
    im = (a.rgb()[Y:Y + H, X:X + W, :3] >> 4).astype(int); return im[..., 0] << 8 | im[..., 1] << 4 | im[..., 2]


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"), work=str(ROOT / "cache/puae/run_toilet"))
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); first, black, shots = None, 0, {}
    for f in range(2000, 14000):
        a.run(1)
        if first is None:                  # (as credits_frames.py: after a long black)
            if not a.rgb()[..., :3].any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        if t >= FIRST and (t - FIRST) % 3 == 1:
            shots[(t - FIRST) // 3] = rgb(a)
        if len(shots) == N:
            break
    if len(shots) != N:
        sys.exit("nothing written: the demo did not get there")
    write([shots[i] for i in range(N)])


if __name__ == "__main__":
    main()
