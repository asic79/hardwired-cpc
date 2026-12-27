; spl.asm - the bouncing B-splines (tools/hwspline.py: the script; splbank.asm
; draws).  An overlay beside the bobs', whose interrupt, text and rules go on:
; bobs.asm copies it to SPL_ORG at its script's end.
;
; A picture takes two or three frames to draw, so the music and the change of
; pictures are in the frame's interrupt here (s_fr), and what the drawing had
; paged is put back after it.  IM 2: with the lower ROM out 0x0038 is screen; its
; table is 257 times the same byte, so any vector will do.
;
; Lines 0-7 (the rule) and 208 on (the rule, the text) are at 0x4000, 8-207 one
; of two screens, 0xC000 / 0x0000.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_n.inc"
        include "splbank_s.inc"
        include "spl_v.inc"
        include "glz_p.inc"
TOPROW  equ   0x4000 + 560        ; lines 0-7
S_CFG   equ   S_DRAW              ; the RAM the program has in (0: the ASIC page is)
S_ROMS  equ   S_V + 30            ; 0x0C: the ROMs are out
S_PAGE  equ   S_V + 31            ; its cart page
S_SW    equ   S_V + 32            ; 1: from the next frame on, the new display
GA_ROMS equ   0x81
FRAME   equ   0x8B00

        org   SPL_ORG
s_int:  push  af                  ; as long as the kernel's way to b_int, so that
        ld    a,(S_SW)            ; the rules' colours change at the same place
        or    a
        nop
INTPAD  equ   3
        ds    INTPAD,0
        jp    b_int
        ds    SPL_ORG + SPL_GO - $,0

spl:    ld    a,(FRAME)
        ld    (sf_t0 + 1),a
        call  mus_build           ; (still the bobs' frame)
        call  up_step
        call  next_f
        ld    hl,0x9000
        ld    de,0x9001
        ld    bc,256
        ld    (hl),SPL_ORG >> 8
        ldir
        ld    hl,S_V
        ld    de,S_V + 1
        ld    bc,47
        ld    (hl),0
        ldir
        ld    hl,TR_S0            ; nothing drawn yet
        ld    (S_ENDS),hl
        ld    hl,TR_F0
        ld    (S_ENDS + 2),hl
        ld    hl,TR_S1
        ld    (S_ENDS + 4),hl
        ld    hl,TR_F1
        ld    (S_ENDS + 6),hl
        ld    a,127
        ld    (S_CNT),a
        ld    a,1                 ; 0xC000 is on first
        ld    (S_SCR),a
        ld    a,SPL_PAGE
        ld    (S_PAGE),a
        di
        ld    hl,s_fr
        ld    (bi_hk + 1),hl
        ld    a,0x90
        ld    i,a
        im    2
        ei
        ld    a,0xC0
        call  s_in
        ld    hl,TOPROW           ; black, black, black, white, the field's
        ld    c,8
sp_a:   xor   a
        bit   2,c
        jr    z,sp_b
        ld    a,c
        cp    5
        ld    a,0
        jr    nz,sp_b
        dec   a
sp_b:   push  hl
        ld    b,80
sp_d:   ld    (hl),a
        inc   hl
        djnz  sp_d
        pop   hl
        ld    de,0x800
        add   hl,de
        dec   c
        jr    nz,sp_a
        ld    hl,0xD800           ; the old rules' place is in the field now
        call  s_cl
        ld    a,SPL_PAGE          ; (the music had others in)
        call  map_page
        ld    hl,SPL_SCR
        call  b_text
        ld    (S_PTR),hl
        call  s_out
        ld    a,1
        ld    (S_SW),a
sp_h:   halt
        ld    a,(S_SW)
        or    a
        jr    nz,sp_h
        ld    hl,0x1800
        call  s_cl
        ld    a,BT_PAGE           ; the drawing code, into its bank
        ld    (S_PAGE),a
        call  map_page
        ld    a,0xC6
        call  s_in
        ld    hl,SPZ_AT
        ld    de,0x4000
        call  s_unz
        call  s_out
        ld    a,SPL_PAGE
        ld    (S_PAGE),a
        call  map_page

s_l:    ld    hl,(S_PTR)
        ld    a,(hl)
        or    a
        jr    nz,s_2
        ld    a,GLZ_PAGE          ; the end: the next part takes over
        ld    (S_PAGE),a
        call  map_page
        ld    hl,0xC000
        ld    de,GLZ_ORG
        ld    bc,GLZ_N
        ldir
        jp    GLZ_ORG
s_2:    inc   hl
        ld    c,a
        and   15
        ld    (S_NEXT),a
        bit   5,c
        ld    a,c
        jr    z,s_3
        ld    de,S_NEXT + 1
        ld    bc,6
        ldir
s_3:    bit   4,a
        jr    z,s_4
        ld    a,0xC0
        call  s_in
        call  b_text
        call  s_out
s_4:    ld    c,(hl)
        inc   hl
        ld    b,0
        ld    de,S_REC
        ldir
        ld    (S_PTR),hl
        ld    a,0xC6
        call  s_in
        ld    a,0x0C
        ld    (S_ROMS),a
        call  b_rom
        ld    a,(S_SCR)
        call  s_pic
        xor   a
        ld    (S_ROMS),a
        call  b_rom
        call  s_out
        ld    a,1
        ld    (S_RDY),a
s_5:    halt
        ld    a,(S_RDY)
        or    a
        jr    nz,s_5
        ld    a,(S_SCR)
        xor   1
        ld    (S_SCR),a
        jr    s_l

s_cl:   ld    b,80
s_6:    ld    (hl),0
        inc   hl
        djnz  s_6
        ret
s_in:   ld    (S_CFG),a
        jp    bank_in
s_out:  xor   a
        ld    (S_CFG),a
        jp    bank_out

; ---- line 255, from b_int: AF, BC, HL are saved, the ASIC page is in
s_fr:   push  de
        push  ix
        push  iy
        exx
        push  bc
        push  de
        push  hl
        exx
        ex    af,af'
        push  af
        xor   a                   ; the kernel's world: both ROMs (mus_go is in one), no bank (sf_3)
        ld    (B_ROM),a
        ld    a,GA_ROMS
        ld    (B_MODE),a
        ld    bc,GA_PORT
        out   (c),a
        call  mus_go              ; first of all: at the same line in every frame
        ld    a,(S_SW)
        or    a
        jr    z,sf_1
        xor   a                   ; the display from now on
        ld    (S_SW),a
        ld    hl,s_disp
        ld    de,E_BUF
        ld    bc,24
        ldir
        ld    de,0x0C00 + (0x1000 + 280 >> 8)
        call  crtc
        ld    de,0x0D00 + (0x1000 + 280 & 255)
        call  crtc
        ld    a,7
        ld    (ASIC_SPLT),a
        ld    a,0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        ld    a,0x81
        ld    (bi_md + 1),a
        ld    hl,s_blue
        ld    de,B_F
        ld    bc,8
        ldir
        ld    a,(FRAME)           ; frames since the bobs' end
sf_t0:  sub   0
        neg
        add   a,SPL_T1
        ld    (S_CNT),a
sf_1:   ld    hl,S_CNT
        dec   (hl)
        ld    a,(hl)
        dec   a
        jp    p,sf_3              ; not due
        ld    a,(S_RDY)
        or    a
        jr    nz,sf_2
        ld    a,(hl)
        or    a
        jr    nz,sf_3
        ld    hl,S_LATE
        inc   (hl)
        jr    sf_3
sf_2:   ld    a,(S_NEXT)
        add   a,(hl)
        ld    (hl),a
        ld    hl,S_NEXT + 1
        ld    de,B_F + 2
        ld    bc,6
        ldir
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        xor   a
        ld    (S_RDY),a
sf_3:   call  bank_out
        ei
        call  mus_build
        call  up_step
        call  next_f
        ld    a,(S_PAGE)
        call  map_page
        ld    a,(S_CFG)
        or    a
        jr    z,sf_4
        call  bank_in
        ld    a,(S_ROMS)
        or    a
        call  nz,b_rom
sf_4:   pop   af
        ex    af,af'
        exx
        pop   hl
        pop   de
        pop   bc
        exx
        pop   iy
        pop   ix
        pop   de
        pop   hl
        pop   bc
        pop   af
        ei
        ret

s_disp: defb  0,7                 ; events as in bobs.asm
        defb  2,0,0,0,0,20
        defb  1,207,0x10,0,0,214
        defb  4,216,0x10,80,0,255
        defb  0,0,0,0
s_blue: defw  0x14,0x14,0x14,0x14

; unzxp.inc's job with fewer calls (ten frames, not thirteen)
        macro BIT1
        add   a,a
        jr    nz,.b
        ld    a,(hl)
        inc   hl
        rla
.b:
        endm
s_unz:  ld    a,0x80
uz_lit: call  up_gam
        ldir
        BIT1
        jr    c,uz_new
        call  up_gam
uz_cpy: push  hl
        push  ix
        pop   hl
        add   hl,de
        ldir
        pop   hl
        BIT1
        jr    nc,uz_lit
uz_new: call  up_gam
        dec   b
        ret   z                   ; the end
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
        jr    uz_cpy
        assert $ <= SPL_ORG + SPL_N
        assert spl == SPL_ORG + SPL_GO
        display "spl.asm: ",/D,$ - SPL_ORG," of ",/D,SPL_N," bytes"
