# ship_t.asm - the ship's renderer alone, for a test

Not part of the demo. It assembles [cubedraw.inc](cubedraw.inc.md) with `LIGHT` and `SHIP` defined and the addresses of [ship_s.inc](ship_s.inc.md), starting at `org 0`, and nothing else.

## How it works

`tools/test_hwship_z80.py` assembles this file into a raw binary with a symbol file. It copies the three blocks `sh_c1`, `sh_c2` and `sh_c3` to the addresses they are written for (`SH_C1`, `SH_C2`, `SH_T`), as [ship.asm](ship.asm.md) does at run time. Then it calls `c_tabs` once a scene and `c_shape` for every shape in a Z80 emulator, compares all bytes of the buffer with the model in `tools/hwship.py`, checks that the clean picture has not changed, and counts the time.

## Traps

- The blocks are assembled with `disp`: their labels are run addresses, not places in the binary. The labels `sh_c1` to `sh_ce` stand outside and tell where the blocks are in the file.
- `cubedraw.inc` includes `ship_l.inc` (the table `c_lut`), which `tools/hwship.py` writes. The converter must have run.
- `ship_t.inc` is something else: the generated tables of `ship.asm`.
