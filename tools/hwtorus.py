#!/usr/bin/env python3
"""[hwtorus]: Hardwired's dot torus: the numbers for src/hw/torus.asm, and a model.
    hwtorus.py          write build/tor_n.inc, tor_d.bin (before the assembly)
The original turns nothing: dot i of frame n is at (x(n + i), y(2n + i)), x and y two sums of two
sines, and its last five frames stay on, each in a bitplane.  With its curves the recording is met
pixel by pixel.  Here the curves are made when the part starts, 80 % of the size; a picture every
second frame, every K-th dot of it, and the last four pictures, a bitplane of mode 0 each, take
the K in turn: together they have the original's dots of one frame once."""
import math
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hwtoilet import plus  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
ORG = 0xF000                                  # its place in the twist scroller's page
K, N, TRAIL = 4, 704, 4
TEXT = f"{N} X {TRAIL} ({N * TRAIL})"
GO, T_IN, T_OUT, TB = 8288, 8320, 8768, 8295  # the twist scroller is over; the first picture; it leaves; the time of n = 0
ORD = 0, 2, 1, 3                              # the K-th dots' first, picture by picture
IN = 23, 20, 17, 14, 11, 9, 7, 5, 4, 3, 2, 1, 1                      # rows of characters (8 lines) below its place
OUT = 0, 1, 1, 2, 3, 4, 6, 8, 10, 12, 15, 18, 21, 25                 # .. above
T_END = T_OUT + 2 * len(OUT) - 2              # nothing is seen from here on
S1, SX, SY = 0x350, 0x3B4, 0x418              # the sines' steps, 65536 = a turn
PLANES = 0xC0, 0x0C, 0x30, 0x03               # mode 0: pen bits 0-3, both pixels
SHADES = 0xEFE, 0xABA, 0x787, 0x565           # new .. old
BG = 0x104
ROWS = 2                                      # the torus' first line is so many rows below the field's
NX = ((T_END - TB + N * K) // K + 18) // 16 * 16; NY = (2 * (T_END - TB) + N * K) // K + 3


def sine(mid, a): return bytes(int(round(mid - a * math.sin(2 * math.pi * (i + .5) / 256))) for i in range(256))


SINES = sine(52, 38.4), sine(28, 12.8), sine(63, 63), sine(21, 21)    # x (a pixel of mode 0; 28 = byte 14 the first), y


def fx(j): return SINES[0][(j * S1 & 65535) >> 8] + SINES[1][(j * SX & 65535) >> 8]
def fy(j): return SINES[2][(j * S1 & 65535) >> 8] + SINES[3][(j * SY & 65535) >> 8]


def dots(t):
    """-> {(x, line of the field's screen)} of the picture shown from time t on"""
    n = t - TB; j = n + ORD[n >> 1 & 3]; j = j & ~63 | j & 3      # (in steps of 16 dots: a page of x ends only between two times 16)
    return {(fx(j + K * i), 8 * ROWS + fy(j + n + K * i)) for i in range(N)}


def shift(t):
    """-> how many rows it is below (> 0) or above its place"""
    i = (t - T_IN) // 2
    return IN[i] if i < len(IN) else -OUT[(t - T_OUT) // 2] if t >= T_OUT else 0


def shown(t):
    """200 lines of 160 inks (12 bits), the picture of time t (even)"""
    o = [[BG] * 160 for _ in range(200)]; d = 8 * shift(t)
    for a in range(TRAIL - 1, -1, -1):
        if t - 2 * a >= T_IN:
            for x, y in dots(t - 2 * a):
                if 0 <= y + d < 200:
                    o[y + d][x] = SHADES[a]
    return o


def inks(u):
    """the 16 pens when plane u is the newest"""
    return [min((SHADES[(u - b) % 4], -((u - b) % 4)) for b in [min((b for b in range(4) if p >> b & 1), key=lambda b: (u - b) % 4)])[0] if p else BG for p in range(16)]


def main():
    d = b"".join(SINES) + b"".join(struct.pack("<16H", *map(plus, inks(u))) for u in range(4)) + bytes(IN) + bytes(-v & 255 if v < 25 else 25 for v in OUT)
    k = dict(TOR_K=K, TOR_N=N, TOR_NX=NX, TOR_NY=NY, TOR_GO=GO, TOR_IN=T_IN, TOR_OUT=T_OUT, TOR_END=T_END, TOR_TB=TB, TOR_NI=len(IN), TOR_NO=len(OUT), TOR_S1=S1, TOR_SX=SX, TOR_SY=SY, TOR_ROWS=ROWS, TOR_ORG=ORG, TOR_U0=(T_IN - TB >> 1) & 3)
    k.update({f"TOR_O{i}": v for i, v in enumerate(ORD)}); k.update({f"TOR_P{i}": v for i, v in enumerate(PLANES)})
    (B / "tor_n.inc").write_text("; tools/hwtorus.py\n" + "".join(f"{a} equ {v}\n" for a, v in k.items())); (B / "tor_d.bin").write_bytes(d)
    print(f"  the dot torus: {TEXT}; the curves {8 * NX} + {8 * NY} bytes of RAM, {len(d)} bytes of numbers; from {T_IN} to {T_END}")


if __name__ == "__main__":
    main()
