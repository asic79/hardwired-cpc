; light.asm - page 79 (its data goes on in page 80): the light cubes (tools/hwlight.py).  A small cube turns round a big one and throws shadows on it;
; the light is a ball.  The shapes are drawn live (cubedraw.inc, LIGHT) into the two buffers the glass cubes had, 2 - 8 frames each (the tool's timeline);
; the ball is a hardware sprite and moves 50 times a second.  Two packed streams are unpacked a shape at a time: the coordinates, the rest.
; cubes.asm comes here when its cubes are gone: the floor is still there, until LIG_GO.
        define LIGHT
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "light_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
LIG_PAGE equ  79
LIG_P2  equ   80
LIG_GO  equ   18752 - 1           ; the floor goes
PAL     equ   ASIC_PAL
LI_RAM  equ   0xB500              ; what has to be in RAM (the glass cubes' raster part was there)
LI_XY   equ   0xB4A0              ; a shape's coordinates as they come
LI_HIS  equ   0x5400              ; the unpacked history: bank 4, bank 5
MAXXY   equ   72                  ; the longest of both kinds
MAXREC  equ   220
MAG     equ   9                   ; x2, y1: an Amiga pixel

        org   0xC000
l_go:   ld    sp,0x9DFE
        di
        ld    a,LIG_PAGE
        ld    (S_PAGE),a
        call  map_page
        ei
lg_1:   halt
        ld    hl,(G_T)
        ld    de,-LIG_GO
        add   hl,de
        jr    nc,lg_1
        di                        ; from the next line 255 on this part's picture: l_fr puts the RAM's part there
        ld    a,LIG_PAGE
        ld    (wf_pg),a
        ld    hl,l_fr
        ld    (wf_nc),hl
        ld    hl,l_wk
        ld    (wf_wc),hl
        ld    a,0xFF              ; (not there yet)
        ld    (LI_PH),a
        ei
lg_2:   halt
        ld    a,(LI_PH)           ; the ball's pictures, one a frame
        cp    5
        jr    nz,lg_2
        call  c_tabs
        ld    hl,C_PTS
        xor   a
        ld    b,64
lg_3:   ld    (hl),a
        inc   l
        djnz  lg_3
; ---- shape after shape
l_1:    call  l_rec
        ld    a,(C_BUF)           ; buffer 0 at 0x4000: 0xC3, buffer 1: 0xC0
        or    a
        ld    a,0xC3
        jr    z,$ + 4
        ld    a,0xC0
        call  l_cfg
        ld    a,(C_PGN)
        ld    (LI_PG),a
        call  c_shape
        ld    a,1
        ld    (LI_RDY),a
        ld    hl,C_BUF
        xor   (hl)
        ld    (hl),a
l_2:    halt                      ; until it is on the screen
        ld    a,(LI_RDY)
        or    a
        jr    nz,l_2
        ld    a,(LI_PG)           ; the next one's time
        ld    h,a
        ld    l,1
        ld    e,(hl)
        ld    d,0
        ld    hl,(LI_NXT)
        add   hl,de
        ld    (LI_NXT),hl
        ld    hl,(LI_CNT)
        dec   hl
        ld    (LI_CNT),hl
        ld    a,h
        or    l
        jr    nz,l_1
        ld    hl,0xC000           ; the ship's pictures (ship.asm): R1 is 32, R2 42, the buffers are empty
        push  hl
        ld    a,63
        di
        ld    (S_PAGE),a
        jp    map_page

; ---- the next shape's data into page (C_PGN), as cubedraw.inc wants it (tools/hwlight.py: record)
l_rec:  ld    iy,LI_SA
        call  l_dec
        ld    l,(iy+12)
        ld    h,(iy+13)
        ld    de,LI_XY
        ld    bc,MAXXY
        ldir
        ld    iy,LI_SB
        call  l_dec
        ld    l,(iy+12)
        ld    h,(iy+13)
        ld    a,(C_PGN)
        ld    d,a
        ld    e,1
        ld    a,(hl)              ; so many points
        inc   hl
        ld    ixh,a
        ld    bc,11               ; frames, colours, how many edges
        ldir
        dec   e
        ld    a,(de)
        ld    c,a
        add   a,a
        add   a,c
        ld    c,a                 ; 3 bytes an edge
        ld    a,ixh
        add   a,a
        add   a,12
        ld    e,a
        ld    (C_ED),a
        ld    a,c
        or    a
        jr    z,$ + 4
        ldir
        ld    a,e                 ; there the bands begin
        ld    e,0
        ld    (de),a
        ld    e,a
        exx
        ld    hl,LI_XY            ; the points: steps, or new ones
        ld    de,C_PTS
        ld    a,ixh
        or    a
        jr    z,lr_4
        ld    b,a
lr_1:   ld    a,(hl)
        inc   hl
        or    a
        jr    z,lr_2
        ld    c,a
        rrca
        rrca
        rrca
        rrca
        and   15
        sub   8
        ex    de,hl
        add   a,(hl)
        ld    (hl),a
        inc   l
        ld    a,c
        and   15
        sub   8
        add   a,(hl)
        ld    (hl),a
        inc   l
        ex    de,hl
        djnz  lr_1
        jr    lr_3
lr_2:   ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        djnz  lr_1
lr_3:   push  hl
        ld    hl,C_PTS
        ld    a,(C_PGN)
        ld    d,a
        ld    e,12
        ld    a,ixh
        add   a,a
        ld    c,a
        ld    b,0
        ldir
        pop   hl
lr_4:   exx
        ld    a,(hl)              ; the bands
        inc   hl
        or    a
        jr    z,lr_7
        ld    b,a
lr_5:   exx
        ld    a,(hl)
        inc   hl
        exx
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        or    a
        jr    z,lr_6
        push  bc
        ld    c,a
        ld    b,0
        ldir
        pop   bc
lr_6:   djnz  lr_5
lr_7:   ld    (iy+12),l
        ld    (iy+13),h
        exx
        ld    a,(hl)
        inc   hl
        ld    de,-LI_XY           ; what was used of the coordinates
        add   hl,de
        ld    de,(LI_SA + 12)
        add   hl,de
        ld    (LI_SA + 12),hl
        exx
        ex    de,hl
        ld    (hl),a
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),255
        ret

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
l_fr:   ld    a,(LI_PH)
        cp    0xFF
        jr    z,lf_0              ; (after the glass cubes this place holds 0xFF: l_go)
        cp    5
        jr    z,lf_2
        ld    c,a
        inc   a
        ld    (LI_PH),a
        ld    a,c
        cp    4
        jp    c,l_pic
        jr    lf_2
lf_0:   ld    de,0x432A           ; the narrow picture in the middle: R2 = 42 (46: the next part must put that back); all is black now.  First: the frame's sync is 17 lines from here, the copy takes 30
        ld    b,8
        call  hs_mv
        ld    hl,li_cod
        ld    de,LI_RAM
        ld    bc,li_cde - li_cod
        ldir                      ; (LI_PH is 0 now)
        ld    hl,l_out            ; the raster interrupts leave there too: not before it is in RAM
        ld    (w_out + 1),hl
        ld    hl,li_evs           ; one event a frame that does nothing
        ld    de,E_BUF + 2
        ld    bc,li_eve - li_evs
        ldir
        ld    hl,l_ev
        ld    (bi_top + 1),hl
        xor   a
        ld    (E_BUF + 1),a
        ld    (ASIC_SPLT),a
        ld    (ASIC_SSCR),a
        ld    hl,ASIC_SPR + 4     ; no sprites
        ld    de,8
        ld    b,16
lf_1:   ld    (hl),0
        add   hl,de
        djnz  lf_1
        ld    hl,0                ; all black
        ld    de,PAL
        ld    b,10
lf_b:   ld    a,l
        ld    (de),a
        inc   e
        ld    (de),a
        inc   e
        djnz  lf_b
lf_2:   ld    a,(B_MODE)
        and   0xFC
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    (PAL),hl
        ld    a,(LI_RDY)          ; a new shape?
        or    a
        jr    z,lf_4
        ld    hl,(G_T)
        ld    de,(LI_NXT)
        or    a
        sbc   hl,de
        jr    c,lf_4
        ld    a,h                 ; the most a shape came too late
        or    l
        jr    z,lf_3
        ld    a,(LI_LAT)
        cp    l
        jr    nc,lf_3
        ld    a,l
        ld    (LI_LAT),a
lf_3:   xor   a
        ld    (LI_RDY),a
        ld    a,(LI_SHW)
        xor   0x20
        ld    (LI_SHW),a
        ld    d,a
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),d
        ld    bc,0xBC0D
        out   (c),c
        ld    bc,0xBD00
        out   (c),c
        call  l_cols
lf_4:   ; the ball: a byte a frame (tools/hwlight.py: path)
        ld    hl,(G_T)
        ld    de,(LI_BT)
        or    a
        sbc   hl,de
        ret   c                   ; it has not begun
        ld    b,l                 ; (one step; more if a frame was lost)
        inc   b
        ld    hl,(LI_BP)
lb_1:   ld    a,(hl)
        cp    0xFF
        jr    nz,lb_2
        ld    a,5                 ; the end
        ld    (LI_SZ),a
        jr    lb_4
lb_2:   inc   hl
        push  hl
        ld    c,a
        rrca
        jr    nc,lb_3
        ld    hl,(LI_SP)          ; another size
        ld    a,(hl)
        inc   hl
        bit   3,a                 ; partly behind a cube: sprite 4
        call  nz,l_cut
        ld    (LI_SP),hl
        ld    (LI_SZ),a
lb_3:   ld    a,c
        rrca
        rrca
        rrca
        rrca
        and   15
        sub   8
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        ld    hl,(LI_BX)
        add   hl,de
        ld    (LI_BX),hl
        ld    a,c
        rrca
        and   7
        sub   4
        ld    hl,LI_BY
        add   a,(hl)
        ld    (hl),a
        ld    hl,(LI_BT)
        inc   hl
        ld    (LI_BT),hl
        pop   hl
        djnz  lb_1
        ld    (LI_BP),hl
lb_4:   ld    hl,(LI_BX)          ; 16 x 16 with its middle at 6, 6; x in half pixels
        ld    de,-6
        add   hl,de
        add   hl,hl
        ex    de,hl
        ld    a,(LI_BY)
        sub   6
        ld    c,a
        ld    hl,ASIC_SPR
        ld    a,(LI_SZ)
        ld    b,a
        xor   a
lb_5:   cp    b                   ; the sprite of that size, the others off
        jr    nz,lb_6
        ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        ld    (hl),c
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),MAG
        jr    lb_7
lb_6:   inc   l
        inc   l
        inc   l
        inc   l
        ld    (hl),0
lb_7:   inc   l
        inc   l
        inc   l
        inc   l
        inc   a
        cp    5
        jr    nz,lb_5
        ret

; ---- A: 8 + size, HL: 13 rows, first column << 4 | how many: that much of the ball into sprite 4.  -> A: 4, HL behind them
l_cut:  push  bc
        push  hl
        and   7
        ld    c,a                 ; x 112
        add   a,a
        add   a,a
        add   a,a
        sub   c
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    de,li_spr
        add   hl,de
        ex    de,hl
        ld    hl,ASIC_SPRRAM + 0x400
        xor   a
        ld    b,64                ; all 16 rows
lk_1:   DUP   4
        ld    (hl),a
        inc   l
        EDUP
        djnz  lk_1
        pop   hl
        ld    bc,0x0D00           ; rows, the row in the sprite
lk_2:   ld    a,(hl)
        inc   hl
        or    a
        jr    z,lk_3
        push  hl
        push  bc
        push  de
        ld    b,a
        rrca
        rrca
        rrca
        rrca
        and   15
        ld    l,a
        ld    h,0
        add   hl,de
        add   a,c
        ld    e,a
        ld    d,(ASIC_SPRRAM >> 8) + 4
        ld    a,b
        and   15
        ld    c,a
        ld    b,0
        ldir
        pop   de
        pop   bc
        pop   hl
lk_3:   ld    a,b                 ; 7 rows down, then back up
        cp    8
        ld    a,e
        jr    c,lk_4
        add   a,16
        ld    e,a
        jr    nc,lk_5
        inc   d
        jr    lk_5
lk_4:   sub   16
        ld    e,a
        jr    nc,lk_5
        dec   d
lk_5:   ld    a,c
        add   a,16
        ld    c,a
        djnz  lk_2
        pop   bc
        ld    a,4
        ret

; ---- the shown shape's colours and the ball's
l_cols: ld    a,(LI_PG)
        ld    h,a
        ld    l,2
        ld    de,PAL + 2
        ld    b,9
lc_1:   ld    a,(hl)
        inc   l
        push  hl
        add   a,li_pal & 255
        ld    l,a
        adc   a,li_pal >> 8
        sub   l
        ld    h,a
        ld    a,(hl)
        ld    (de),a
        inc   hl
        inc   e
        ld    a,(hl)
        ld    (de),a
        inc   e
        pop   hl
        djnz  lc_1
        ld    hl,li_ink
        ld    de,ASIC_SPRPAL
        ld    bc,18
        ldir
        ret

; ---- A: 0-3: that ball's picture into sprite A: 7 rows, then back up
l_pic:  add   a,ASIC_SPRRAM >> 8
        ld    d,a
        ld    e,0
        ld    a,c                 ; x 112
        add   a,a
        add   a,a
        add   a,a
        sub   c
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    bc,li_spr
        add   hl,bc
        ld    bc,112
        ldir
        ld    a,6
lp_1:   ld    bc,-32              ; the row above the last
        add   hl,bc
        ld    bc,16
        ldir
        dec   a
        jr    nz,lp_1
        ld    b,48
lp_2:   ld    (de),a
        inc   e
        djnz  lp_2
        ret

        include "cubedraw.inc"
        include "light_l.inc"
        include "light_t.inc"
li_spr: incbin "light_s.bin"
li_bal: incbin "light_b.bin"
        defb  0xFF
li_evs: defb  2,0,0,0,0,255,0
li_eve:

li_cod: disp  LI_RAM
l_ev:   inc   hl
        inc   hl
        inc   hl
        inc   hl
        jp    bi_out
l_out:  ld    sp,(G_ISP)          ; the frame interrupt's end
        pop   af
        ei
l_wk:   ret                       ; (nothing to do after the music)
l_cfg:  ld    (S_CFG),a
        jp    bank_in
; the next shape of stream IY is unpacked: at least its longest behind (iy+12); its bank shows at 0x4000
l_dec:  ld    a,(iy+14)
        call  l_cfg
        ld    a,(iy+9)            ; shapes left in this piece
        or    a
        jr    nz,ld_1
        ld    l,(iy+10)           ; the next: page, address, how many
        ld    h,(iy+11)
        ld    a,(hl)
        ld    (iy+1),a
        inc   hl
        ld    a,(hl)
        ld    (iy+2),a
        inc   hl
        ld    a,(hl)
        ld    (iy+3),a
        inc   hl
        ld    a,(hl)
        ld    (iy+9),a
        inc   hl
        ld    (iy+10),l
        ld    (iy+11),h
        xor   a
        ld    (iy+4),a
        ld    (iy+12),a
        inc   a
        ld    (iy+0),a
        ld    a,LI_HIS >> 8
        ld    (iy+5),a
        ld    (iy+13),a
        ld    (iy+8),0x80
ld_1:   dec   (iy+9)
        ld    a,(iy+0)            ; all unpacked?
        or    a
        ret   z
        ld    e,(iy+4)
        ld    d,(iy+5)
        ld    a,(iy+12)           ; so far
        add   a,(iy+15)
        ld    l,a
        ld    a,(iy+13)
        adc   a,0
        ld    h,a
        ld    (ld_lim + 1),hl
        scf
        sbc   hl,de
        ret   c
        ld    a,(iy+1)
        ld    (S_PAGE),a
        call  map_page
        ld    l,(iy+6)
        ld    h,(iy+7)
        push  hl
        pop   ix
        ld    l,(iy+2)
        ld    h,(iy+3)
        ld    a,(iy+0)            ; as up_step (unpack.inc): 1 a literal next, 2 after one, 3 after a copy
        cp    2
        ld    a,(iy+8)
        jr    z,ld_al
        jr    nc,ld_am
ld_lit: call  up_gam
        ldir
        call  ld_ful
        ld    c,2
        jr    nc,ld_out
ld_al:  call  up_bit
        jr    c,ld_new
        call  up_gam
ld_cpy: push  hl
        push  ix
        pop   hl
        add   hl,de
        ldir
        pop   hl
        call  ld_ful
        ld    c,3
        jr    nc,ld_out
ld_am:  call  up_bit
        jr    nc,ld_lit
ld_new: call  up_gam              ; msb + 1, 256 = the end
        dec   b
        jr    z,ld_end
        dec   c
        ld    b,a
        ld    a,c
        cpl
        ld    ixh,a
        ld    a,(hl)
        inc   hl
        cpl
        ld    ixl,a
        ld    a,b
        call  up_gam
        inc   bc
        jr    ld_cpy
ld_end: ld    c,b                 ; 0: idle
ld_out: ld    (iy+8),a
        ld    (iy+0),c
        ld    (iy+2),l
        ld    (iy+3),h
        ld    (iy+4),e
        ld    (iy+5),d
        push  ix
        pop   hl
        ld    (iy+6),l
        ld    (iy+7),h
        ld    a,LIG_PAGE
        ld    (S_PAGE),a
        jp    map_page
ld_ful: ex    de,hl               ; -> no carry: DE has got to where it should
        push  de
ld_lim: ld    de,0
        or    a
        sbc   hl,de
        add   hl,de
        pop   de
        ex    de,hl
        ret
; a stream: its state, its data, where it writes, the last offset, bits, shapes left, the next piece, the next shape, bank, the longest shape
LI_SA:  defb  0,0
        defw  0,0,0
        defb  0x80,0
        defw  li_cha,0
        defb  0xC4,MAXXY
LI_SB:  defb  0,0
        defw  0,0,0
        defb  0x80,0
        defw  li_chb,0
        defb  0xC5,MAXREC
LI_PH:  defb  0                   ; the ball's pictures: so many are there
LI_SHW: defb  0x10                ; the shown buffer: 0x10 (0x4000) or 0x30
LI_RDY: defb  0                   ; a shape waits
LI_LAT: defb  0                   ; frames the latest shape was late
LI_PG:  defb  0                   ; its data
LI_NXT: defw  LIG_T0              ; when it is to come
LI_CNT: defw  LIG_N
LI_BT:  defw  LIG_T0              ; the ball: its next step's time
LI_BP:  defw  li_bal
LI_SP:  defw  li_siz
LI_SZ:  defb  5                   ; its size, 4: cut, 5: hidden
LI_BX:  defw  LIG_BX
LI_BY:  defb  LIG_BY
        assert $ <= 0xB690
        display "light.asm: RAM ",/D,$ - LI_RAM," bytes of 400"
        ent
li_cde:
li_dat: incbin "light_d.bin"
        assert $ <= 0x10000
        display "light.asm: ",/D,$ - 0xC000," bytes"
