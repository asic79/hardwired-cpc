# light_t.asm - test wrapper for the light cubes' drawing

It puts [cubedraw.inc](cubedraw.inc.md) with the option `LIGHT` into a small binary of its own, for [test_hwlight_z80.py](../../tools/test_hwlight_z80.py) ([hwlightz]). It is not part of the demo.

## How it works

The origin is 0x0100. `ds 37` moves the code to an odd place, so that nothing can depend by accident on where it lies. Then come `cubedraw.inc` and the tool's `light_l.inc` with the page `c_lut` (table and pen -> colour byte).

The test calls `c_tabs` once. For every shape it writes the finished record of [hwlight.py](../../tools/hwlight.py) into page (`C_PGN`), sets `C_ED` and `C_BUF`, calls `c_shape`, and compares all 16 KB of the buffer with the model.

The comment in the source also names the data's unpacking. That code (`l_rec`, `l_dec`) is not in this file: the test runs it from the assembled [light.asm](light.asm.md).
