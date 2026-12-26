; elarows.inc - lines of the elastic blob (elastic.asm).  "Line" is here a row of two
; screen lines, 0-127, the same in both (the second is at + 0x800).
; Noted of what a screen has, four pages by line number: U the first byte that is not the
; field's, L and R the curve's first and last, S the shade's last (S_U ...); and which
; lines (E_OLD: the curve's first, the shade's last).  Strictly between L and R all is
; the curve's.  Drawing: the right edges, then the left ones, bottom up, the edges popped:
; an interrupt's return address and AF then lie on those just used, so what is needed later is
; kept (e_sav) or goes on a list: the lines with more to do.
BLOB    equ   0xF0
SHADE   equ   0x0F
; the unseen part of 0x4000's lines (0x280-0x7FF of every 0x800) is free
S_U0    equ   0x4300              ; 4 pages: 0xC000's
S_U1    equ   0x4B00              ; 0x0000's
S_U2    equ   0x5300              ; the lines there once
T_L     equ   0x5B00              ; by an edge's low byte: left edge
T_R     equ   0x5C00              ; the curve's end, the shade goes on
T_S     equ   0x5D00              ; the shade's end
Q_ODD   equ   0x7A80              ; lines with both edges in a byte: 9 bytes each
Q_OUT   equ   0x7F00              ; lines beside the screen
Q_SH    equ   0x5E80              ; lines with a shade on the left: 5 bytes each
; variables
W_A     equ   0x9680              ; the lines to draw: first, after the last
W_B     equ   0x9682
W_NT    equ   0x9684              ; the new curve's first line, the one after its last
W_NB    equ   0x9686
W_OT    equ   0x9688              ; the old: its first, its shade's last
W_OB    equ   0x968A
W_L     equ   0x968C              ; the new edges, line 0's
W_R     equ   0x968E
W_BASE  equ   0x9690              ; the address of line W_L0 (a multiple of 8)
W_L0    equ   0x9692
W_PG    equ   0x9693              ; the page S_U
E_OLD   equ   0x9694              ; 3 x W_OT, W_OB
W_T     equ   0x96A0              ; 4 bytes
W_SAV   equ   0x96A4              ; where, 8 bytes

; ---- the picture of E_NEW on the screen with notes A and lines noted at HL
e_with: ld    (W_PG),a
        ld    (el_u + 1),a
        add   a,2
        ld    (er_l1 + 1),a
        ld    (er_l2 + 1),a
        ld    (el_r + 1),a
        ld    de,W_OT
        ld    bc,4
        push  hl
        ldir
        pop   de
        ld    hl,(E_NEW + 1)
        ld    bc,(E_NEW + 3)
        ld    a,l
        cp    c
        jr    nz,ew_0
        ld    a,h
        cp    b
        jr    nz,ew_0
        ld    hl,1000             ; nothing at all: far away
        ld    b,h
        ld    c,l
ew_0:   ld    (W_NT),hl
        ld    (W_NB),bc
        ex    de,hl
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (hl),c
        inc   hl
        ld    (hl),b
        ld    a,(E_NEW)
        or    a
        ld    hl,E_L0 + 510
        ld    de,E_R0 + 510
        jr    z,ew_1
        ld    hl,E_L1 + 510
        ld    de,E_R1 + 510
ew_1:   ld    (W_L),hl
        ld    (W_R),de
        ret

; HL = the smaller / the greater of HL, BC (signed)
e_min:  ld    a,l
        sub   c
        ld    a,h
        sbc   a,b
        ret   m
        ld    h,b
        ld    l,c
        ret
e_max:  ld    a,l
        sub   c
        ld    a,h
        sbc   a,b
        ret   p
        ld    h,b
        ld    l,c
        ret

; lines HL up to DE -> those of them in W_A up to W_B; carry: none
e_cut:  ld    bc,(W_A)
        call  e_max
        ex    de,hl
        ld    bc,(W_B)
        call  e_min
        ex    de,hl
        ld    a,l
        sub   e
        ld    a,h
        sbc   a,d
        ccf
        ret                       ; (both are 0-1000 now)

; line L -> DE = its address (keeps HL)
e_addr: push  hl
        ld    a,(W_L0)
        ld    e,a
        ld    a,l
        sub   e
        ld    e,a
        and   0xFC                ; x 20
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        ld    b,h
        ld    c,l
        add   hl,hl
        add   hl,hl
        add   hl,bc
        ld    a,e
        and   3
        add   a,a
        add   a,a
        add   a,a
        add   a,a
        add   a,h
        ld    h,a
        ld    bc,(W_BASE)
        add   hl,bc
        ex    de,hl
        pop   hl
        ret

; ---- lines W_A up to W_B
e_rows: ld    hl,(W_OB)           ; 1. what will not be there: above the curve ...
        inc   hl
        push  hl
        ld    bc,(W_NT)
        call  e_min
        ex    de,hl
        ld    hl,(W_OT)
        call  e_clr
        ld    hl,(W_NB)           ; ... and below its shade
        inc   hl
        ld    bc,(W_OT)
        call  e_max
        pop   de
        push  de
        call  e_clr
        ld    hl,(W_NB)           ; 2. new lines: as if only the right edge had been there
        ld    bc,(W_OT)
        call  e_min
        ex    de,hl
        ld    hl,(W_NT)
        ld    a,2
        call  e_fresh
        pop   hl
        ld    bc,(W_NT)
        call  e_max
        ld    de,(W_NB)
        ld    a,2
        call  e_fresh
        ld    hl,(W_OB)           ; the shade's last had no curve
        ld    bc,(W_NT)
        ld    a,l
        sub   c
        ld    a,h
        sbc   a,b
        jr    c,ew_2
        ld    de,(W_NB)
        ld    a,l
        sub   e
        ld    a,h
        sbc   a,d
        jr    nc,ew_2
        ld    d,h
        ld    e,l
        inc   de
        xor   a
        call  e_fresh
ew_2:   ld    hl,(W_NT)           ; 3. the curve's lines
        ld    de,(W_NB)
        call  e_cut
        jr    c,ew_3
        ld    bc,Q_SH
        ld    (el_q + 1),bc
        ld    bc,Q_ODD
        ld    (er_q + 1),bc
        xor   a
        ld    (er_z + 1),a
        push  hl
        push  de
        call  e_right
        pop   de
        pop   hl
        call  e_left
        call  e_odd
        call  e_lsh
        call  e_none
ew_3:   ld    hl,(W_NB)           ; 4. the shade's last line
        ld    d,h
        ld    e,l
        inc   de
        call  e_cut
        ret   c
        call  e_line
        ld    de,(W_OT)           ; was there something?
        ld    a,l
        sub   e
        ld    a,h
        sbc   a,d
        jr    c,ew_4
        ld    de,(W_OB)
        ld    a,e
        sub   l
        ld    a,d
        sbc   a,h
        call  nc,e_wipe
ew_4:   ld    a,iyl
        ld    l,a
        dec   l
        push  hl
        call  e_xl
        ld    de,0x80             ; (may be beside the screen: then nothing)
        add   hl,de
        ex    (sp),hl
        call  e_xr
        call  e_two
        pop   de                  ; DE, HL = from, to
e_shade:                          ; its notes, its pixels
        ld    a,(W_PG)
        ld    b,a
        ld    a,iyl
        ld    c,a
        ld    a,d
        cp    80
        jr    c,es_1
        ld    a,79
es_1:   ld    (bc),a
        inc   b
        inc   b
        inc   b
        ld    a,h
        ld    (bc),a
        ld    a,SHADE
        jp    e_run

e_two:  ld    bc,0x80             ; HL 2 pixels on, up to the last of the line
        add   hl,bc
        ld    a,h
        cp    80
        ret   c
        ld    hl,0x4FC0
        ret

; line L's left / right edge -> HL
e_xl:   ld    de,(W_L)
        jr    ex_1
e_xr:   ld    de,(W_R)
ex_1:   ld    h,0
        add   hl,hl
        ex    de,hl
        or    a
        sbc   hl,de
        ld    a,(hl)
        inc   hl
        ld    h,(hl)
        ld    l,a
        ret

; IYL = line L, IX = its address (keeps HL)
e_line: ld    a,l
        ld    iyl,a
        call  e_addr
        push  de
        pop   ix
        ret

; line IYL (IX): bytes U to S are empty again
e_wipe: ld    a,(W_PG)
        ld    h,a
        ld    a,iyl
        ld    l,a
        ld    e,(hl)
        inc   h
        inc   h
        inc   h
        ld    a,(hl)
        sub   e
        inc   a
        push  ix
        pop   hl
        ld    d,0
        add   hl,de
; A bytes from HL on, on both lines, become 0 / the curve's: HL goes on behind them, all
; else stays
e_fz:   cp    5
        jr    nc,e_fz2
e_fz1:  ld    (hl),0
        set   3,h
        ld    (hl),0
        res   3,h
        inc   hl
        dec   a
        jr    nz,e_fz1
        ret
e_fz2:  add   a,a
        cpl
        add   a,(E_FILL & 255) + 161
        ld    (e_f1 + 1),a
        ld    (e_f2 + 1),a
        xor   a
e_f0:   ld    (e_f3 + 1),hl
e_f1:   call  E_FILL
e_f3:   ld    hl,0
        set   3,h
e_f2:   call  E_FILL
        ld    a,ixh               ; (a rule is an odd line: only that)
        and   8
        ret   nz
        res   3,h
        ret
e_fb:   cp    5
        jr    nc,e_fb2
e_fb1:  ld    (hl),BLOB
        set   3,h
        ld    (hl),BLOB
        res   3,h
        inc   hl
        dec   a
        jr    nz,e_fb1
        ret
e_fb2:  add   a,a
        cpl
        add   a,(E_FILL & 255) + 161
        ld    (e_f1 + 1),a
        ld    (e_f2 + 1),a
        ld    a,BLOB
        jr    e_f0

; lines HL up to DE go
e_clr:  call  e_cut
        ret   c
ek_1:   push  hl
        push  de
        call  e_line
        call  e_wipe
        pop   de
        pop   hl
        inc   hl
        ld    a,l
        cp    e
        jr    nz,ek_1
        ret

; lines HL up to DE: L and R are the new right edge's byte; A = 2: U and S too
e_fresh:
        ld    (ef_a + 1),a
        call  e_cut
        ret   c
        ld    a,e
        sub   l
        ld    b,a
        ld    a,(W_PG)
        ld    d,a
        ld    e,l
        ex    de,hl               ; HL = the notes
        ld    d,0
        push  hl
        ld    hl,(W_R)
        inc   hl
        or    a
        sbc   hl,de
        sbc   hl,de
        ex    de,hl
        pop   hl                  ; DE = the edge's high byte
ek_2:   ld    a,(de)
        dec   de
        dec   de
        ld    c,h
        inc   h
        ld    (hl),a
        inc   h
        ld    (hl),a
        ld    h,c
        push  af
ef_a:   ld    a,0
        or    a
        jr    z,ek_3
        pop   af
        ld    (hl),a
        inc   h
        inc   h
        inc   h
        ld    (hl),a
        ld    h,c
        push  af
ek_3:   pop   af
        inc   l
        djnz  ek_2
        ret

; pixels DE to HL (1/64) of line IX in the byte A's colour
e_run:  ld    (en_c + 1),a
        ld    a,h
        sub   d
        ret   c
        jr    nz,en_1
        ld    a,l
        cp    e
        ret   c
en_1:   ld    b,E_TAB >> 8
        ld    a,l
        and   0xC0
        or    7
        ld    c,a
        ld    a,(bc)
        ld    (en_l + 1),a        ; the last byte's pixels
        ld    a,e
        and   0xC0
        or    3
        ld    c,a
        ld    a,(bc)
        ld    c,a                 ; C = the first's
        ld    a,h
        sub   d
        ld    b,a                 ; more bytes
        ld    e,d
        ld    d,0
        push  ix
        pop   hl
        add   hl,de
        ld    a,b
        or    a
        jr    nz,en_2
        ld    a,(en_l + 1)
        and   c
        ld    c,a
        jr    en_3
en_2:   call  en_3
        inc   hl
        dec   b
        jr    z,en_l
        ld    a,b
        add   a,a
        cpl
        add   a,(E_FILL & 255) + 161
        ld    (e_f1 + 1),a
        ld    (e_f2 + 1),a
        ld    a,(en_c + 1)
        call  e_f0
en_l:   ld    c,0
en_3:   call  en_4                ; the pixels C at HL, on both lines
        set   3,h
        call  en_4
        ld    a,ixh               ; (a rule is an odd line: that one only)
        and   8
        ret   nz
        res   3,h
        ret
en_4:   ld    a,(hl)
en_c:   xor   0                   ; the colour where C is set
        and   c
        xor   (hl)
        ld    (hl),a
        ret

; ---- the lists
e_odd:  ld    hl,Q_ODD            ; line, L, L above, R, R above: made anew
eo_a:   ld    de,(er_q + 1)
        or    a
        sbc   hl,de
        ret   z
        add   hl,de
        ld    a,(hl)
        inc   hl
        push  hl
        ld    l,a
        call  e_line
        call  e_wipe
        pop   hl
        call  eo_get
        call  eo_get2
        push  hl
        call  eo_r
        pop   hl
        jr    eo_a
eo_get: ld    de,eo_l + 1         ; L, L above
        ldi
        ldi
        ld    de,eo_l1 + 1
        ldi
        ldi
        ret
eo_get2:
        ld    de,eo_r + 1         ; R, R above
        ldi
        ldi
        ld    de,eo_r1 + 1
        ldi
        ldi
        ret
eo_r:   ld    hl,0                ; beside the screen (on a rule): nothing
        ld    a,h
        or    l
        ret   z
eo_l:   ld    de,0
        ld    a,e
        inc   a
        jr    nz,eo_c
        ld    a,d
        cp    0x4F
        ret   z
eo_c:   push  de
        push  hl
eo_r1:  ld    hl,0
        call  e_two
        ld    bc,(eo_r + 1)
        call  eu_max
        push  hl
eo_l1:  ld    hl,0
        ld    bc,0x80
        add   hl,bc
        ld    bc,(eo_l + 1)
        call  eu_min
        ex    de,hl
        pop   hl
        call  e_shade
        pop   hl
        pop   de
        ld    a,BLOB
        jp    e_run

e_none: ld    a,(er_z + 1)        ; nothing at all on these
        or    a
        ret   z
        ld    b,a
        ld    hl,Q_OUT
eo_n:   push  bc
        push  hl
        ld    l,(hl)
        call  e_line
        call  e_wipe
        pop   hl
        pop   bc
        inc   l
        djnz  eo_n
        ret

e_lsh:  ld    hl,Q_SH             ; line, L, L above: the shade between them
eo_d:   ld    de,(el_q + 1)
        or    a
        sbc   hl,de
        ret   z
        add   hl,de
        ld    a,(hl)
        inc   hl
        push  hl
        ld    l,a
        call  e_line
        pop   hl
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        push  hl
        ld    hl,0x80
        add   hl,bc
        ld    a,l                 ; whole pixels
        and   0xC0
        ld    l,a
        ld    a,e
        and   0xC0
        ld    e,a
        ex    de,hl
        ld    bc,-0x40
        add   hl,bc
        ld    a,l
        sub   e
        ld    a,h
        sbc   a,d
        jr    c,eo_e
        ld    a,(W_PG)
        ld    b,a
        ld    a,iyl
        ld    c,a
        ld    a,(bc)
        cp    d                   ; (it may begin farther left already)
        jr    c,eo_f
        ld    a,d
        ld    (bc),a
eo_f:   ld    a,SHADE
        call  e_run
eo_e:   pop   hl
        jr    eo_d

eu_min: ld    a,l                 ; as e_min, e_max for places
        sub   c
        ld    a,h
        sbc   a,b
        ret   c
        ld    h,b
        ld    l,c
        ret
eu_max: ld    a,l
        sub   c
        ld    a,h
        sbc   a,b
        ret   nc
        ld    h,b
        ld    l,c
        ret

; ---- lines HL up to DE: IYL = the last, IYH = how many, IX = its address, BC = 2 x it
e_from: ld    a,e
        sub   l
        ld    iyh,a
        dec   de
        ex    de,hl
        call  e_line
        ld    h,0
        add   hl,hl
        ld    b,h
        ld    c,l
        ret
e_sav:  ld    bc,-6               ; four edges where SP starts: two calls, an interrupt, its AF
        add   hl,bc
        ld    (W_SAV),hl
        ld    de,W_SAV + 2
        ld    bc,8
        ldir
        dec   hl
        dec   hl
        ret
e_rst:  ld    de,(W_SAV)
        ld    hl,W_SAV + 2
        ld    bc,8
        ldir
        ret
        macro UPLINE
        ld    a,ixh               ; the line above
        sub   16
        ld    ixh,a
        cpl
        and   0x30
        jr    nz,.u
        ld    de,0x4000 - 80
        add   ix,de
.u:     dec   iyl
        dec   iyh
        endm
        macro PLACE reg
        ld    a,ixl
        add   a,reg
        ld    l,a
        ld    a,ixh
        adc   a,0
        ld    h,a
        endm

; ---- left edges
e_left: call  e_from
        ld    hl,(W_L)
        or    a
        sbc   hl,bc
        call  e_sav
        ld    (el_s + 1),sp
        ld    sp,hl
        ld    b,T_L >> 8
el_a:   pop   de                  ; this line's
        pop   hl                  ; the one's above
        push  hl
        ld    a,l
        sub   e
        ld    l,a
        ld    a,h
        sbc   a,d
        jp    m,el_m              ; it is more to the left
el_b:   ld    c,e
        ld    a,(bc)
        ex    af,af'
        ld    a,iyl
        ld    l,a
el_u:   ld    h,0
        ld    e,(hl)
        ld    (hl),d
        inc   h
        ld    a,(hl)
        ld    (hl),d
        sub   d
        ld    c,a                 ; the curve was so much farther right
        ld    a,e
        cp    d
        jr    c,el_c
        PLACE d
el_d:   ex    af,af'
        ld    (hl),a
        set   3,h
        ld    (hl),a
        dec   c
        jp    p,el_f
el_e:   UPLINE
        jp    nz,el_a
el_s:   ld    sp,0
        jr    e_rst
el_m:   inc   a
        jr    nz,el_h
        bit   7,l
        jr    nz,el_b
el_h:   pop   hl                  ; its shade is seen
        push  hl
        ex    de,hl
        ld    (el_w + 1),hl
el_q:   ld    hl,Q_SH
        ld    a,iyl
        ld    (hl),a
        inc   hl
        ld    a,(el_w + 1)
        ld    (hl),a
        inc   hl
        ld    a,(el_w + 2)
        ld    (hl),a
        inc   hl
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (el_q + 1),hl
el_w:   ld    de,0
        jr    el_b
el_c:   PLACE e                   ; it was farther left: clear
        ld    a,d
        sub   e
        call  e_fz
        jr    el_d
el_f:   ld    a,iyl               ; it was farther right: fill, up to the new right edge
        ld    e,a
        ld    a,d                 ; (n)
        cpl                       ; -n - 1
el_r:   ld    d,0
        ex    de,hl
        add   a,(hl)              ; its byte - n - 1 can be filled
        ex    de,hl
        dec   a
        jp    m,el_e
        cp    c
        jr    nc,el_k
        ld    c,a
el_k:   res   3,h
        inc   hl
        ld    a,c
        inc   a
        call  e_fb
        jp    el_e

; ---- right edges
; B = the shade's last byte, D = the curve's, E = that one's pixels
        macro RIGHT what
        ld    a,iyl
        ld    l,a
what:   ld    h,0                 ; (R's page)
        ld    a,(hl)
        ld    (hl),d
        ex    af,af'
        inc   h
        ld    a,(hl)
        ld    (hl),b
        sub   b
        jr    z,.a
        call  nc,er_clr
.a:     ex    af,af'
        cp    d
        call  c,er_fil
        PLACE d
        ld    (hl),e
        endm
e_right:
        call  e_from
        ld    hl,(W_L)            ; HL' = the left edge's high byte
        or    a
        sbc   hl,bc
        inc   hl
        push  hl
        exx
        pop   hl
        exx
        ld    hl,(W_R)
        or    a
        sbc   hl,bc
        call  e_sav
        ld    (er_s + 1),sp
        ld    sp,hl
er_a:   pop   de
        pop   hl
        push  hl
        exx
        ld    a,(hl)
        inc   hl
        inc   hl
        exx
        cp    d
        jp    nc,er_odd
er_o:   ld    a,l                 ; the shade: the line above's end, 2 pixels on ...
        add   a,0x80
        ld    c,a
        ld    a,h
        adc   a,0
        ld    b,a
        cp    80
        jr    nc,er_b
er_c:   ld    a,c
        sub   e
        ld    a,b
        sbc   a,d
        jr    nc,er_d
        ld    b,d                 ; ... or this one's own
        ld    c,e
er_d:   ld    a,b
        cp    d
        jp    nz,er_2
        ld    a,c                 ; all in one byte
        rrca
        rrca
        xor   e
        and   0x30
        xor   e
        or    0x0F
        ld    l,a
        ld    h,E_TAB >> 8
        ld    e,(hl)
        RIGHT er_l1
        set   3,h
        ld    (hl),e
er_e:   UPLINE
        jp    nz,er_a
er_s:   ld    sp,0
        jp    e_rst
er_b:   ld    bc,0x4FC0
        jr    er_c
er_2:   ld    h,T_R >> 8
        ld    l,e
        ld    e,(hl)
        inc   h
        ld    l,c
        ld    c,(hl)              ; C = the shade's last pixels
        RIGHT er_l2
        ld    a,b
        sub   d
        inc   hl
        dec   a
        jr    nz,er_f
        ld    (hl),c
        set   3,h
        ld    (hl),c
        dec   hl
        ld    (hl),e
        jp    er_e
er_f:   ld    b,a                 ; (B is not needed any more)
er_g:   ld    (hl),SHADE
        inc   hl
        djnz  er_g
        ld    (hl),c
        set   3,h
        ld    (hl),c
        ld    b,a
er_h:   dec   hl
        ld    (hl),SHADE
        djnz  er_h
        dec   hl
        ld    (hl),e
        jp    er_e

er_clr: ld    (er_i + 1),a        ; the shade was A bytes farther right
        PLACE b
er_i:   ld    a,0
        inc   hl
        jp    e_fz
er_fil: exx                       ; the curve was only up to byte A: fill from there, or
        dec   hl                  ; from the left edge, up to D
        dec   hl
        ld    c,(hl)
        inc   hl
        inc   hl
        inc   c
        cp    c
        jr    nc,er_j
        ld    a,c
er_j:   exx
        cp    d
        ret   nc
        ld    l,a
        ld    a,d
        sub   l
        ld    (er_k + 1),a
        PLACE l
er_k:   ld    a,0
        jp    e_fb
er_odd: ld    a,d                 ; beside the screen?
        or    e
        jr    z,er_z
        exx
        dec   hl
        dec   hl
        ld    a,(hl)              ; (0x4FFF)
        cp    0x4F
        jr    nz,er_y
        dec   hl
        ld    a,(hl)
        inc   hl
        inc   a
er_y:   inc   hl
        inc   hl
        exx
        jr    nz,er_x
er_z:   ld    a,0
        ld    c,a
        ld    b,Q_OUT >> 8
        inc   a
        ld    (er_z + 1),a
        ld    a,iyl
        ld    (bc),a
        exx                       ; (its edges may have changed sides out there: one byte)
        dec   hl
        dec   hl
        ld    a,(hl)
        inc   hl
        inc   hl
        exx
        ld    d,a
        jp    er_o
er_x:   ld    (W_T),de            ; both in one byte
        ld    (W_T + 2),hl
        ld    a,iyl
        exx
er_q:   ld    de,Q_ODD
        ld    (de),a
        inc   de
        dec   hl
        dec   hl
        dec   hl
        ldi
        ldi
        ldi
        ldi
        dec   hl
        push  hl
        ld    hl,W_T
        ldi
        ldi
        ldi
        ldi
        pop   hl
        ld    (er_q + 1),de
        exx
        jp    er_o
