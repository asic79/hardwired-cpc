; twist.asm - the twist scroller (tools/hwtwist.py: the lines, the tables, the statue, the
; model).  Runs from its cart page's beginning (toilet.asm jumps there).
; Every different line a ribbon can show is in RAM once; in every line of the field the
; Plus's split screen gets the next line's address, the vertical soft scroll its raster: 64
; NOPs a line, no drawing, 50 Hz.  The statue is 16 sprites in front,
; every other pixel, and a pixel to the right in every other frame: half transparent.
;   0xC000   the beginning, in the page itself
;   W_HORG   the frame's interrupt: music, the statue's fades
;   W_FORG   what may take longer than a frame, in the time that is left: the music's
;            unpacking, the captions
;   W_ORG    the numbers of a frame, the field's 200 lines (an interrupt, over the others)
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_n.inc"
        include "tor_n.inc"
GA_ROMS equ   0x81
S_CFG   equ   S_DRAW
S_ROMS  equ   S_V + 30
S_PAGE  equ   S_V + 31
PAL     equ   ASIC_PAL
W_HORG  equ   0x9800              ; .. 0x9AFF
W_FORG  equ   0x9B20              ; .. 0x9D7F
W_TAB   equ   0xA000              ; ten patterns' pages, the sine, phase -> index
W_SIN   equ   0xAA
W_TXT   equ   0xAC00              ; the text's rows
W_CEL   equ   W_TAB + TWI_TABN    ; a caption's cell
W_ORG   equ   W_CEL + 9 * TWI_W
BANK    equ   0xC6
CBANK   equ   0xC7
FL_W1   equ   25                  ; line 1's interrupt -> line 6, character 55 (the scroll is written 61 NOPs later, in the border)

        org   0xC000
        di
        ld    hl,wi_h
        ld    de,W_HORG
        ld    bc,wh_end - W_HORG
        ldir
        ld    hl,wi_f
        ld    de,W_FORG
        ld    bc,wf_end - W_FORG
        ldir
        ld    hl,w_out
        ld    (bi_fr - 2),hl
        ld    hl,w_fr
        ld    (bi_hk + 1),hl
        ei
wi_1:   halt                      ; all inks the field's blue from here on
        ld    a,(W_SW)
        or    a
        jr    nz,wi_1
        ld    a,CBANK
        call  s_in
        ld    hl,TWI_CEL
        ld    de,0x4000
        call  s_unz
        call  s_out
        ld    hl,TWI_CAP          ; the captions may come
        ld    (W_CP),hl
        ld    hl,0
        call  wi_z
        ld    hl,0xC000
        call  wi_z
        ld    a,0xC0              ; behind the captions: empty rows for torus.asm
        call  s_in
        ld    hl,0x4280
wi_7:   push  hl
        ld    bc,17 * 80
        call  wi_4
        pop   hl
        ld    a,h
        add   a,8
        ld    h,a
        jp    p,wi_7
        call  s_out
        ld    a,BANK
        call  s_in
        ld    iy,0xC00E           ; the lines: blocks 0-7 in 0xC000, then in 0x0000
        ld    hl,TWI_L0
        ld    a,TWI_N0
        call  wi_l
        ld    iy,0x000E
        ld    hl,TWI_L1
        ld    a,TWI_N1
        call  wi_l
        ld    hl,TWI_STA          ; the statue, by way of the tables' place
        ld    de,0x4000
        call  s_unz
        ld    hl,0x4000
        ld    de,W_TAB
        ld    bc,0x800
        ldir
        call  s_out
        ld    hl,W_TAB
        ld    de,ASIC_SPRRAM
wi_2:   ld    a,(hl)
        rrca
        rrca
        rrca
        rrca
        ld    (de),a
        inc   de
        ld    a,(hl)
        ld    (de),a
        inc   hl
        inc   de
        bit   4,d
        jr    z,wi_2
        ld    hl,TWI_ATT
        ld    de,ASIC_SPR
wi_3:   ld    bc,5
        ldir
        inc   e
        inc   e
        inc   e
        bit   7,e
        jr    z,wi_3
        ld    a,BANK
        call  s_in
        ld    hl,TWI_TAB
        ld    de,0x4000
        call  s_unz
        ld    hl,0x4000
        ld    de,W_TAB
        ld    bc,TWI_TABN
        ldir
        call  s_out
        ld    hl,wi_p
        ld    de,W_ORG
        ld    bc,wp_end - W_ORG
        ldir
        di
        call  w_par
        ld    hl,fld              ; (the next part puts back POP HL / JR bi_out)
        ld    (bi_bo + 7),hl
        ld    a,0xC3
        ld    (bi_bo + 6),a
        ld    a,2
        ld    (W_SW),a
        ld    (W_FG),a
        ei
        jp    w_go
wi_z:   ld    bc,0x4000           ; (LDIR would read the ROM)
wi_4:   ld    (hl),0
        inc   hl
        dec   bc
        ld    a,b
        or    c
        jr    nz,wi_4
        ret
wi_l:   push  af                  ; A lines from the packed ones at HL, to the blocks from IY on
        ld    de,0x4000
        call  s_unz
        ld    hl,0x4000
        pop   af
wi_5:   ld    b,31
        push  iy
        pop   de
wi_6:   push  bc
        push  de
        ld    bc,52
        ldir
        pop   de
        ex    de,hl
        ld    bc,66
        add   hl,bc
        ex    de,hl
        pop   bc
        dec   a
        ret   z
        djnz  wi_6
        ld    bc,0x800
        add   iy,bc
        jr    wi_5

wi_h:   disp  W_HORG
W_SW:   defb  1                   ; 1: the inks are still the toilet's; 2: the ribbons' may come
W_MB:   defb  0                   ; 1: the music is being made
W_FG:   defb  0                   ; not 0: W_FORG's loop is running
W_PN:   defb  0                   ; frames for which the music's unpacking is still to do
W_CP:   defw  w_none              ; the next caption
w_none: defw  0xFFFF
W_DST:  defw  0
W_WD:   defw  0
W_ROM:  defb  0                   ; 0x0C: the foreground has the ROMs out
W_CLR:  defb  0                   ; 0: nothing to copy

w_out:  ld    sp,(G_ISP)
        pop   af
        ei
        ret
; ---- line 255, from b_int, as toilet.asm's t_fr: it may interrupt itself anywhere
w_fr:   pop   hl
        pop   bc
        ld    a,(G_ISP + 1)
        sub   (G_ISTK >> 8) - 1
        cp    2
        ld    sp,G_ISTK
        jr    nc,wf_s
        ld    sp,(G_ISP)
wf_s:   push  bc
        push  hl
        ld    hl,(G_ISP)
        push  hl
        push  de
        push  ix
        push  iy
        exx
        push  bc
        push  de
        push  hl
        exx
        ex    af,af'
        push  af
        xor   a                   ; the kernel's world: both ROMs, no bank
        ld    (B_ROM),a
        ld    a,GA_ROMS
        ld    (B_MODE),a
        ld    bc,GA_PORT
        out   (c),a
        ld    hl,W_MB
        ld    a,(hl)
        or    a
        jp    nz,wf_8             ; (it is still being made: its banks stay)
        inc   (hl)
        call  mus_go              ; first of all: at the same line in every frame
        ld    hl,(G_T)
        inc   hl
        ld    (G_T),hl
wf_pg   equ   $ + 1               ; (cube.asm has its own page, its own work for the time after the music)
        ld    a,TWI_D
        call  map_page
        ld    a,(W_SW)
        or    a
        call  nz,wf_new
wf_nc   equ   $ - 2               ; (torus.asm has its own there)
        ld    a,(W_FG)
        or    a
        call  nz,w_flip
        ld    hl,(G_T)            ; the statue comes, goes
        ld    de,1 - TWI_FI
        add   hl,de
        ld    a,h
        or    a
        ld    a,l
        jr    nz,wf_2
        cp    33
        jr    c,wf_3
wf_2:   ld    de,TWI_FI - TWI_FO
        add   hl,de
        ld    a,h
        or    a
        jr    nz,wf_4
        ld    a,32
        sub   l
        jr    c,wf_4
wf_3:   call  w_lev
wf_4:   call  bank_out
        ei
        call  mus_build
        call  next_f
        ld    a,(W_FG)
        or    a
        jr    z,wf_5
        ld    hl,W_PN
        inc   (hl)
        call  w_par
        jr    wf_6
wf_5:   call  up_step             ; (the beginning: there is time enough)
        ld    a,(S_CFG)
        push  af
wf_wc   equ   $ + 1
        call  w_cap
        pop   af
        ld    (S_CFG),a
wf_6:   ld    a,(S_PAGE)
        call  map_page
        ld    a,(S_CFG)
        or    a
        call  nz,bank_in
        ld    a,(W_ROM)
        or    a
        jr    z,wf_7
        di
        ld    (B_ROM),a
        ld    b,a
        ld    a,(B_MODE)
        and   3
        or    0x80
        or    b
        ld    (B_MODE),a
        ld    c,a
        ld    b,GA_PORT >> 8
        out   (c),c
        xor   a
wf_7:   ld    (W_MB),a
wf_8:   ld    bc,GA_PORT          ; what was interrupted has its own view of 0x4000
        ld    a,(R_CUR)
        out   (c),a
        pop   af
        ex    af,af'
        exx
        pop   hl
        pop   de
        pop   bc
        exx
        pop   iy
        pop   ix
        pop   de
        di
        pop   hl
        ld    (G_ISP),hl
        pop   hl
        pop   bc
        jp    w_out

; ---- level A of the fades: pen 0 and the border, the sprites' inks
w_lev:  ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    de,TWI_FAD
        add   hl,de
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (bi_bo + 1),de
        ld    (B_F),de
        ld    de,ASIC_SPRPAL
        ld    bc,30
        ldir
        ret
; ---- 1: all is the field's blue; 2: the ribbons' inks
wf_new: ld    hl,W_SW
        ld    (hl),0
        dec   a
        ld    hl,TWI_INK
        jr    nz,wn_1
        call  w_lev
        ld    hl,TWI_FAD
wn_1:   ld    de,B_F
        ld    bc,8
        ldir
        ld    de,PAL + 8
        ld    c,24
        ldir
        ret
wh_end:
        assert $ <= W_HORG + 0x300
        ent

wi_f:   disp  W_FORG
; ---- the music's unpacking, as many steps as there were frames; then the captions
w_go:   ld    a,(W_PN)
        or    a
        jr    z,wg_2
        di
        ld    a,(U_PH)
        or    a
        jr    nz,wg_1
        ld    (W_PN),a
        ei
        jr    wg_2
wg_1:   ld    a,(U_PAGE)          ; (the interrupt puts these two back)
        ld    (S_PAGE),a
        ld    a,(U_BANK)
        ld    (S_CFG),a
        ei
        call  up_step
        xor   a
        ld    (S_CFG),a
        call  bank_out
        ld    hl,W_PN
        dec   (hl)
        jr    w_go
wg_2:   ld    a,TWI_D
        ld    (S_PAGE),a
        call  map_page
        ld    hl,(G_T)
        ld    de,-TOR_GO
        add   hl,de
        jp    c,TOR_ORG           ; torus.asm, in this page (the last captions: from the interrupt)
        call  w_cap
        jr    nc,w_go
        halt
        jr    w_go

; ---- the next caption, if it is time (else carry): from its RAM bank to W_CEL, then to 0x4000's lines
w_cap:  ld    a,TWI_D
        call  map_page
        ld    hl,(W_CP)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        ld    hl,(G_T)
        inc   hl
        or    a
        sbc   hl,de
        pop   hl
        ret   c
        ld    a,(hl)              ; so many cells
        inc   hl
wc_1:   push  af
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (W_DST),de
        ld    a,(hl)
        inc   hl
        ld    c,a
        and   0x7F
        ld    (W_WD),a
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        ld    b,a                 ; B = the cell's bytes
        add   a,a
        add   a,a
        add   a,a
        add   a,b
        ld    b,a
        ld    a,d
        or    a
        jr    z,wc_3              ; (a place is cleared: no copy)
        push  bc
        push  de
        ld    a,CBANK
        ld    (S_CFG),a
        call  bank_in
        pop   hl
        ld    c,b
        ld    b,0
        ld    de,W_CEL
        ldir
        pop   bc
        ld    a,1
        bit   7,c
        jr    z,wc_3
        ld    hl,W_CEL            ; a new letter is white first: every grey -> ink 3
wc_4:   ld    a,(hl)
        rrca
        rrca
        rrca
        rrca
        or    (hl)
        ld    (hl),a
        inc   hl
        djnz  wc_4
        ld    a,1
wc_3:   ld    (W_CLR),a
        ld    a,0xC0              ; 0x4000 is the RAM there
        ld    (S_CFG),a
        call  bank_in
        ld    hl,W_CEL
        ld    de,(W_DST)
        ld    a,9
wc_6:   push  de
        ex    af,af'
        ld    bc,(W_WD)
        ld    a,(W_CLR)
        or    a
        jr    z,wc_8
        ldir
wc_9:   pop   de
        ld    a,d
        add   a,8
        ld    d,a
        jp    p,wc_7
        push  hl
        ld    hl,80 - 0x4000
        add   hl,de
        ex    de,hl
        pop   hl
wc_7:   ex    af,af'
        dec   a
        jr    nz,wc_6
        xor   a
        ld    (S_CFG),a
        call  bank_out
        pop   hl
        pop   af
        dec   a
        jp    nz,wc_1
        ld    (W_CP),hl
        or    a
        ret
wc_8:   ld    b,c
        ld    a,c
        cp    32
        ld    a,0
        jr    c,wc_10
        srl   b                   ; a whole row goes, in one frame
        srl   b
        srl   b
        ex    de,hl
wc_11:  dup   8
        ld    (hl),a
        inc   hl
        edup
        djnz  wc_11
        jr    wc_9
wc_10:  ld    (de),a
        inc   de
        djnz  wc_10
        jr    wc_9
; ---- the sprites a pixel to the right in every other frame: the pattern's own gaps
w_flip: ld    a,(G_T)
        and   1
        add   a,a
        add   a,a
        ld    c,a
        include "twi_f.inc"
        ret
wf_end:
        assert $ <= 0x9D80
        ent

wi_p:   disp  W_ORG
; ---- the numbers of the next frame's picture
w_par:  ld    bc,(G_T)
        inc   bc
        inc   bc                  ; (after the next flyback)
        ld    hl,-TWI_T0
        add   hl,bc
        ld    de,W_TXT            ; before the first: gaps
        jr    nc,wp_0
        ld    hl,-TWI_T3
        add   hl,bc
        jr    c,wp_0
        ld    hl,W_TXT + TWI_PAD - 6556
        add   hl,bc
        ex    de,hl
wp_0:   ld    (W_TP),de
        ld    a,0x0C              ; inc c
        ld    hl,-TWI_T1
        add   hl,bc
        jr    c,wp_1
        ld    a,(37 + 6698) & 255
        sub   c
        ld    hl,-6471
        add   hl,bc
        ld    d,0
        jr    wp_3
wp_1:   ld    de,TWI_T1 - TWI_T2
        add   hl,de
        ld    d,0x0C
        jr    c,wp_2
        ld    a,c
        add   a,a
        sub   (2 * 7532 - 8) & 255
        ld    hl,7536
        or    a
        sbc   hl,bc
        jr    wp_3
wp_2:   ld    a,(18 + 8177) & 255
        sub   c
        ld    hl,383 - 8177
        add   hl,bc
wp_3:   sra   h
        rr    l
        ld    h,a
        ld    (W_AB),hl
        ld    a,d
        ld    (W_ST),a
        ret
W_TP:   defw  W_TXT
W_AB:   defw  0
W_ST:   defb  0                   ; a second INC C, or NOP

; ---- line 1, from bi_top: every line of the field has its own address
fld:    push  af
        push  de
        push  ix
        exx
        push  bc
        push  de
        push  hl
        ld    hl,(W_TP)
        exx
        ld    a,(W_ST)
ST_N = 0
        dup   8
        ld    (st_0 + ST_N * (st_1 - st_0)),a
ST_N = ST_N + 1
        edup
        ld    bc,(W_AB)
        ld    a,b
        ld    b,c
        ld    c,a                 ; C, B = the two sines' places
        ld    ixl,25
        ld    e,7
        ld    a,FL_W1
fl_2:   dec   a
        jr    nz,fl_2
LN = 0
fl_3:
        dup   8
        if    (LN & 1) = 0        ; the text's next row: its pattern's tables (7 NOPs)
        exx
        ld    a,(hl)
        inc   hl
        exx
        ld    d,a
        else
        jr    $ + 2
        ld    a,0
        ld    a,(hl)
        endif
        ld    h,W_SIN             ; the phase: two sines (13)
        ld    l,c
        ld    a,(hl)
        ld    l,b
        add   a,(hl)
        ld    l,a
        inc   h
        ld    l,(hl)
        ld    h,d
        ld    a,e                 ; the next line's address, its raster in that row of characters (31)
        ld    (ASIC_SPLT),a
        inc   e
        ld    a,(hl)
        ld    (ASIC_SSA),a
        set   6,l
        ld    a,(hl)
        ld    (ASIC_SSA + 1),a
        set   7,l
        ld    a,(hl)
        sub   LN * 16
        and   0x70
        inc   c
        if    LN = 0
st_0 = $
        endif
        if    LN = 1
st_1 = $
        endif
        nop
        if    LN & 1
        inc   b
        else
        nop
        endif
        dup   4
        nop
        edup
        if    LN = 7
        dec   ixl
        ld    (ASIC_SSCR),a
        jp    nz,fl_3
        else
        nop
        nop
        ld    (ASIC_SSCR),a
        nop
        nop
        nop
        endif
LN = LN + 1
        edup
fl_9:   ld    a,e                 ; line 207: the captions' screen
        ld    (ASIC_SPLT),a
        ld    a,0x10
        ld    (ASIC_SSA),a
        xor   a
        ld    (ASIC_SSA + 1),a
        ld    b,10
        djnz  $
        ld    (ASIC_SSCR),a
        pop   hl
        pop   de
        pop   bc
        exx
        pop   ix
        pop   de
        pop   af
        pop   hl
        ld    bc,6                ; (past the event that did this for a screen that stands still)
        add   hl,bc
        jp    bi_out
wp_end:
        assert $ <= 0xB690
        display "twist.asm: ",/D,wh_end - W_HORG," + ",/D,wf_end - W_FORG," + ",/D,$ - W_ORG," bytes"
        ent
        assert $ <= 0xC000 + TWI_CODE
        ds    0xC000 + TWI_CODE - $,0
