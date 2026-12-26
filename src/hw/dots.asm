; dots.asm - page 76: the ball of dots over the chequered valley (tools/hwdots.py).  It comes from valley.asm when the metal balls'
; last step is made; the valley's raster interrupt (stars.asm's RAM code: 0xB100-0xB3FF, 0xBC00-0xBF7F) stays.
; 179 dots, 25 Hz, reckoned and drawn anew each time into 8 sprites nobody sees; the other 8 show the last one and move at 50 Hz.
; The ASIC stays at 0x4000 all the time: the dots go straight into the sprites.
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "val_n.inc"
        include "dot_n.inc"
        include "val_h.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
D_TY    equ   0xA000              ; the sums' tables: Yu, Yv, Zu, Zv, Xv; the cube's from + 64
D_TZ    equ   0xA200
D_TX    equ   0xA400
D_LIM   equ   0xA500              ; column (eighths) -> the floor
D_VT    equ   0xA600              ; line (quarters) -> page, low byte; page of the other sprites
D_VL    equ   0xA700
D_VU    equ   0xA800
D_UT    equ   0xA900              ; column -> low byte, page
D_VAR   equ   0xAB00
D_FLOOR equ   7                   ; bytes of d_dot that look at the floor

        org   0xC000
        ld    sp,0x9DFE
        ei
        ld    hl,di_var
        ld    de,D_VAR
        ld    bc,di_e - di_var
        ldir
        ld    hl,d_look
        ld    de,D_VT
        call  s_unz               ; (four pages; then the third to its place)
        ld    hl,D_VT + 0x3FF
        ld    de,D_VT + 0x4FF
        ld    bc,0x200
        lddr
        ld    hl,D_VT
        ld    de,D_VU
di_1:   ld    a,(hl)
        add   a,8
        ld    (de),a
        inc   e
        inc   l
        jr    nz,di_1
        call  d_put
di_2:   halt                      ; the balls' last step is on
        ld    hl,(G_T)
        ld    de,-(DOT_T0 - 1)
        add   hl,de
        jr    nc,di_2
        di
        ld    a,DOT_PAGE
        ld    (wf_pg),a
        ld    hl,d_sw
        ld    (wf_nc),hl
        xor   a                   ; the balls' bank goes (else the frame's work puts it back, and the ASIC away)
        ld    (S_CFG),a
        call  bank_out
        ei
; ---- picture after picture
d_loop: ld    a,(D_RDY)           ; the last one is on: its sprites, and two frames
        or    a
        jr    nz,d_loop
        ld    hl,(D_T)
        ld    b,DOT_ST
        ld    de,-DOT_TB
        add   hl,de
        jr    nc,dl_1
        ld    de,DOT_TB - DOT_TC
        add   hl,de
        jr    c,dl_1
        ld    b,DOT_SB
dl_1:   ld    hl,(G_T)            ; when it is to be seen
        ld    c,b
        ld    b,0
        add   hl,bc
        ld    (D_T),hl
        ld    de,-DOT_TE
        add   hl,de
        jr    c,d_end
        call  d_make
        ld    a,1
        ld    (D_RDY),a
        jr    d_loop
d_end:  halt                      ; the hand: in valley.asm's page
        ld    hl,(G_T)
        ld    de,-DOT_TE
        add   hl,de
        jr    nc,d_end
        ld    hl,h_go
        push  hl
        ld    a,VAL_PAGE
        di
        ld    (S_PAGE),a
        jp    map_page

; ---- the picture for frame D_T
d_make: ld    ix,D_PP             ; where it will be
dm_1:   ld    l,(ix+0)
        ld    h,(ix+1)
        ld    de,(D_T)
        or    a
        sbc   hl,de
        jr    nc,dm_2
        call  d_adv
        jr    dm_1
dm_2:   call  d_floor
        ld    hl,(D_T)            ; the angle: frames modulo 90
        ld    de,-(DOT_PH - 90)   ; (from T_0 on)
        add   hl,de
        ld    de,-720
dm_3:   add   hl,de
        jr    c,dm_3
        sbc   hl,de
        ld    de,-90
dm_4:   add   hl,de
        jr    c,dm_4
        sbc   hl,de
        ld    de,d_ang            ; its factors -> D_F: Yu, Yv, Zv, Zu, Xv
        add   hl,de
        ld    bc,90
        ld    a,(hl)
        ld    (D_F),a
        add   hl,bc
        ld    a,(hl)
        ld    (D_F + 1),a
        add   hl,bc
        ld    a,(hl)
        ld    (D_F + 2),a
        add   hl,bc
        ld    a,(hl)
        ld    (D_F + 3),a
        ld    c,45
        add   hl,bc
        ld    a,(hl)
        ld    (D_F + 4),a
        ld    hl,(D_T)
        ld    de,-DOT_TB
        add   hl,de
        jr    nc,dm_ball
        ex    de,hl
        ld    hl,DOT_TB - DOT_TC
        add   hl,de
        jr    nc,dm_mix
        ld    hl,D_F
        ld    c,120
        call  d_tab1
        call  d_clr
        ld    bc,0x0110
        jp    d_cube
dm_ball: ld   hl,D_F
        call  d_tab0
        call  d_clr
        ld    bc,0x0110
        jp    d_ball
; the change: both shapes' tables, each its share; a dot is the sum
dm_mix: ld    hl,d_shr
        add   hl,de
        add   hl,de
        ld    a,(hl)
        push  hl
        call  d_scal
        call  d_tab0
        pop   hl
        inc   hl
        ld    a,(hl)
        call  d_scal
        ld    c,0
        call  d_tab1
        call  d_clr
        ld    iy,d_both
        ld    ixl,DOT_N
        MACRO TWO N               ; DE += a level's two entries
        ld    l,(iy+N)
        ld    a,(hl)
        add   a,e
        ld    e,a
        inc   h
        ld    a,(hl)
        add   a,d
        ld    d,a
        dec   h
        ENDM
dx_1:   ld    h,D_TY >> 8
        ld    l,(iy+0)
        ld    e,(hl)
        inc   h
        ld    d,(hl)
        dec   h
        TWO   3
        ld    h,D_TZ >> 8
        TWO   1
        TWO   4
        ld    h,D_TX >> 8
        ld    l,(iy+2)
        ld    a,(hl)
        add   a,d
        ld    l,(iy+5)
        add   a,(hl)
        ld    bc,6
        add   iy,bc
        ld    bc,0x0110
        call  d_dot
        dec   ixl
        jp    nz,dx_1
        ret

; the tables of the ball, of the cube, from five factors at HL (C: what is added to the lines' and columns' sum by the cube's)
d_tab0: ld    (D_FP),hl
        ld    c,0
        ld    hl,D_TY
        ld    a,0
        call  d_ix
        call  d_t0
        ld    hl,D_TY + 256
        ld    a,1
        call  d_ix
        call  d_t0
        ld    hl,D_TX
        ld    a,4
        call  d_ix
        call  d_t0
        ld    c,120
        ld    hl,D_TZ + 256
        ld    a,2
        call  d_ix
        call  d_t0z
        ld    hl,D_TZ
        ld    a,3
        call  d_ix
        jp    d_t0z
d_tab1: ld    (D_FP),hl
        push  bc
        ld    c,0
        ld    hl,D_TY + 64
        ld    a,0
        call  d_ix
        call  d_t1
        ld    hl,D_TY + 256 + 64
        ld    a,1
        call  d_ix
        call  d_t1
        ld    hl,D_TX + 64
        ld    a,4
        call  d_ix
        call  d_t1
        pop   bc
        ld    hl,D_TZ + 256 + 64
        ld    a,2
        call  d_ix
        call  d_t1z
        ld    hl,D_TZ + 64
        ld    a,3
        call  d_ix
        jp    d_t1z
d_ix:   push  hl                  ; IX = the squares' middle + factor A
        ld    hl,(D_FP)
        ld    e,a
        ld    d,0
        add   hl,de
        ld    a,(hl)
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        ld    ix,d_squ + 256
        add   ix,de
        pop   hl
        ret
; the five factors x A / 256 -> D_G, HL there
d_scal: ld    c,a
        ld    de,D_F
        ld    b,5
ds_1:   push  bc
        ld    a,(de)
        push  af
        or    a
        jp    p,ds_2
        neg
ds_2:   ld    h,a                 ; H x C
        push  de
        ld    e,c
        ld    d,0
        ld    l,d
        DUP   8
        add   hl,hl
        jr    nc,$ + 3
        add   hl,de
        EDUP
        pop   de
        pop   af
        rla
        ld    a,h
        jr    nc,ds_3
        neg
ds_3:   ld    hl,D_G - D_F
        add   hl,de
        ld    (hl),a
        inc   de
        pop   bc
        djnz  ds_1
        ld    hl,D_G
        ret
        include "dot_t.inc"

; a place goes a frame on: IX -> frame, what comes next, x, y + 40
d_adv:  ld    l,(ix+0)
        ld    h,(ix+1)
        inc   hl
        ld    (ix+0),l
        ld    (ix+1),h
        ld    de,-(DOT_WA + 1)
        add   hl,de
        jr    c,da_1
        inc   (ix+5)              ; it falls
        ret
da_1:   ld    de,DOT_WA - DOT_WB
        add   hl,de
        ret   nc                  ; it hangs
        ld    l,(ix+2)
        ld    h,(ix+3)
        ld    e,(hl)
        inc   hl
        ld    (ix+2),l
        ld    (ix+3),h
        ld    a,e
        rrca
        rrca
        rrca
        rrca
        and   15
        sub   8
        add   a,(ix+4)
        ld    (ix+4),a
        ld    a,e
        and   15
        sub   8
        add   a,(ix+5)
        ld    (ix+5),a
        ret

; the floor under the picture: only if a dot can reach it
d_floor: ld   a,(ix+5)            ; the line of the picture's top + 1
        sub   39
        ld    c,a
        ld    a,(ix+4)
        srl   a
        ld    e,a
        ld    d,0
        ld    hl,d_grd
        add   hl,de
        push  hl
        ld    e,2
        add   hl,de
        ld    a,(hl)
        ld    e,25
        add   hl,de
        cp    (hl)
        jr    c,df_1
        ld    a,(hl)
df_1:   pop   hl
        ld    b,a
        ld    a,c
        cp    0xD0                ; (above the screen)
        jr    nc,df_no
        ld    a,b
        sub   c
        jr    c,df_3
        cp    56
        jr    c,df_3
df_no:  xor   a
        ld    (D_NFL),a
        jr    d_put
df_3:   ld    de,27               ; columns 27 .. 2: there are no dots beside them
        add   hl,de
        ld    (D_SP),sp
        ld    sp,D_LIM + 28 * 8
        ld    b,26
df_4:   ld    a,(hl)
        dec   hl
        sub   c
        jr    nc,df_5
        xor   a
df_5:   cp    60
        jr    c,df_6
        ld    a,60
df_6:   add   a,a
        add   a,a
        ld    d,a
        ld    e,a
        DUP   4
        push  de
        EDUP
        djnz  df_4
        ld    sp,(D_SP)
        ld    a,1
        ld    (D_NFL),a
; d_dot into RAM: with or without the floor, for the sprites nobody sees
d_put:  ld    a,(D_ON)
        xor   64
        ld    c,a                 ; which
        ld    a,(D_NFL)
        ld    hl,(D_ONFL)
        cp    l
        ld    (D_ONFL),a
        jr    z,dp_1
        ld    hl,d_src
        or    a
        jr    nz,dp_2
        ld    hl,d_src + D_FLOOR
dp_2:   push  bc
        ld    de,d_dot
        ld    bc,d_srce - d_src
        ldir
        pop   bc
        ld    a,(D_NFL)
dp_1:   or    a
        ld    hl,d_dot + 2
        jr    z,dp_3
        ld    hl,d_dot + 2 + D_FLOOR
dp_3:   bit   6,c
        ld    de,0x2400 + (D_VT >> 8)
        jr    z,dp_4
        ld    de,0x2500 + (D_VU >> 8)
dp_4:   ld    (hl),e
        inc   hl
        inc   hl
        ld    (hl),d              ; INC H or DEC H: to the low byte
        ret
d_src:  ld    h,D_LIM >> 8        ; A = line, E = column: a dot there; not below the floor
        ld    l,e
        cp    (hl)
        jr    c,$ + 3
        ld    a,(hl)
        assert $ - d_src = D_FLOOR
        ld    l,a
        ld    h,D_VT >> 8
        ld    d,(hl)
        inc   h
        ld    a,(hl)
        ld    l,e
        ld    h,D_UT >> 8
        add   a,(hl)
        ld    e,a
        inc   h
        ld    a,(hl)
        add   a,d
        ld    h,a
        ld    l,e
        jp    m,d_slow            ; it is on two sprites, or four
        ld    a,l
        include "dot_f.inc"
d_srce:
d_slow: and   0x0F
        or    0x40
        ld    h,a
        ld    d,d_jump >> 8
        ex    de,hl
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
        jp    (hl)
        include "dot_v.inc"
d_clr:  ld    a,(D_ON)            ; the sprites nobody sees: empty
        ld    h,0x48
        bit   6,a
        jr    z,dc_1
        ld    h,0x40
dc_1:   ld    a,(D_NEW)           ; the first time all of it: the metal balls' are there
        or    a
        ld    a,0
        jp    nz,dc_2
        include "dot_c.inc"
dc_2:   ld    l,a
        ld    b,64
dc_3:   DUP   31
        ld    (hl),a
        inc   l
        EDUP
        ld    (hl),a
        inc   hl
        djnz  dc_3
        ld    hl,D_NEW
        dec   (hl)
        ret
d_ball:
        include "dot_0.inc"
d_cube:
        include "dot_1.inc"

; ---- every frame at line 255, the ASIC at 0x4000
d_sw:   ld    hl,0                ; above the valley: all black
        ld    (ASIC_PAL),hl
        ld    (ASIC_PAL + 2),hl
        ld    (ASIC_PAL + 4),hl
        ld    (ASIC_PAL + 6),hl
        ld    (ASIC_BORDER),hl
        ld    hl,(G_T)            ; its inks: they fade at the end
        ld    de,-(DOT_TF - 1)
        add   hl,de
        ld    a,0
        jr    nc,dw_1
        ld    a,h
        or    a
        ld    a,8
        jr    nz,dw_1
        cp    l
        jr    c,dw_1
        ld    a,l
dw_1:   ld    hl,D_OUT
        cp    (hl)
        jr    z,dw_1b
        ld    (hl),a
        add   a,a
        ld    c,a
        add   a,a
        add   a,c
        ld    c,a
        ld    b,0
        ld    hl,d_pal
        add   hl,bc
        ld    de,ASIC_SPRPAL
        DUP   6
        ldi
        EDUP
dw_1b:  ld    ix,D_PS             ; where it is now
dw_2:   ld    l,(ix+0)
        ld    h,(ix+1)
        ld    de,(G_T)
        or    a
        sbc   hl,de
        jr    nc,dw_3
        call  d_adv
        jr    dw_2
dw_3:   ld    a,(D_RDY)           ; a new picture: the other eight
        or    a
        jr    z,dw_5
        ld    hl,(G_T)
        ld    de,(D_T)
        or    a
        sbc   hl,de
        jr    c,dw_5
        ld    a,h
        or    l
        jr    z,dw_4
        ld    hl,D_LATE
        inc   (hl)
dw_4:   xor   a
        ld    (D_RDY),a
        inc   a
        ld    (D_ANY),a
        ld    (D_SWP),a
        ld    a,(D_ON)
        xor   64
        ld    (D_ON),a
dw_5:   ld    a,(D_ANY)
        or    a
        jr    z,dw_off
        ld    a,(D_OUT)
        cp    8
        jr    z,dw_off
        ld    l,(ix+4)
        ld    h,0
        add   hl,hl
        ld    b,h
        ld    c,l                 ; BC x
        ld    a,(D_ON)
        ld    l,a
        ld    h,ASIC_SPR >> 8
        call  dw_col
        ld    a,c
        add   a,64
        ld    c,a
        jr    nc,$ + 3
        inc   b
        ld    a,(D_ON)
        add   a,8
        ld    l,a
        call  dw_col
        ld    a,(D_SWP)
        or    a
        ret   z
        xor   a
        ld    (D_SWP),a
        ld    a,(D_ON)            ; these on, four times as wide; the others off
        ld    e,13
        call  dw_mag
        ld    a,(D_ON)
        xor   64
        ld    e,0
dw_mag: add   a,4
        ld    l,a
        ld    h,ASIC_SPR >> 8
        ld    b,8
dw_9:   ld    (hl),e
        ld    a,l
        add   a,8
        ld    l,a
        djnz  dw_9
        ret
dw_off: ld    e,0                 ; nothing yet, or no more: the metal balls', the dots' go
        xor   a
        call  dw_mag
        ld    a,64
        jr    dw_mag
dw_col: ld    a,(ix+5)            ; four sprites, one below the other: x = BC, from HL on
        sub   40
        ld    e,a
        sbc   a,a
        ld    d,a
        DUP   4
        ld    (hl),c
        inc   l
        ld    (hl),b
        inc   l
        ld    (hl),e
        inc   l
        ld    (hl),d
        ld    a,l
        add   a,13
        ld    l,a
        ld    a,e
        add   a,16
        ld    e,a
        jr    nc,$ + 3
        inc   d
        EDUP
        ret

d_look: incbin "dot_l.zx"
d_ang:  incbin "dot_a.bin"
d_shr:  incbin "dot_b.bin"
d_both: incbin "dot_m.bin"
d_way:  incbin "dot_w.bin"
d_grd:  incbin "dot_g.bin"
        ds    32,144
d_pal:  incbin "dot_p.bin"
d_squ:  incbin "dot_s.bin"

di_var: disp  D_VAR
D_T:    defw  0                   ; the frame the picture that is made is for
D_PS:   defw  DOT_T0,d_way        ; the place now: frame, what comes next, x, y + 40
        defb  DOT_X,DOT_Y
D_PP:   defw  DOT_T0,d_way        ; the place when the picture will be on
        defb  DOT_X,DOT_Y
D_RDY:  defb  0                   ; a picture waits
D_ON:   defb  64                  ; the sprites that are on: 0 or 64
D_ANY:  defb  0
D_SWP:  defb  0                   ; the other eight are to be shown
D_LATE: defb  0
D_NEW:  defb  2                   ; sprites that are still to be emptied
D_NFL:  defb  0                   ; the floor: is it looked at; does d_dot
D_ONFL: defb  0xFF
D_OUT:  defb  0xFF                   ; how dark: 8 - gone
D_FP:   defw  0
D_SP:   defw  0
D_F:    defs  5
D_G:    defs  5
d_dot:
        ent
di_e:
        display "dots.asm: ",/D,$ - 0xC000," bytes"
        assert $ <= 0x10000
