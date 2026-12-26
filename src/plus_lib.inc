; plus_lib.inc - CPC Plus helpers: asic_unlock, rm_set /
; cfg_set, crtc_init.  Constants: src/plus.inc.

; ---- the ASIC unlock: 17 bytes to the CRTC select port (0xBCxx)
asic_unlock:
        ld    bc,0xBC00
        ld    hl,au_seq
        ld    e,17
au_l:   ld    a,(hl)
        out   (c),a
        inc   hl
        dec   e
        jr    nz,au_l
        ret
au_seq: defb  0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE

; ---- RMR2 / RAM configuration writes (A = the value)
rm_set:
cfg_set:
        push  bc
        ld    bc,GA_PORT
        out   (c),a
        pop   bc
        ret

; ---- the CRTC: a standard 50 Hz PAL frame, screen at 0xC000 (R12 = 0x30)
crtc_init:
        ld    hl,ci_tab
        ld    e,0
ci_l:   ld    bc,0xBC00
        out   (c),e
        ld    a,(hl)
        inc   b
        out   (c),a
        inc   hl
        inc   e
        ld    a,e
        cp    14
        jr    nz,ci_l
        ret
ci_tab: defb  63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
