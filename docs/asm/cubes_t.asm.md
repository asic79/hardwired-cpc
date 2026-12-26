# cubes_t.asm - test wrapper for the glass cubes' drawing

It puts [cubedraw.inc](cubedraw.inc.md) without any option into a small binary of its own, for [test_hwcubes_z80.py](../../tools/test_hwcubes_z80.py) ([hwcubez]). It is not part of the demo.

## How it works

The origin is 0x0100. `ds 37` moves the code to an odd place, so that nothing can depend by accident on where it lies; what needs an alignment must ask for it. Then come `cubedraw.inc` and the tool's `cub_t.inc` (the orders `cub_ord` and the edges `c_edg`).

The test calls `c_tabs` once and `c_shape` for every shape of the timeline, with the shape's data at 0x3000 and `C_BUF` set to the buffer. It compares all 16 KB of the buffer at 0x4000 with the model in [hwcubes.py](../../tools/hwcubes.py), counts T states / 4, and checks that the code has not changed itself.

## Traps

The test asserts that the code ends below 0x3000.
