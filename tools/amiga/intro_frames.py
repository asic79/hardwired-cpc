#!/usr/bin/env python3
"""Every 50 Hz frame of the Amiga original's cinematic intro, straight from the
emulator's frame buffer (no video, no compression) -> data/intro/frames.xz for
tools/hwshow.py: the distinct images (border, colours, 336 x 172 pens) and the
frames they start at.  Needs puae.py's core and numpy.  Checked against
FS-UAE 3.1.66: 46 of its raw screenshots are pixel for pixel in here.
    intro_frames.py DISK1.adf DISK2.adf"""
import ctypes as C
import lzma
import os
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

FRAMES = 2694


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_frames"))
    L = a.lib
    L.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)      # to the intro's start, as intro_audio.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    n = L.retro_serialize_size(); b = C.create_string_buffer(n)      # and its reload: the same frame 0
    L.retro_serialize(b, C.c_size_t(n)); L.retro_unserialize(b, C.c_size_t(n))
    ids, runs, images = {}, [], []
    for f in range(FRAMES):
        a.run(1)
        im = a.rgb()
        p = (im[..., :3] >> 4).astype(np.uint16); p = p[..., 0] << 8 | p[..., 1] << 4 | p[..., 2]
        key = p.tobytes()
        if key not in ids:
            ids[key] = len(ids)
            pal, ix = np.unique(p[60:232, 4:340], return_inverse=True)
            if len(pal) > 16:
                raise SystemExit(f"intro_frames: {len(pal)} colours in frame {f}")
            images.append(struct.pack("<HB", int(p[0, 0]), len(pal)) + pal.astype("<u2").tobytes()
                          + ix.astype(np.uint8).tobytes())
        if not runs or runs[-1][1] != ids[key]:
            runs.append((f, ids[key]))
    d = b"HWF1" + struct.pack("<HH", len(images), len(runs)) + b"".join(struct.pack("<HH", *r) for r in runs)
    out = ROOT / "data/intro/frames.xz"
    if len(sys.argv) > 3:
        out = ROOT / sys.argv[3]
    out.write_bytes(lzma.compress(d + b"".join(images), preset=9 | lzma.PRESET_EXTREME))
    sys.stderr.write(f"{out.name}: {len(images)} images, {len(runs)} changes\n"); sys.stderr.flush()
    os._exit(0)                            # the core does not unload cleanly


main()
