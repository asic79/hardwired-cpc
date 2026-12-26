; only for tools/test_hwcubes_z80.py: the renderer alone
        org   0x0100
        ds    37                  ; (nothing may depend on where the code lies)
        include "cubedraw.inc"
        include "cub_t.inc"
