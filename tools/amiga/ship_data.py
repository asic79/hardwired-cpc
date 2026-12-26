#!/usr/bin/env python3
"""The ship of the still pictures (Amiga 26200-28240, 29200-30040) -> data/ship/ship.xz for tools/hwship.py: the original's polygons in its two drawing orders (points, the
first one again; colour) and, for every frame in which they change, the 33 projected points.  Out of the Amiga's memory (scratch: cache/ref: ship26200.bin,
lat2/ship_24950.npy, ship_28550.npy; numpy), so this runs only beside them.
    cd cache/ref; ../an/bin/python ../../tools/amiga/ship_data.py"""
import json
import lzma
import pathlib
import struct

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]; FIRST = 24951; SCENES = [("hangar", 26200, 26780), ("castle", 27056, 27841), ("machine", 27842, 28245), ("logo", 29200, 30040)]
AT, POINTS = (0x2E3D4 - 0x2E300) // 2, 33                # C2E3D4: x, y, z, 0


def main():
    d = pathlib.Path("ship26200.bin").read_bytes(); w = lambda a: struct.unpack_from(">h", d, a)[0]; o = {}; a = 0x2D812
    for k in "AB":
        o[k] = []
        while w(a) != 0x456E:
            v = []
            while w(a) >= 0: v.append(w(a)); a += 2
            o[k].append([v, w(a + 2)]); a += 4
        a += 2
    o["scenes"] = {}
    for n, f0, f1 in SCENES:
        first = 28551 if n == "logo" else FIRST; m = np.load(f"lat2/ship_{first - 1}.npy")[:, AT:AT + 4 * POINTS].astype(int)
        l = []; last = None
        for f in range(f0, f1):
            p = m[f - first].reshape(POINTS, 4)[:, :2].tolist()
            if p != last: l.append([f, p]); last = p
        o["scenes"][n] = dict(first=f0, last=f1, points=l); print(f"  {n}: {len(l)} places in {f1 - f0} frames")
    z = lzma.compress(json.dumps(o, separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME); (ROOT / "data/ship").mkdir(exist_ok=True); (ROOT / "data/ship/ship.xz").write_bytes(z); print(f"  data/ship/ship.xz: {len(z)} bytes")


if __name__ == "__main__":
    main()
