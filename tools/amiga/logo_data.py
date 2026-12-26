#!/usr/bin/env python3
"""The big logo (Amiga 28600-30930) -> data/logo/logo.xz for tools/hwlogo.py: 250 lines of 256 pixels, 3 levels of grey each (0 black, 2 the ship's light grey, 3 white: ink 1 is the ship's blue and nothing else, so no ink
changes when it comes; the original has 8),
out of the recording (scratch: cache/ref: endl.py; numpy), so this runs only beside it.
    cd cache/ref; ../an/bin/python ../../tools/amiga/logo_data.py"""
import lzma
import pathlib
import sys

import numpy as np

sys.path.insert(0, ".")
ROOT = pathlib.Path(__file__).resolve().parents[2]; FRAME = 30500


def main():
    from endl import load
    a = load(28550)[1](FRAME).astype(int); assert (a[:255, :32] == 0xFFF).all() and (a[:255, 288:] == 0xFFF).all() and (a[:5] == 0xFFF).all()
    g = a[5:255, 32:288] >> 8; v = np.where(g < 5, 0, np.where(g < 13, 2, 3)).astype(np.uint8); d = v.tobytes(); (ROOT / "data/logo").mkdir(exist_ok=True)
    z = lzma.compress(d, preset=9 | lzma.PRESET_EXTREME); (ROOT / "data/logo/logo.xz").write_bytes(z); print(f"  the logo: {v.shape}, {len(z)} bytes")


if __name__ == "__main__":
    main()
