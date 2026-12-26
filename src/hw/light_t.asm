; only for tools/test_hwlight_z80.py: the renderer and the data's unpacking
        define LIGHT
        org   0x0100
        ds    37                  ; (nothing may depend on where the code lies)
        include "cubedraw.inc"
        include "light_l.inc"
