#!/usr/bin/env python3
"""Hardwired's hand with the sponge that wipes the chequered valley away, for src/hw/hand.asm (in valley.asm's page), and a model of it.
One still picture of 14 inks on all 16 sprites, moved at 50 Hz along the original's way: the hand 14 of them, twice as high (a line for
two), the arm two, four times as wide and high.  The valley goes in cells of 4 x 2 pixels, each when the original's is under the hand:
a table of times that is looked through again and again.  data/valley/hand.xz: the picture, the way, the cells' frames."""
import functools
import json
import lzma
import pathlib
import sys

import hwvalley as V
import zxpack

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
T_0, ROWS = 15443, 54
T_GONE = T_0 + 512                             # it has left the screen
G_0 = 15600                                    # the cells' times: (frame - G_0) / 2
PARTS = [(2, 0, 3), (0, 32, 4), (0, 64, 4), (8, 96, 3)]      # x, y in the picture, sprites
ARM = 8, 128                                   # ... of the arm's two


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/valley/hand.xz").read_bytes()))


@functools.lru_cache(None)
def inks(): return sorted({c for r in data()["hand"] for c in r if c})


def pen(c): return inks().index(c) + 1 if c else 0


def mix(a, b):
    """Two pixels as one: the nearest ink to their mean"""
    if not a or not b or a == b: return pen(a or b)
    m = [((a >> s & 15) + (b >> s & 15)) / 2 for s in (8, 4, 0)]
    return 1 + min(range(len(inks())), key=lambda i: sum(w * ((inks()[i] >> s & 15) - v) ** 2 for w, s, v in zip((2, 4, 3), (8, 4, 0), m)))


@functools.lru_cache(None)
def sprites():
    """-> [(x, y in the picture, magnification register, 16 x 16 pens)]"""
    h = data()["hand"]; o = []; used = set()
    for x, y, n in PARTS:
        for i in range(n):
            q = [[mix(h[y + 2 * r][x + 16 * i + c], h[y + 2 * r + 1][x + 16 * i + c]) if x + 16 * i + c < 64 else 0 for c in range(16)] for r in range(16)]; o.append((x + 16 * i, y, 10, q))
            used |= {(y + r, x + 16 * i + c) for r in range(32) for c in range(16)}
    assert all((r, c) in used for r in range(128) for c in range(64) if h[r][c]), [(r, c) for r in range(128) for c in range(64) if h[r][c] and (r, c) not in used][:9]
    a, x = data()["arm"], ARM[0]; row = [mix(a[x + 2 * c], a[x + 2 * c + 1]) for c in range(16)]; ring = data()["ring"][2]; band = [mix(ring[x + 2 * c], ring[x + 2 * c + 1]) for c in range(16)]
    return o + [(x, ARM[1], 15, [band] + [row] * 15), (x, ARM[1] + 64, 15, [row] * 16)]


def place(t): return data()["way"][t - T_0] if T_0 <= t < T_GONE else None
def time(r, c): return (data()["gone"][r][c] - G_0) // 2          # (from 1 on)


def valley(step):
    """-> the valley's 108 lines of 320 inks when all the cells up to STEP are gone"""
    l = V.overlay(T_0); return [[0 if time(y >> 1, x >> 2) <= step else v for x, v in enumerate(l[V.TOP + y])] for y in range(108)]


def main():
    s = sprites(); g = lambda c: bytes(((c >> 4 & 0xF0) | c & 15, c >> 4 & 15)); at = 0; z = []; i = 0
    for n in [p[2] for p in PARTS] + [2]: z.append(zxpack.encode(bytes(v for q in s[i:i + n] for r in q[3] for v in r))); i += n
    t = bytes(time(r, c) for r in range(ROWS) for c in range(80)); assert min(t) >= 1 and max(t) < 255; w = zxpack.encode(t); z.append(w)
    p = data()["way"]; d = bytes([0] + [b[0] - a[0] & 255 for a, b in zip(p, p[1:])] + [0] + [b[1] - a[1] & 255 for a, b in zip(p, p[1:])]); y = zxpack.encode(d); z.append(y); (B / "hnd_d.bin").write_bytes(b"".join(z)); names = "h_p0 h_p1 h_p2 h_p3 h_p4 h_gone h_way".split(); c = ""
    for n, q in zip(names, z): c += f"{n:9}equ   h_dat + {at}\n"; at += len(q)
    c += "".join(f"{k:9}equ   {v}\n" for k, v in dict(HND_T0=T_0, HND_TE=T_GONE, HND_G0=G_0, HND_X=p[0][0] & 0xFFFF, HND_Y=p[0][1]).items())
    (B / "hnd_n.inc").write_text(c); (B / "hnd_i.bin").write_bytes(b"".join(g(q) for q in inks()))
    (B / "hnd_s.inc").write_text("".join(f"        defw  {2 * a & 0xFFFF},{b}\n        defb  {m}\n" for a, b, m, _ in s))
    (B / "hnd_r.inc").write_text("".join(f"        defw  {V.address(2 * r)}\n" for r in range(ROWS)))
    print("  the hand:", len(inks()), "inks, packed", [len(q) for q in z], "=", at, "bytes; the valley's last cell goes in step", max(t))


if __name__ == "__main__":
    sys.exit(main())
