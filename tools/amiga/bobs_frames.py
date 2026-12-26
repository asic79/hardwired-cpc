#!/usr/bin/env python3
"""The Amiga original's wire box, shade bobs and their text -> data/bobs/bobs.xz
for tools/hwbobs.py.  Needs puae.py's core and numpy.
    bobs_frames.py DISK1.adf DISK2.adf

The box and the text are the emulator's frames; the bobs are not pictures but
the original's own numbers, read from its memory: two 256-byte tables and a
20-byte record a round.  A disc is at x = X[c] + X[d], y = Y[a] + Y[b]; a, b, c,
d go on by a step after every disc, and their starts by another after every
group (tables and records are in memory from the intro on).

file: "HWB1"; X, Y; 4 records of 4 steps a group, 4 a disc (a, b, c, d), discs a
group; 4 x 32 colours (words); then frames (word) of the box, 320 x 200 pens (0
black, 1 blue, 2 white), 4 a byte, XORed with the one before; then the text: per
change its frame (word), x / 4, line, width / 4, lines, 4-bit greys, two a byte."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC = 37                               # (frames count from the music's start, as in zoom_frames.py)
X0, BOX_Y, TEXT_Y = 20, 13, 231
BOX, TEXT = (1868, 2019), (2010, 2742)   # frames
CODE = 0xC00000                           # the region the records are in
XT, YT, REC = 0x66FF8, 0x670F8, 0x66E92


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_bobs"))
    a.lib.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); _, n, p = a.maps[1]; m = C.string_at(p, n)   # the 512K at 0xC00000
    blob = b"HWB1" + bytes(v * 0x64 // 0x66 for v in m[XT:XT + 256]) + m[YT:YT + 256]
    pals = b""
    for k in range(4):
        r = m[REC + 20 * k:REC + 20 * k + 20]; n, pal = struct.unpack_from(">HI", r, 12)
        blob += r[4:12] + bytes((n + 1,))
        pals += struct.pack("<32H", 0x104, *struct.unpack_from(">31H", m, pal - CODE + 2))
    blob += pals
    first, black, box, text, last = None, 0, [], [], None
    for f in range(2000, 9000):
        a.run(1)
        if first is not None and f < first + BOX[0] - MUSIC:
            continue
        im = a.rgb()[..., :3]
        if first is None:                  # (as credits_frames.py: after a long black)
            if not im.any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        g = (im >> 4).astype(np.uint8)
        if t < BOX[1]:
            p = g[BOX_Y:BOX_Y + 200, X0:X0 + 320]; q = (p.any(2) * 1 + (p[..., 1] > 7)).astype(np.uint8)
            q = q.reshape(200, 80, 4); box.append(q[..., 0] << 6 | q[..., 1] << 4 | q[..., 2] << 2 | q[..., 3])
        if TEXT[0] <= t < TEXT[1]:
            p = g[TEXT_Y:TEXT_Y + 40, X0:X0 + 320, 1].copy()
            if p[:3].any():                # (the box's last corner)
                p[:] = 0
            if last is None:
                last = np.zeros_like(p)
            d = p != last
            for y0 in (3, 15, 27):         # its three lines
                e = d[y0:y0 + 8]
                if e.any():
                    x = np.nonzero(e.any(0))[0]; l, r = x[0] // 4, x[-1] // 4 + 1
                    q = p[y0:y0 + 8, l * 4:r * 4]
                    text.append(struct.pack("<H4B", t, l, y0, r - l, 8) + (q[:, ::2] << 4 | q[:, 1::2]).tobytes())
            last = p
        if t >= TEXT[1]:
            break
    d = np.stack(box); x = d.copy(); x[1:] ^= d[:-1]
    blob += struct.pack("<HH", BOX[0], len(box)) + x.tobytes() + struct.pack("<H", len(text)) + b"".join(text)
    p = ROOT / "data/bobs"; p.mkdir(exist_ok=True)
    (p / "bobs.xz").write_bytes(lzma.compress(blob, preset=9))
    print(len(box), "frames of the box,", len(text), "changes of the text,", (p / "bobs.xz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
