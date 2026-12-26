#!/usr/bin/env python3
"""The Amiga original's zooming logos (CRIONICS, DEMO, AND, 1991), straight from
the emulator's frame buffer -> data/zoom/zoom.xz for tools/hwzoom.py: every
50 Hz frame, black and white, the middle 320 x 200.  Needs puae.py's core and
numpy.   zoom_frames.py DISK1.adf DISK2.adf

file: "HWZ1", frames from the music's start to the first one, frames (words);
then the frames, 40 x 200 bytes each, XORed with the one before."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

TOP, X0 = 40, 20                       # the window in the emulator's frame
MUSIC, SKIP, N = 37, 1079, 758         # the credits' first pixel comes 37 frames into the music


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_zoom"))
    a.lib.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    out, black, first = [], 0, None
    for f in range(9000):
        a.run(1)
        if f < 2600:
            continue
        if first is not None and f < first + SKIP:
            continue
        im = a.rgb()[..., :3]
        if first is None:                  # (as credits_frames.py: after a long black)
            if not im.any():
                black += 1
            elif black > 20 and f > 4000:
                first = f; print("credits from frame", f)
            continue
        out.append(np.packbits(im[TOP:TOP + 200, X0:X0 + 320, 0] > 127, axis=1))
        if len(out) == N:
            break
    assert not out[0].any() and out[300].any()
    d = np.stack(out); x = d.copy(); x[1:] ^= d[:-1]
    p = ROOT / "data/zoom"; p.mkdir(exist_ok=True)
    (p / "zoom.xz").write_bytes(lzma.compress(b"HWZ1" + struct.pack("<HH", MUSIC + SKIP, N) + x.tobytes(), preset=9))
    print(N, "frames,", (p / "zoom.xz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
