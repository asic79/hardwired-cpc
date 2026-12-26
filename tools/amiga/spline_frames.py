#!/usr/bin/env python3
"""The Amiga original's bouncing B-splines -> data/spline/spline.xz for
tools/hwspline.py.  Needs puae.py's core and numpy.
    spline_frames.py DISK1.adf DISK2.adf

Not pictures but the original's own numbers, read from its memory every frame:
the cube's 8 projected corners and the curve's 40 points (chip RAM), which it
draws one frame later.  The colours and the text are the picture's.

file: "HWS1"; the first frame, frames (words); a frame: 8 corners, 40 points (x,
y: words; no curve yet: all 0), the faces seen from the front (bits 0-5), the
curve's start bit (0-15; 16 = no curve), the inks of front edges, back edges,
curve (words); then the text's changes as in bobs_frames.py."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC, X0, TEXT_Y = 37, 20, 231          # as in bobs_frames.py
FRAMES, TEXT = (2738, 3228), (2742, 3228)
CORNERS, POINTS = 0x64704, 0x644AC
CX, CY = 20, 22                          # a point's place in the capture
FACES = [(0, 1, 2, 3, 0), (4, 7, 6, 5, 4), (0, 4, 5, 1, 0), (7, 3, 2, 6, 7), (7, 4, 0, 3, 7), (5, 6, 2, 1, 5)]


def line(p, q):
    """The blitter's line as the original sets it up (its error starts at half)."""
    (x0, y0), (x1, y1) = p, q
    if y1 < y0 or (y1 == y0 and x1 <= x0):
        x0, y0, x1, y1 = x1, y1, x0, y0
    dx, dy = abs(x1 - x0), y1 - y0; sx = 1 if x1 >= x0 else -1
    D, d = max(dx, dy), min(dx, dy); e = 2 * d - D >> 2; out = []
    for _ in range(D + 1):
        out.append((x0, y0)); s = e >= 0; e += d - D if s else d
        if dx >= dy:
            x0 += sx; y0 += s
        else:
            y0 += 1; x0 += sx * s
    return out


def front(c):
    """The faces the original draws in the bright colour, as bits."""
    f = 0
    for n, (a, b, d, *_) in enumerate(FACES):
        A, B, D = c[b], c[a], c[d]
        f |= ((B[1] - A[1]) * (A[0] - D[0]) < (B[0] - A[0]) * (A[1] - D[1])) << n
    return f


def edges(f):
    """-> {(a, b): seen from the front}"""
    e = {}
    for n, c in enumerate(FACES):
        for a, b in zip(c, c[1:]):
            k = min(a, b), max(a, b); e[k] = e.get(k, 0) | f >> n & 1
    return e


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_spline"))
    a.lib.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); chip = a.maps[0][2]
    first, black, out, text, last, mem = None, 0, [], [], None, None
    ink = [0x104] * 3; wrong = 0
    for f in range(2000, 9000):
        if first is not None and f - first + MUSIC >= FRAMES[0]:
            mem = C.string_at(chip + CORNERS, 32), C.string_at(chip + POINTS, 162)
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
        g = (im >> 4).astype(int); v = g[..., 0] << 8 | g[..., 1] << 4 | g[..., 2]
        c = [struct.unpack_from(">2h", mem[0], 4 * i) for i in range(8)]
        p = [struct.unpack_from(">2h", mem[1], 4 * i) for i in range(40)] if mem[1][160:] == b"\x45\x6E" else [(0, 0)] * 40
        s = front(c); L = np.zeros((287, 400), int)
        for (i, j), k in edges(s).items():
            for x, y in line(c[i], c[j]):
                if 0 <= x < 320 and 0 <= y < 210:
                    L[y + CY, x + CX] |= 4 if k else 2
        cv = [q for i, j in zip(p, p[1:]) for q in line(i, j)] if any(map(any, p)) else []
        cls = np.where(L >= 4, 1, np.where(L == 2, 2, 0))
        fld = v[17:230, 20:340]; best = (1 << 30, 16)
        for k in range(17 if cv else 0):
            M = np.zeros((287, 400), int)
            for x, y in cv:
                if (x & 15) + k <= 15:
                    M[y + CY, x + k + CX] = 1
            q = ((cls > 0) | (M > 0))[17:230, 20:340]
            n = int((q != (fld != 0x104)).sum())
            if n < best[0]:
                best = n, k, M
        k = best[1]
        if cv and k < 16:
            cls = np.where((best[2] > 0) & (cls != 1), 3, cls)
        got = cls[17:230, 20:340]
        for n in (1, 2, 3):
            q = fld[got == n]
            ink[n - 1] = int(np.bincount(q).argmax()) if q.size else 0x104 if n < 3 or not cv else ink[n - 1]
        bad = int((np.array([0x104] + ink)[got] != fld).sum()); wrong += bad
        if bad:
            print("  frame", t, "pixels unlike the original's:", bad)
        out.append(struct.pack("<96h", *[z for q in c + p for z in q]) + struct.pack("<BB3H", s, k, *ink))
        if TEXT[0] <= t < TEXT[1]:
            p = g[TEXT_Y:TEXT_Y + 40, X0:X0 + 320, 1].astype(np.uint8)
            if last is None:
                last = p.copy()
            d = p != last
            for y0 in (3, 15, 27):
                e = d[y0:y0 + 8]
                if e.any():
                    x = np.nonzero(e.any(0))[0]; l, r = x[0] // 4, x[-1] // 4 + 1
                    q = p[y0:y0 + 8, l * 4:r * 4]
                    text.append(struct.pack("<H4B", t, l, y0, r - l, 8) + (q[:, ::2] << 4 | q[:, 1::2]).tobytes())
            last = p
    blob = b"HWS1" + struct.pack("<HH", FRAMES[0], len(out)) + b"".join(out) + struct.pack("<H", len(text)) + b"".join(text)
    p = ROOT / "data/spline"; p.mkdir(exist_ok=True)
    (p / "spline.xz").write_bytes(lzma.compress(blob, preset=9))
    print(len(out), "frames,", wrong, "pixels wrong in all,", len(text), "changes of the text,", (p / "spline.xz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
