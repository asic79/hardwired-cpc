#!/usr/bin/env python3
"""The Amiga original's bubbles -> data/bubbles/bubbles.xz for tools/hwbubbles.py.
Needs puae.py's core and numpy.
    bubbles_data.py DISK1.adf DISK2.adf

Not pictures but the original's own numbers, read once from its memory: 121 points
(x, y, z), the offset that is added to all of them and the sine it follows, 16 balls.
A point is shown at 160 + (x - 512) * 512 / (z + 10); its ball is z / 128.  The two
texts are the picture's (at every pixel what is there most of the time: bubbles pass).

file: "HWU1"; the frame of the numbers; the offset, the places in the sine (3 words
each); the sine (512 bytes, 1/4 for x and y); the points (121 x 3 words); the balls
(16 of 16 x 16 pens, one byte each); 8 inks; a text: 15 lines of 160 bytes (2 pixels
each, pens of its 8 inks), 8 inks; twice."""
import collections
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC, X0, Y0 = 37, 20, 13               # as in bobs_frames.py
NUMBERS, TEXTS = 5160, ((5290, 5350), (5530, 5600))
PTS, BALLS, OFFSET, STEPS, SINE, INKS = 0x34FB8, 0x6ED28, 0x6ED1C, 0x6ECEE, 0x63660, 0x6E6AE
TEXT_Y, BLUE = 94, 0x104
PURPLE = (BLUE, 0x224, 0x325, 0x436, 0x658, 0x77A, 0x9AB, 0xDEE)


def numbers(chip, slow, t):
    """-> the file's part before the texts"""
    w = lambda m, a, n: struct.unpack(f">{n}H", m[a:a + 2 * n])
    steps = [((struct.unpack(">I", slow[a:a + 4])[0] & 0x7FFFF) - SINE) // 2 for a in (STEPS, STEPS + 6, STEPS + 12)]
    out = b"HWU1" + struct.pack("<7H", t, *w(slow, OFFSET, 3), *steps)
    out += np.frombuffer(slow[SINE:SINE + 1024], ">i2").astype(np.int8).tobytes()
    p = np.frombuffer(chip[PTS:PTS + 726], ">u2").reshape(-1, 3) & (1023, 1023, 2047)
    out += p.astype("<u2").tobytes()
    for i in range(16):
        a = struct.unpack(">I", slow[BALLS + 4 * i:][:4])[0]; dy, h = w(chip, a, 2); g = np.zeros((16, 16), np.uint8)
        for r in range(h):
            for k, v in enumerate(w(chip, a + 4 + 6 * r, 3)):
                g[r + dy] |= np.array([(v >> 15 - x & 1) << k for x in range(16)], np.uint8)
        out += g.tobytes()
    return out + struct.pack("<8H", BLUE, *w(slow, INKS + 2, 7))


def text(shots):
    """RGB 444 pictures of the 15 lines -> the text: each pixel's most frequent ink of it"""
    a = np.array(shots); g = np.zeros(a.shape[1:], np.uint8); best = (a == BLUE).sum(0)
    for i, c in enumerate(PURPLE[1:], 1):
        n = (a == c).sum(0); g[n > best] = i; best = np.maximum(best, n)
    return (g[:, ::2] << 4 | g[:, 1::2]).tobytes() + struct.pack("<8H", *PURPLE)


def write(blob):
    p = ROOT / "data/bubbles"; p.mkdir(exist_ok=True); (p / "bubbles.xz").write_bytes(lzma.compress(blob, preset=9))
    print(f"data/bubbles/bubbles.xz: {len(blob)} bytes, packed {(p / 'bubbles.xz').stat().st_size}")


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_bubbles"))
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); first, black, out, shots = None, 0, None, collections.defaultdict(list)
    for f in range(2000, 12000):
        a.run(1)
        if first is not None and f < first + NUMBERS - MUSIC:
            continue
        if first is None:                  # (as credits_frames.py: after a long black)
            if not a.rgb()[..., :3].any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        if t == NUMBERS:
            out = numbers(*(C.string_at(m[2], 0x80000) for m in a.maps[:2]), t)
        for i, (b, e) in enumerate(TEXTS):
            if b <= t < e:
                im = (a.rgb()[Y0 + TEXT_Y:][:15, X0:X0 + 320, :3] >> 4).astype(int)
                shots[i].append(im[..., 0] << 8 | im[..., 1] << 4 | im[..., 2])
        if t >= TEXTS[1][1]:
            break
    if out is None or len(shots) != 2:
        sys.exit("nothing written: the demo did not get there")
    write(out + text(shots[0]) + text(shots[1]))


if __name__ == "__main__":
    main()
