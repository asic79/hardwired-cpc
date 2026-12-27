; end.asm - page 78, from 0xEB00 (the glass cubes are before it): the end credits, THE END, HARDWIRED (tools/hwend.py says how the screens are made and what is where).
; Two pages in turns (0xC000, 0x0000 under the kernel's ROM), the third one (0x4000) stays black: it is what is seen above a picture.  Main program: gets the next
; page ready in the hidden one, then a frame at a time what is to change (inks, the lines' addresses); the interrupt takes it over at E_NXT.
; A text's line may be from the old or the new page, any line, any place: 112 lines of 64 NOPs from the raster interrupt at line 129 (twist.asm's timing).
; bank 6: a picture as it is unpacked; bank 7: the pattern, letters, cells, the ways.  logo.asm jumps here when all is black.
        define LIGHT
        define SHIP
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "ship_k.inc"
        include "end_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
END_PAGE equ  78
PAL     equ   ASIC_PAL
BLK     equ   0x10                ; the black page as the CRTC, the split want it
E_MUL   equ   0xA000              ; page a: v x a / 10 (a: 1 - 10)
E_TB    equ   0xB0                ; pages: the lines' addresses, high, low, their soft scroll; two sets: from 0, from 128
E_RAM   equ   0xB300              ; the raster interrupt's part
E_VAR   equ   0xB400
E_PH    equ   E_VAR               ; 0: the interrupt's first time
E_GO    equ   E_VAR + 1           ; what waits is complete
E_NXT   equ   E_VAR + 2           ; when it is to come
E_LAT   equ   E_VAR + 4           ; frames the latest was late
E_H     equ   E_VAR + 5           ; the hidden page: 0xC0, 0
E_OLD   equ   E_VAR + 6           ; the pages of the old and the new text (split address, high)
E_NEW   equ   E_VAR + 7
E_K     equ   E_VAR + 8
E_PP    equ   E_VAR + 9           ; the next page in e_pgs
E_PO    equ   E_VAR + 11          ; the old picture's inks, the new one's
E_PN    equ   E_VAR + 13
E_LV    equ   E_VAR + 15          ; red, green, blue
E_I     equ   E_VAR + 18
E_Q     equ   E_VAR + 20          ; e_pgs: page, address, place, bytes a line, lines
E_NP    equ   E_VAR + 32          ; what waits: inks, the border's, the text's three,
E_NT    equ   E_NP + 34
E_NR    equ   E_NT + 6            ; split line, split address (high), rows, text there?, which set
E_R     equ   E_NR + 5            ; as it is: the same five
E_C0    equ   E_R + 5             ; inks 0 - 3
E_CT    equ   E_C0 + 8            ; the text's
E_MD    equ   E_CT + 6            ; the pictures' mode
E_NUL   equ   E_VAR + 0xE0        ; 32 x 0

        org   END_ORG
        ld    sp,0x9DFE
        ld    hl,e_cod
        ld    de,E_RAM
        ld    bc,e_cde - e_cod
        ldir
        ld    hl,E_VAR
        ld    b,0
        xor   a
eg_1:   ld    (hl),a
        inc   l
        djnz  eg_1
        ld    a,END_PAGE
        ld    (sd_pg + 1),a
        ei
        ld    a,END_TPG           ; what goes to bank 7 while the logo stands still
        ld    de,END_TAT
        ld    c,0xC7
        call  e_unp
        call  e_ways
eg_0:   halt
        ld    hl,(G_T)
        ld    de,END_T0
        or    a
        sbc   hl,de
        jr    c,eg_0
        di
        ld    a,END_PAGE
        ld    (wf_pg),a
        ld    hl,e_fr
        ld    (wf_nc),hl
        ld    hl,s_ret
        ld    (wf_wc),hl
        ei
eg_2:   halt
        ld    a,(E_PH)
        or    a
        jr    z,eg_2
; ---- all empty; the texts, the ways
        ld    a,0xC0
        call  s_cfg
        ld    h,0x40              ; the black page
        call  e_clr
        ld    a,0xC0
        ld    (E_H),a
        ld    h,a
        call  e_clr
        xor   a
        call  e_text
        ld    hl,E_NUL
        ld    (E_PN),hl
        ld    hl,e_pgs
        ld    (E_PP),hl
        ld    hl,15 | 0x30 << 8   ; the split screen: the page from line 16 on
        ld    (E_NR),hl
        ld    hl,32 | 1 << 8
        ld    (E_NR + 2),hl
; ---- ADDITIONAL CREDITS: its inks come
        call  e_new
        ld    (E_OLD),a
        xor   a
        call  e_tab
        ld    hl,END_P1
        ld    (E_NXT),hl
        ld    b,15
eg_3:   push  bc
        ld    a,16
        sub   b
        ld    iy,en_min
        call  e_txi
        call  e_show
        pop   bc
        djnz  eg_3
; ---- the pages with pictures
        ld    b,END_N
eg_4:   push  bc
        ld    a,END_N + 1
        sub   b
        push  af
        ld    a,(E_H)
        ld    h,a
        call  e_clr
        pop   af
        call  e_text
        call  e_next
        ld    hl,(E_PN)
        push  hl
        call  e_get
        pop   hl
        ld    (E_PO),hl
        ld    a,(E_NEW)
        ld    (E_OLD),a
        call  e_new
        xor   a
eg_5:   ld    (E_K),a             ; frame K of 32: the old picture goes, the new one comes
        ld    hl,(E_PO)
        ld    iy,en_sub
        cp    15
        jr    c,eg_6
        sub   15
        ld    c,a
        ld    a,(E_NEW)
        ld    (E_NR + 1),a
        ld    a,c
        ld    hl,(E_PN)
        ld    iy,en_min
        cp    16
        jr    c,eg_7
        ld    a,15
        jr    eg_7
eg_6:   inc   a
eg_7:   call  e_lev
        call  e_pal
        ld    a,(E_K)
        or    a
        jr    z,eg_8
        cp    E_STP + 1
        jr    c,eg_9
        jr    nz,eg_8
        ld    a,(E_NEW)           ; the new text is at rest
        ld    (E_OLD),a
        xor   a
eg_9:   call  e_tab
eg_8:   call  e_show
        ld    a,(E_K)
        inc   a
        cp    33
        jr    nz,eg_5
        pop   bc
        djnz  eg_4
; ---- the last one goes; behind it THE END gets ready
        ld    a,(E_H)
        ld    h,a
        call  e_clr
        ld    hl,(E_PN)
        push  hl
        call  e_next
        call  e_get
        pop   hl
        ld    (E_PO),hl
        ld    hl,END_OFF
        ld    (E_NXT),hl
        ld    b,15
eg_10:  push  bc
        ld    a,16
        sub   b
        ld    iy,en_sub
        push  af
        call  e_txi
        pop   af
        ld    hl,(E_PO)
        call  e_pal
        call  e_show
        pop   bc
        djnz  eg_10
        ld    hl,END_T1 - 2
        ld    (E_NXT),hl
        ld    a,39
        ld    (E_NR),a
        ld    hl,27               ; 27 rows, no text
        ld    (E_NR + 2),hl
        call  e_new
        ld    (E_NR + 1),a
        ld    a,15
        call  e_lev
        ld    hl,(E_PN)
        ld    iy,en_max
        call  e_pal
        call  e_show
        ld    hl,END_T1
        ld    (E_NXT),hl
        ld    ix,e_o1
        ld    hl,(E_PN)
        ld    b,45
        ld    iy,en_max
        call  e_steps
; ---- HARDWIRED: the intro's picture, from its own page
        ld    a,(E_H)
        ld    h,a
        call  e_clr
        ld    a,END_HPG
        ld    de,END_HAT
        ld    c,0xC6
        call  e_unp
        ld    a,0xC6
        call  s_cfg
        ld    hl,0x4000
        ld    b,END_HN
eg_11:  push  bc
        call  e_run
        pop   bc
        djnz  eg_11
        ld    hl,e_fix
        call  e_run
        ld    hl,END_T2
        ld    (E_NXT),hl
        ld    b,14                ; (the flash comes in place of the last step)
eg_12:  push  bc
        ld    a,15
        sub   b
        ld    iy,en_sub
        ld    hl,(E_PN)
        call  e_lev
        call  e_pal
        call  e_show
        pop   bc
        djnz  eg_12
        ld    hl,END_T3 - 2
        ld    (E_NXT),hl
        ld    a,31
        ld    (E_NR),a
        call  e_new
        ld    (E_NR + 1),a
        ld    a,15
        call  e_lev
        ld    hl,e_hpal
        ld    iy,en_max
        call  e_pal
        call  e_show
        ld    hl,END_T3
        ld    (E_NXT),hl
        ld    ix,e_o2
        ld    hl,e_hpal
        ld    b,45
        ld    iy,en_max
        call  e_steps
        ld    hl,END_T4
        ld    (E_NXT),hl
        xor   a
        call  e_lev
        ld    ix,e_o3
        ld    hl,e_hpal
        ld    b,45
        ld    iy,en_sub
        call  e_steps
; ---- THE END in the title's letters, mode 1; the music goes on for 12 seconds, fades, and that is all
        ld    a,1                 ; (all is black)
        ld    (E_MD),a
        ld    a,(E_H)
        ld    h,a
        call  e_clr
        call  e_next
        call  e_get
        call  e_new
        ld    (E_NR + 1),a
        ld    b,15
eg_15:  push  bc
        ld    a,16
        sub   b
        call  e_lev
        ld    hl,(E_PN)
        ld    iy,en_min
        call  e_pal
        call  e_show
        ld    hl,(E_NXT)
        ld    de,E_SLOW - 1
        add   hl,de
        ld    (E_NXT),hl
        pop   bc
        djnz  eg_15
; The lists for the next frame are complete when the main program goes on: every volume in them less C, 0-17.  A volume
; is only in a list when it changes: the last ones of A and C (IXL, IXH) are written again, by the drums' last two words.
; It must end: the music's order does not loop (hwmusic.py's plan(): its first pattern would be in the other bank).
e_end:  halt
        ld    hl,(G_T)
        ld    a,l
        cp    iyl
        jr    z,e_end             ; once a frame
        ld    iyl,a
        ld    de,0x10000 - END_TF
        add   hl,de
        ld    c,0
        jr    nc,ed_1             ; not yet
        ld    a,l
        rrca
        rrca
        rrca
        and   31
        ld    c,a
        cp    18
        jr    z,ed_off            ; all is 0 for 8 frames
ed_1:   ld    hl,(M_P0)
        ld    d,ixl
        call  ed_v
        ld    ixl,d
        ld    hl,(M_P2)
        ld    d,ixh
        call  ed_v
        ld    ixh,d
        ld    a,c
        or    a
        jr    z,e_end
        ld    hl,(M_P1)           ; the drums: 312 volumes
        ld    b,156
ed_2:   DUP   2
        ld    a,(hl)
        sub   c
        jr    nc,$ + 3
        xor   a
        ld    (hl),a
        inc   hl
        inc   hl
        EDUP
        djnz  ed_2
        ld    b,8
        ld    a,ixl
        call  ed_w
        ld    b,10
        ld    a,ixh
        call  ed_w
        jr    e_end
ed_off: di
        ld    bc,GA_PORT + RMR2_P0_ASIC
        out   (c),c
        xor   a
        ld    (ASIC_DCSR),a       ; no more lists; the picture needs no interrupt
        halt
; the word before HL: register B = A - C
ed_w:   dec   hl
        ld    (hl),b
        dec   hl
        sub   c
        jr    nc,$ + 3
        xor   a
        ld    (hl),a
        ret
; the list at HL: its volumes less C; D = the last one as it was
ed_v:   ld    e,(hl)
        inc   hl
        ld    a,(hl)
        cp    0x40                ; STOP
        ret   z
        and   0xFD                ; R8, R10
        cp    8
        jr    nz,ed_3
        ld    d,e
        ld    a,e
        dec   hl
        sub   c
        jr    nc,$ + 3
        xor   a
        ld    (hl),a
        inc   hl
ed_3:   inc   hl
        jr    ed_v

; ---- B frames of inks HL, in each one of the three levels a step on (IX: which, + 3: the step)
e_steps: push bc
        push  hl
        ld    a,b
eq_1:   sub   3                   ; 45 - B mod 3: 0, 1, 2
        jr    nc,eq_1
        cpl                       ; (B mod 3 = 0, 1, 2 -> 2, 1, 0)
        inc   a
        cp    3
        jr    nz,$ + 3
        xor   a
        ld    c,a
        ld    b,0
        push  ix
        pop   hl
        add   hl,bc
        ld    a,(hl)
        ld    e,a
        ld    d,E_LV >> 8
        ld    a,(de)
        add   a,(ix+3)
        ld    (de),a
        pop   hl
        push  hl
        call  e_pal
        call  e_show
        pop   hl
        pop   bc
        djnz  e_steps
        ret
e_o1:   defb  E_LV & 255, (E_LV & 255) + 2, (E_LV & 255) + 1, 255
e_o2:   defb  (E_LV & 255) + 1, E_LV & 255, (E_LV & 255) + 2, 255
e_o3:   defb  (E_LV & 255) + 2, (E_LV & 255) + 1, E_LV & 255, 1

e_lev:  ld    (E_LV),a
        ld    (E_LV + 1),a
        ld    (E_LV + 2),a
        ret
; the hidden page is the new one now, the other one the hidden -> A: the split address
e_new:  call  e_flip
        ld    a,(E_NEW)
        ret
e_flip: ld    a,(E_H)
        ld    c,a
        rrca
        rrca
        ld    (E_NEW),a
        ld    a,c
        xor   0xC0
        ld    (E_H),a
        ret
; what is ready is to come at E_NXT; until it is taken; the next one a frame later
e_show: ld    a,1
        ld    (E_GO),a
es_1:   halt
        ld    a,(E_GO)
        or    a
        jr    nz,es_1
        ld    hl,(E_NXT)
        inc   hl
        ld    (E_NXT),hl
        ret

; ---- 16K from H00 on: 0
e_clr:  ld    l,0
        xor   a
        ld    b,64
ec_1:   DUP   4
        ld    (hl),a
        inc   l
        EDUP
        jr    nz,ec_1
        inc   h
        djnz  ec_1
        ret

; ---- the piece at page A, address DE into bank C
e_unp:  ld    iy,SH_SC
        ld    (iy+1),a
        ld    (iy+2),e
        ld    (iy+3),d
        ld    (iy+14),c
        ld    a,1
        ld    (iy+0),a
        ld    (iy+9),a
        ld    (iy+4),0
        ld    (iy+5),0x40
        ld    (iy+8),0x80
        ld    (iy+12),0
        ld    (iy+13),0x40
        ld    (iy+15),255
        ld    (iy+16),0x3F
        jp    s_dec

; ---- the next page's data -> E_NXT, E_Q, E_PN
e_next: ld    hl,(E_PP)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (E_NXT),de
        ld    de,E_Q
        ld    bc,7
        ldir
        ld    (E_I),hl
        ld    c,32
        add   hl,bc
        ld    (E_PP),hl
        ret
; its picture: columns -> the hidden page, 80 bytes a row; E_PN: its inks
e_get:  ld    hl,(E_I)
        ld    (E_PN),hl
        ld    a,(E_Q)
        ld    de,(E_Q + 1)
        ld    c,0xC6
        call  e_unp
        ld    a,0xC6
        call  s_cfg
        ld    hl,(E_Q + 3)
        ld    a,(E_H)
        or    h
        ld    h,a
        ld    de,0x4000
        ld    a,(E_Q + 5)
        ld    b,a
et_1:   push  bc
        push  hl
        ld    a,(E_Q + 6)
        ld    b,a
et_2:   ld    a,(de)
        inc   de
        ld    (hl),a
        call  e_down
        djnz  et_2
        pop   hl
        inc   hl
        pop   bc
        djnz  et_1
        ret
e_down: ld    a,h                 ; HL a line down
        add   a,8
        ld    h,a
        and   0x38
        ret   nz
        ld    a,h
        sub   0x40
        ld    h,a
        ld    a,l
        add   a,80
        ld    l,a
        ret   nc
        inc   h
        ret

; ---- a list of the intro's: runs -> the hidden page; HL behind it
e_run:  ld    a,(hl)
        inc   hl
        or    a
        ret   z
        ld    c,a
        ld    a,(hl)              ; how far from the last one's end, + 1; 0: an address
        inc   hl
        or    a
        jr    z,er_1
        dec   a
        add   a,e
        ld    e,a
        jr    nc,er_2
        inc   d
        jr    er_2
er_1:   ld    e,(hl)
        inc   hl
        ld    a,(hl)
        inc   hl
        and   0x3F
        ld    d,a
        ld    a,(E_H)
        or    d
        ld    d,a
er_2:   ld    b,0
        bit   7,c
        jr    nz,er_3
        ldir
        jr    e_run
er_3:   res   7,c
        ld    b,c
        ld    a,(hl)
        inc   hl
er_4:   ld    (de),a
        inc   de
        djnz  er_4
        jr    e_run

; ---- page A's text into the hidden page: its letters cut out of the pattern
e_text: ld    c,a
        ld    a,0xC7
        push  bc
        call  s_cfg
        pop   bc
        ld    l,c                 ; x 96
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        ld    de,E_CEL
        add   hl,de
        push  hl
        pop   ix
        ld    de,E_PAT
        xor   a
ex_1:   ld    (E_I),a             ; row A of letters: from line 13 A on
        ld    c,a
        add   a,a
        add   a,c
        add   a,a
        add   a,a
        add   a,c
        ld    c,a
        and   7
        rlca
        rlca
        rlca
        ld    h,a
        ld    a,(E_H)
        or    h
        ld    h,a
        ld    a,c
        and   0xF8                ; x 10: a row of 80 bytes
        ld    c,a
        ld    b,0
        push  hl
        ld    h,b
        ld    l,c
        add   hl,hl
        add   hl,hl
        add   hl,bc
        add   hl,hl
        ld    bc,1200 + 8
        add   hl,bc
        pop   bc                  ; (B: page, raster)
        ld    a,h
        or    b
        ld    h,a
        ld    b,16
ex_2:   ld    a,(ix+0)
        inc   ix
        cp    255
        call  nz,e_cell
        ld    a,4
        add   a,l
        ld    l,a
        jr    nc,$ + 3
        inc   h
        inc   de
        inc   de
        inc   de
        inc   de
        djnz  ex_2
        ld    hl,12 * 64          ; (the pattern's next 13 lines)
        add   hl,de
        ex    de,hl
        ld    a,(E_I)
        inc   a
        cp    6
        jr    nz,ex_1
        ret
e_cell: push  bc
        push  de
        push  hl
        ld    l,a                 ; x 26
        ld    h,0
        add   hl,hl
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,bc
        add   hl,hl
        add   hl,hl
        add   hl,bc
        ld    bc,E_GLY
        add   hl,bc
        push  hl
        pop   iy
        pop   hl
        push  hl
        ld    b,13
ex_3:   push  bc
        push  hl
        ld    b,2
ex_4:   ld    a,(iy+0)
        inc   iy
        ld    c,a
        and   0xF0
        push  bc
        ld    b,a
        rrca
        rrca
        rrca
        rrca
        or    b
        ld    b,a
        ld    a,(de)
        and   b
        ld    (hl),a
        inc   de
        inc   hl
        ld    a,c
        and   15
        ld    b,a
        rlca
        rlca
        rlca
        rlca
        or    b
        ld    b,a
        ld    a,(de)
        and   b
        ld    (hl),a
        inc   de
        inc   hl
        pop   bc
        djnz  ex_4
        ld    hl,60
        add   hl,de
        ex    de,hl
        pop   hl
        call  e_down
        pop   bc
        djnz  ex_3
        pop   hl
        pop   de
        pop   bc
        ret

; ---- the ways: E_WAY + 336 k: 112 bytes each: address, high (+ 0x80: black, + 0x40: the new text's), low, scroll
e_ways: ld    b,31                ; v x a x 26 / 256, v and - v
ew_1:   push  bc
        ld    c,b
        ld    b,0
        ld    hl,0
        DUP   26
        add   hl,bc
        EDUP
        ex    de,hl
        pop   bc
        ld    h,d                 ; a = 1
        ld    l,e
        ld    c,(E_MUL >> 8) + 1
ew_2:   push  hl
        ld    a,h
        ld    h,c
        ld    l,b
        ld    (hl),a
        neg
        ex    af,af'
        xor   a
        sub   l
        ld    l,a
        ex    af,af'
        ld    (hl),a
        pop   hl
        add   hl,de
        inc   c
        ld    a,c
        cp    (E_MUL >> 8) + 11
        jr    nz,ew_2
        djnz  ew_1
        ld    hl,E_MUL            ; v x 0; 0 x a
        xor   a
ew_3:   ld    (hl),a
        inc   l
        jr    nz,ew_3
        ld    b,10
ew_9:   inc   h
        ld    (hl),a
        djnz  ew_9
        ld    a,0xC7
        call  s_cfg
        ld    ix,E_WAY + E_LIN
        xor   a
ew_4:   ld    (E_K),a
        cp    11
        jr    c,ew_5
        ld    c,a
        ld    a,E_STP + 1
        sub   c
ew_5:   add   a,E_MUL >> 8
        ld    d,a                 ; its table
        exx
        ld    hl,e_rnd            ; aside; + 112: up or down; + 224: when it changes
        exx
        ld    b,0
ew_6:   exx
        ld    a,(hl)
        ld    de,E_LIN
        push  hl
        add   hl,de
        ld    c,(hl)
        add   hl,de
        ld    b,(hl)
        pop   hl
        inc   hl
        push  bc
        exx
        ld    e,a
        ld    a,(de)
        ld    (E_I),a             ; aside
        pop   hl                  ; H: when, L: up or down
        ld    e,l
        ld    a,(de)
        add   a,b
        sub   149 - E_TOP
        cp    96
        jr    nc,ew_b
        ld    c,a
        and   15
        cp    13
        jr    nc,ew_b
        ld    l,a
        ld    a,c                 ; line / 16 x 13 + that
        rrca
        rrca
        rrca
        rrca
        and   15
        ld    c,a
        add   a,a
        add   a,c
        add   a,a
        add   a,a
        add   a,c
        add   a,l
        ld    c,a                 ; the text's line
        ld    a,(E_K)
        cp    h
        ld    a,0
        jr    c,$ + 4
        ld    a,0x40
        push  af
        ld    a,c
        and   0xF8                ; x 5: 40 words a row
        ld    l,a
        ld    h,0
        push  de
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,de
        ld    de,600
        add   hl,de
        ld    a,(E_I)             ; - aside / 8
        sra   a
        sra   a
        sra   a
        neg
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        add   hl,de
        pop   de
        pop   af
        or    h
        ld    (ix-E_LIN),a
        ld    (ix+0),l
        ld    a,c                 ; the raster: line - the screen's
        sub   b
        and   7                   ; (E_TOP is a multiple of 8)
        rlca
        rlca
        rlca
        ld    c,a
        ld    a,(E_I)
        and   7
        or    c
        add   a,a
        or    0x80                ; the border over the 8 pixels where the scroll brings in what is not the line's
        ld    (ix+E_LIN),a
        jr    ew_7
ew_b:   ld    (ix-E_LIN),0x80
        ld    (ix+0),0
        ld    (ix+E_LIN),0
ew_7:   inc   ix
        inc   b
        ld    a,b
        cp    E_LIN
        jp    nz,ew_6
        push  bc
        ld    bc,2 * E_LIN
        add   ix,bc
        pop   bc
        ld    a,(E_K)
        inc   a
        cp    E_STP + 1
        jp    nz,ew_4
        ret

; ---- way A into the set that is not on
e_tab:  ld    hl,E_WAY            ; + 336 A
        ld    bc,3 * E_LIN
        or    a
        jr    z,eb_2
eb_1:   add   hl,bc
        dec   a
        jr    nz,eb_1
eb_2:   push  hl
        ld    a,0xC7
        call  s_cfg
        pop   hl
        ld    a,(E_R + 4)
        xor   128
        ld    (E_NR + 4),a
        ld    e,a
        ld    d,E_TB
        push  de
        exx
        ld    a,(E_OLD)
        ld    b,a
        ld    a,(E_NEW)
        ld    c,a
        ld    d,3
        exx
        ld    b,E_LIN
eb_3:   ld    a,(hl)
        inc   hl
        add   a,a
        jr    c,eb_4
        jp    m,eb_5
        rrca
        exx
        and   d
        or    b
        exx
        ld    (de),a
        inc   e
        djnz  eb_3
        jr    eb_6
eb_5:   rrca
        exx
        and   d
        or    c
        exx
        ld    (de),a
        inc   e
        djnz  eb_3
        jr    eb_6
eb_4:   ld    a,BLK
        ld    (de),a
        inc   e
        djnz  eb_3
eb_6:   pop   de
        inc   d
        push  de
        ld    bc,E_LIN
        ldir
        pop   de
        inc   d
        ld    c,E_LIN
        ldir
        ret

; ---- inks HL -> E_NP and the border (as ink 0), changed by IY's rule; A: the level
e_txi:  call  e_lev               ; the text's, level A
        ld    hl,e_ink
        ld    de,E_NT
        ld    b,3
        jr    ep_1
e_pal:  ld    de,E_NP             ; (E_LV)
        ld    b,16
        call  ep_1
        ld    hl,(E_NP)
        ld    (E_NP + 32),hl
        ret
ep_1:   push  bc
        ld    a,(E_LV)
        ld    c,a
        ld    a,(hl)
        rrca
        rrca
        rrca
        rrca
        call  en_do
        rlca
        rlca
        rlca
        rlca
        ld    b,a
        ld    a,(E_LV + 2)
        ld    c,a
        ld    a,(hl)
        call  en_do
        or    b
        ld    (de),a
        inc   hl
        inc   de
        ld    a,(E_LV + 1)
        ld    c,a
        ld    a,(hl)
        call  en_do
        ld    (de),a
        inc   hl
        inc   de
        pop   bc
        djnz  ep_1
        ret
en_do:  and   15
        jp    (iy)
en_min: cp    c
        ret   c
        ld    a,c
        ret
en_max: cp    c
        ret   nc
        ld    a,c
        ret
en_sub: sub   c
        ret   nc
        xor   a
        ret

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
e_fr:   ld    a,(E_PH)
        or    a
        jr    nz,ef_1
        inc   a                   ; the first time: black
        ld    (E_PH),a
        ld    hl,PAL
        ld    b,34
        xor   a
ef_0:   ld    (hl),a
        inc   l
        djnz  ef_0
        ld    a,32
        ld    (E_R + 2),a
        ld    hl,e_ev
        ld    (bi_top + 1),hl
        ld    hl,e_evs
        ld    de,E_BUF + 1
        ld    bc,e_eve - e_evs
        ldir
        ld    bc,0xBC01
        out   (c),c
        ld    bc,0xBD00 + 40
        out   (c),c
        ld    de,0x3B2E           ; R2 = 46 again
        ld    b,7
        call  hs_mv
        ld    bc,0xBC0C
        out   (c),c
        ld    bc,0xBD00 + BLK
        out   (c),c
        ld    bc,0xBC0D
        out   (c),c
        ld    bc,0xBD00
        out   (c),c
ef_1:   ld    a,(E_GO)
        or    a
        jr    z,ef_4
        ld    hl,(G_T)
        ld    de,(E_NXT)
        or    a
        sbc   hl,de
        jr    c,ef_4
        ld    a,h                 ; the most it came too late
        or    l
        jr    z,ef_2
        ld    a,(E_LAT)
        cp    l
        jr    nc,ef_2
        ld    a,l
        ld    (E_LAT),a
ef_2:   xor   a
        ld    (E_GO),a
        ld    hl,E_NP
        ld    de,E_C0
        ld    bc,8
        ldir
        ld    hl,E_NP
        ld    de,PAL
        ld    c,34
        ldir
        ld    de,E_CT
        ld    c,6
        ldir
        ld    de,E_R
        ld    c,5
        ldir
        ld    a,(E_R + 3)         ; the text's part: its two events, or none
        or    a
        ld    bc,122 | 2 << 8
        jr    nz,$ + 5
        ld    bc,255
        ld    a,c
        ld    (E_BUF + 7),a
        ld    a,b
        ld    (E_BUF + 8),a
ef_4:   ld    hl,E_C0
        ld    de,PAL
        ld    bc,8
        ldir
        ld    a,(E_R)
        ld    (E_BUF + 1),a
        ld    (ASIC_SPLT),a
        ld    a,(E_R + 1)
        ld    (bi_sh + 1),a
        ld    h,0
        ld    l,a
        ld    (ASIC_SSA),hl
        ld    bc,0xBC06
        out   (c),c
        ld    a,(E_R + 2)
        inc   b
        out   (c),a
        ld    a,(B_MODE)          ; mode 0, for the last picture 1
        and   0xFC
        ld    hl,E_MD
        or    (hl)
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        out   (c),a
        ret
; split line; line 1: nothing; 122: mode 1 and the text's inks; 129: the lines
e_evs:  defb  0, 2,0,0,0,0,255, 0,1,0,0,0,E_TOP - 7, 2,2,0,0,0,255, 0
e_eve:

e_cod:  disp  E_RAM
e_ev:   ld    a,(hl)              ; from bi_top; 17 NOPs to the lines
        inc   hl
        inc   hl
        inc   hl
        inc   hl
        or    a
        jp    z,bi_out
        dec   a
        jr    z,ev_md
        push  hl
        push  de
        ld    a,(E_R + 4)
        ld    l,a
        ld    h,E_TB
        ld    e,E_TOP - 1
        ld    c,E_LIN
        ld    d,0
        ld    b,51                ; (the first line's number is written in line 134, character 55)
        djnz  $
ev_1:   ld    b,3                 ; 64 NOPs a line; the registers are written where twist.asm does it: a line's
        djnz  $                   ; address in the last but one before it, its scroll in the border just before it
        ld    a,d
        ld    (ASIC_SSCR),a
        nop
        nop
        ld    a,e
        ld    (ASIC_SPLT),a
        inc   e
        ld    a,(hl)
        ld    (ASIC_SSA),a
        inc   h
        nop
        ld    a,(hl)
        ld    (ASIC_SSA + 1),a
        inc   h
        ld    d,(hl)
        dec   h
        dec   h
        inc   l
        DUP   14
        nop
        EDUP
        dec   c
        jp    nz,ev_1
        ld    b,3
        djnz  $
        ld    a,d
        ld    (ASIC_SSCR),a
        pop   de
        pop   hl
        jp    bi_out
ev_md:  push  hl
        ld    a,(B_MODE)
        and   0xFC
        or    1
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        out   (c),a
        ld    hl,(E_CT)
        ld    (PAL + 2),hl
        ld    hl,(E_CT + 2)
        ld    (PAL + 4),hl
        ld    hl,(E_CT + 4)
        ld    (PAL + 6),hl
        pop   hl
        jp    bi_out
        assert $ <= E_VAR
        ent
e_cde:
        include "end_t.inc"
        assert $ <= END_D
        display "end.asm: ",/D,$ - END_ORG," bytes, ",/D,END_D - $," free"
        ds    END_D - $,0
        incbin "end_d.bin"
        assert $ <= 0x10000
