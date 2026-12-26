#!/usr/bin/env python3
"""The Amiga original's spray cube -> data/cube/cube.xz for tools/hwcube.py.
    cube_data.py MEMORY OUT.xz      MEMORY: the 512 KB at 0xC00000 during the part (Amiga frame 14300)

file: "HWC1"; the logo, 40 lines of 20 bytes (160 pixels); 1335 holes in the order in which
they open, u and v 0-62 (from the corner 1024, 1024; 30 units each, 31 is the middle)."""
import lzma
import struct
import sys

DOTS, HOLES, N = 0x27D8, 0x54F9A, 1335


def main():
    m = open(sys.argv[1], "rb").read(); at = [struct.unpack(">2h", m[DOTS + 4 * i:][:4]) for i in range(N)]
    x0, y0 = min(x for x, _ in at), min(y for _, y in at); assert max(x for x, _ in at) - x0 < 160 and max(y for _, y in at) - y0 < 40
    logo = bytearray(800)
    for x, y in at:
        logo[(y - y0) * 20 + (x - x0 >> 3)] |= 0x80 >> (x - x0 & 7)
    holes = [struct.unpack(">3h", m[HOLES + 6 * i:][:6]) for i in range(N)]; assert all(z == 1024 and x % 30 == y % 30 == 0 for x, y, z in holes)
    d = b"HWC1" + logo + bytes(v for x, y, _ in holes for v in (31 - x // 30, 31 - y // 30)); open(sys.argv[2], "wb").write(lzma.compress(d))
    print(f"  the logo at {x0}, {y0}; {len(d)} bytes, packed {len(lzma.compress(d))}")


if __name__ == "__main__":
    main()
