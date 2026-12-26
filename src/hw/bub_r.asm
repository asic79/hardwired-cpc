; bub_r.asm - what bubbles.asm runs from its cart page (the start of the tables' page): the small balls at 50 Hz.
; A picture of them stays for two frames.  The main program draws each halfway from its place in the picture before and notes its own place;
; in the second frame the interrupt puts those of the screen that is shown there.  (Never a guess ahead: a slow one then went back and forth.)
; Only the dots had this before: the balls of 3 and 5 pixels jumped 3 pixels every second frame ("jittery").
        include "bub_n.inc"
        include "bub_s.inc"
UT_L    equ   0x78                ; the balls' own places, 3 bytes each as in U_LIST: from here on in the pages of DM_S (screen 0), U_WHO (1)

        org   BUB_R
        jp    u_mv
        jp    um_m
        jp    ur_all
        jp    ur_mid
        assert $ == BUB_R + UG_AT
        include "bub_tab.inc"    ; ug_tab, uc_tab, uc_0 ..
        assert uc_tab == BUB_R + UC_AT && UC_AT + 48 <= 256

; ---- u_show: the 16 sprites' x, y, magnification
ur_all: rept  16
        ldi
        ldi
        ldi
        ldi
        ldi
        inc   l
        inc   l
        inc   l
        inc   e
        inc   e
        inc   e
        endr
        ret

; ---- a ball: E = its x (low byte), B = x / 2, C = its byte, D = its line (the middle), uw_s + 1 its size x 16; IYH = the frame; the alternate L = its number.
; (Every NOP counts: 13 of them a picture, and a picture that is not ready after two frames takes four.)
um_m:   exx
        ld    a,l
        exx
        cp    120                 ; the point
        jr    c,mm_1
        sub   120
        cp    120
        jr    c,mm_1
        sub   120
mm_1:   ld    l,a                 ; its place is noted; B, IXL: half the way back to where it was two frames ago
        ld    h,DM_X >> 8
        ld    a,(hl)
        ld    (hl),b
        sub   b
        ld    b,a
        inc   h
        ld    a,(hl)
        ld    (hl),d
        sub   d
        inc   a
        sra   a
        ld    ixl,a
        ld    h,DM_S >> 8         ; was it seen then?
        ld    a,(hl)
        ld    ixh,a
        ld    a,iyh
        ld    (hl),a
        sub   ixh
        cp    2
        jr    nz,mm_0
        ld    a,b                 ; out on one side, in on the other?
        add   a,16
        cp    33
        jr    nc,mm_0
        ld    a,ixl
        add   a,16
        cp    33
        jr    nc,mm_0
        ld    a,(um_bd + 1)       ; the text's lines
        dec   a
        jr    nz,mm_3
        ld    a,ixl
        add   a,d
        sub   90
        cp    22
        jr    nc,mm_3
mm_0:   ld    b,0
        ld    ixl,b
mm_3:   ld    a,(uw_s + 1)
        cp    BUB_DOT * 16
        jr    c,mm_b

        ld    a,(um_dp + 1)       ; a dot
        cp    0xFE                ; (full: never the balls' list)
        jr    z,mm_out
        push  de
        ld    l,d                 ; its own place
        ld    h,U_RLO >> 8
        ld    a,(hl)
        add   a,c
        ld    e,a
        inc   h
        ld    a,(um_sd + 1)
        adc   a,(hl)
        ld    d,a
        ld    a,(um_dp + 1)
        bit   7,d                 ; screen 0 (0xC0): the first half
        jr    z,$ + 4
        sub   0x80
        ld    l,a
        ld    h,DM_A >> 8
        ld    (hl),e
        inc   l
        ld    (hl),d
        ld    a,l
        rrca                      ; (it is odd: bit 7 is set)
        ld    l,a
        ld    h,DM_X >> 8
        pop   de
        ld    a,e
        and   3
        add   a,um_ds & 255
        ld    (hl),a              ; which pixel
        ld    a,e                 ; and halfway
        and   3
        add   a,b
        ld    e,a
        sra   a
        sra   a
        add   a,c
        ld    c,a
        ld    a,ixl
        add   a,d
        ld    l,a
        ld    h,U_RLO >> 8
        ld    a,(hl)
        add   a,c
        ld    c,a
        inc   h
        ld    a,(um_sd + 1)
        adc   a,(hl)
        ld    b,a
        ld    a,e
        and   3
        add   a,um_ds & 255
        ld    l,a
        ld    h,um_ds >> 8
        ld    a,(hl)
        ld    (bc),a
        ld    hl,(um_dp + 1)
        ld    (hl),c
        inc   l
        ld    (hl),b
        inc   l
        ld    a,l
        ld    (um_dp + 1),a
mm_out: exx
        ret

mm_b:   dec   d                   ; 3 pixels: its first line
        ld    ixh,U_TAB & 255
        cp    12 * 16
        jr    nc,mm_4
        dec   d                   ; 5
        ld    ixh,(U_TAB & 255) + 8
mm_4:   ld    hl,(um_li + 1)      ; is the list full?  It is if the interrupt had no time for
        ld    a,l                 ; u_spr for a while (FAR is old then); the dots come after it
        cp    3 * U_BALLS
        jr    nc,mm_out
        add   a,UT_L
        ld    l,a
        bit   0,h
        ld    h,DM_S >> 8
        jr    z,$ + 4
        ld    h,U_WHO >> 8
        ld    (hl),d              ; its own place
        inc   l
        ld    (hl),c
        inc   l
        ld    a,e
        and   3
        ld    e,a
        add   a,a
        add   a,ixh
        ld    (hl),a
        ld    a,e                 ; and halfway
        add   a,b
        ld    e,a
        sra   a
        sra   a
        add   a,c
        ld    c,a
        ld    a,ixl
        add   a,d
        ld    d,a
        ld    hl,(um_li + 1)
        ld    (hl),a
        inc   l
        ld    (hl),c
        inc   l
        ld    a,e
        and   3
        add   a,a
        add   a,ixh
        ld    e,a
        or    0x10                ; (the list is for erasing)
        ld    (hl),a
        inc   l
        ld    a,l
        ld    (um_li + 1),a
        ld    l,d
        ld    d,U_TAB >> 8
        ld    a,(de)
        ld    ixl,a
        inc   e
        ld    a,(de)
        ld    ixh,a
        ld    a,(um_sd + 1)
        ld    b,a
        ld    h,U_RLO >> 8
        ld    de,mm_out
        push  de
        jp    (ix)

; ---- the frame between: each sprite as it was shown now (U_MID), halfway to where its point is then (U_SLOT, on whatever sprite)
ur_mid:  xor   a
        ld    (V.MNUP),a
        ld    a,U_MID >> 8
        ld    (us_set + 1),a
        ld    hl,V.MTOPL
        ld    (us_t + 1),hl
        ld    a,l
        add   a,2 * CROSS
        ld    (us_tl + 1),a
        ld    hl,V.MBOTL
        ld    (us_b + 1),hl
        ld    a,l
        add   a,2 * CROSS
        ld    (us_bl + 1),a
        ld    c,120
uv_1:   ld    a,c
        or    7
        ld    l,a
        ld    h,U_MID >> 8
        ld    e,(hl)              ; its point
        sub   3
        ld    l,a
        ld    (hl),0
        ld    a,e
        inc   a
        jr    z,uv_3              ; (it had none)
        ld    d,U_WHO >> 8
        ld    a,(de)
        ld    b,a
        or    7
        ld    l,a
        ld    h,U_SLOT >> 8
        ld    a,(hl)
        cp    e
        jp    nz,um_st            ; no sprite any more
        ld    l,b                 ; where it is then: BE = y, DA = x
        ld    a,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    e,(hl)
        inc   l
        ld    b,(hl)
        ld    h,U_MID >> 8
        ld    l,c
        add   a,(hl)
        inc   l
        ld    iyl,a
        ld    a,d
        adc   a,(hl)
        inc   l
        ld    d,a
        sra   d
        ld    a,iyl
        rra
        ld    iyl,a
        ld    a,e
        add   a,(hl)
        inc   l
        ld    e,a
        ld    a,b
        adc   a,(hl)
        rra
        ld    a,e
        rra
        cp    4                   ; one that crosses a rule?
        jr    c,uv_2
        cp    217 - 15
        jr    nc,uv_2
        ld    (hl),0              ; us_set, for all others
        dec   l
        ld    (hl),a
        dec   l
        ld    (hl),d
        dec   l
        ld    a,iyl
        ld    (hl),a
        ld    a,l
        add   a,4
        ld    l,a
        ld    (hl),MAG
        jr    uv_3
uv_2:   add   a,7
        ld    b,a
        ld    a,iyl
        ld    e,a
        ld    a,b
        call  us_set
uv_3:   ld    a,c
        sub   8
        ld    c,a
        jp    nc,uv_1
        call  us_q
        ld    a,U_SLOT >> 8
        ld    (us_set + 1),a
        ld    a,(V.TOPL & 255) + 2 * CROSS
        ld    (us_tl + 1),a
        ld    a,(V.BOTL & 255) + 2 * CROSS
        ld    (us_bl + 1),a

        ret

; ---- u_mid: a sprite (C) that is none in the next frame but one: it goes halfway to where its point (A) is then (as the others), and that is noted: there the
; small balls' next picture goes on from.  If it is not to be seen then, it stays if it is far
um_st:
        ld    a,c
        or    5
        ld    l,a
        ld    h,U_MID >> 8
        ld    a,(hl)
        cp    6
        jp    c,uv_3
        push  bc
        push  de
        ld    a,0xC9              ; the sprites' own code gives the place: it returns where it would look at the size
        ld    (ux_s),a
        ld    d,BP_X >> 8
        ld    a,(us_x + 1)
        ex    de,hl
        add   a,(hl)
        ex    af,af'
        exx
        ld    d,0x80              ; (it is not seen: it returns with this)
        exx
        call  us_pt
        ld    a,0x3E
        ld    (ux_s),a
        ld    a,d
        cp    0x80
        jr    z,ms_1
        pop   hl
        pop   bc
        ld    a,l                 ; the point
        ex    af,af'
        ld    l,c
        ld    h,U_MID >> 8
        ld    a,(hl)              ; x: 16 bits
        inc   l
        add   a,e
        ld    e,a
        ld    a,(hl)
        inc   l
        adc   a,d
        ld    d,a
        sra   d
        rr    e
        ld    a,(ux_y + 1)        ; y: -8 to 223
        sub   7
        cp    0xE0
        ccf
        sbc   a,a
        ld    b,a
        ld    a,(ux_y + 1)
        sub   7
        add   a,(hl)
        inc   l
        ld    l,(hl)
        ld    h,a
        ld    a,l
        adc   a,b
        rra
        ld    a,h
        rra
        add   a,7
        ld    b,a
        sub   10                  ; only where small balls can be
        cp    196
        jr    nc,ms_2
        ld    a,e
        sub   632 & 255
        ld    a,d
        sbc   a,632 >> 8
        jr    nc,ms_2
        ex    af,af'
        ld    l,a
        ld    h,DM_Y >> 8
        ld    (hl),b
        dec   h
        push  de
        srl   d
        rr    e
        srl   d
        rr    e
        ld    (hl),e
        pop   de
        ld    h,DM_S >> 8
        ld    a,(V.WOT)
        ld    (hl),a
ms_2:   ld    a,b
        call  us_set
        jp    uv_3
ms_1:   pop   de
        pop   bc
        ld    l,c                 ; it stays
        ld    h,U_MID >> 8
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        add   a,7
        call  us_set
        jp    uv_3

; ---- the interrupt, every frame: is it the second one of a picture?
u_mv:   ld    a,(bi_sh + 1)       ; the screen shown: 0x30 (0) or 0 (1)
        ld    hl,DM_V
        cp    (hl)
        jr    z,mv_1
        ld    (hl),a
        inc   l
        ld    (hl),1
        ret
mv_1:   inc   l
        ld    a,(hl)
        or    a
        ret   z
        ld    (hl),0
        ld    a,(DM_V)            ; the balls first
        or    a
        ld    hl,U_LIST
        ld    b,0xC0
        ld    iyh,DM_S >> 8
        jr    nz,mv_4
        inc   h
        ld    b,0
        ld    iyh,U_WHO >> 8
mv_4:   ld    a,(hl)
        cp    0xFF
        jr    z,mv_d
        ld    e,l
        ld    d,h
        ld    a,l
        add   a,UT_L
        ld    l,a
        ld    a,iyh
        ld    h,a                 ; HL: where it is to be, DE: where it is
        push  hl
        ld    a,(de)
        cp    (hl)
        jr    nz,mv_5
        inc   l
        inc   e
        ld    a,(de)
        cp    (hl)
        jr    nz,mv_6
        inc   l
        inc   e
        ld    a,(de)
        and   0xEF
        cp    (hl)
        jr    nz,mv_7
        pop   hl                  ; there already
        ex    de,hl
        inc   l
        jr    mv_4
mv_7:   dec   e
mv_6:   dec   e
mv_5:   ex    de,hl
        push  hl
        call  mv_c
        pop   de
        pop   hl
        push  hl
        ld    a,(hl)
        ld    (de),a
        inc   l
        inc   e
        ld    a,(hl)
        ld    (de),a
        inc   l
        inc   e
        ld    a,(hl)
        or    0x10
        ld    (de),a
        inc   e
        pop   hl
        push  de
        call  mv_c
        pop   hl
        jr    mv_4
mv_c:   ld    a,(hl)              ; the code of the three bytes at HL, on screen B
        inc   l
        ld    c,(hl)
        inc   l
        ld    e,(hl)
        ld    d,U_TAB >> 8
        ld    l,a
        ld    h,U_RLO >> 8
        ld    a,(de)
        ld    ixl,a
        inc   e
        ld    a,(de)
        ld    ixh,a
        jp    (ix)

mv_d:   ld    hl,V.ND
        ld    de,U_DOTS
        ld    a,(DM_V)
        or    a
        ld    bc,0x0080           ; where in the pages: addresses, bytes
        jr    nz,mv_2
        inc   l
        inc   d
        ld    bc,0x80C0
mv_2:   ld    a,(hl)
        or    a
        ret   z
        ld    iyl,a
        ld    l,b
        ld    h,DM_A >> 8
        ld    a,c
        exx
        ld    l,a
        ld    h,DM_X >> 8
        ld    d,um_ds >> 8
        exx
mv_3:   ld    a,(de)
        ld    c,a
        inc   e
        ld    a,(de)
        ld    b,a
        xor   a
        ld    (bc),a
        dec   e
        ld    a,(hl)
        inc   l
        ld    c,a
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   l
        ld    b,a
        ld    (de),a
        inc   e
        exx
        ld    e,(hl)
        inc   l
        ld    a,(de)
        exx
        ld    (bc),a
        dec   iyl
        jr    nz,mv_3
        ret
        assert $ <= BUB_R + 0xC00
        display "bub_r.asm: ",/D,$ - BUB_R," bytes"
