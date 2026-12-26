#!/usr/bin/env python3
"""The Amiga original's glenz vectors -> data/glenz/{glenz.json,titles.xz} for
tools/hwglenz.py.  Needs puae.py's core and numpy.
    glenz_data.py DISK1.adf DISK2.adf

The object is not recorded: its faces, edges and the shapes its corners go
through are read from the original's memory; the springs' shifts are the code's.
Its 26 corners are two tips on the axis and three rings (6, 12, 6), so a shape is
eight numbers: the first tip, height and radius of each ring, the last tip.

titles.xz: "HWT1"; for GLENZ, VECTORS, 48, FACES: the first line (of the cart's
256), how many, then 40 bytes a line, a bit a pixel."""
import ctypes as C
import json
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC = 37                                # as in bobs_frames.py: the count of frames
TITLES, MEMORY = (3251, 3286, 3314, 3346), 3420
X0, Y0 = 28, 13                           # the titles' place in the capture
FACES, EDGES = 0xC693CC, 0xC6921C
SHAPES = 0xC6884A, 0xC68984, 0xC68BF8, 0xC68FA6, 0xC68E6C, 0xC6884A
SPRING = (6, 3), (6, 3), (8, 4), (8, 4), (7, 2), (8, 3)     # speed += way >> a, speed -= speed >> b


def eight(p):
    """26 corners (x, y, z: the axis is x) -> eight numbers"""
    r = lambda v: int(round(float(v))); o = [r(p[0][0])]
    for i, j in (1, 7), (7, 19), (19, 25):       # (the original's are rounded: a ring's mean)
        o += [r(p[i:j, 0].mean()), r(np.hypot(p[i:j, 1], p[i:j, 2]).mean())]
    return o + [r(p[25][0])]


def model(m):
    w = lambda a: struct.unpack_from(">h", m, a - 0xC00000)[0]
    f = [[w(FACES + 2 + 14 * i + 2 * k) for k in range(7)] for i in range(w(FACES) + 1)]
    s = [np.frombuffer(m, ">i4", 78, a - 0xC00000).reshape(26, 3) / 65536 for a in SHAPES]
    return dict(shapes=[eight(p) for p in s], spring=[list(x) for x in SPRING],
                faces=[[[q[1] // 4, q[0] // 4, q[2] // 4], q[3], [e // 6 for e in q[4:]]] for q in f],
                edges=[[w(EDGES + 6 * i + 2) // 4, w(EDGES + 6 * i + 4) // 4] for i in range(72)])


def title(v):
    m = v[:, X0:X0 + 320] != 0x104; m[:17] = 0; m[230:] = 0; y = np.nonzero(m.any(1))[0]; a, b = y[0], y[-1] + 1
    return struct.pack("<BB", a - Y0, b - a) + np.packbits(m[a:b], axis=1).tobytes()


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_glenz"))
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); first, black, t, out = None, 0, 0, b"HWT1"
    for f in range(2000, 9000):
        a.run(1)
        if first is None:                  # (as credits_frames.py: after a long black)
            if not a.rgb()[..., :3].any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        if t in TITLES:
            g = (a.rgb()[..., :3] >> 4).astype(int); out += title(g[..., 0] << 8 | g[..., 1] << 4 | g[..., 2])
        if t == MEMORY:
            break
    _, n, q = a.maps[1]; m = C.string_at(q, n)      # the 512K at 0xC00000
    if t != MEMORY or len(out) < 19000 or not any(model(m)["shapes"][1]):
        sys.exit(f"nothing written: the demo did not get there (frame {t}, titles {len(out)} bytes)")
    p = ROOT / "data/glenz"; p.mkdir(exist_ok=True)
    (p / "glenz.json").write_text(json.dumps(model(m))); (p / "titles.xz").write_bytes(lzma.compress(out, preset=9))
    print("faces, edges, shapes, titles:", (p / "glenz.json").stat().st_size, (p / "titles.xz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
