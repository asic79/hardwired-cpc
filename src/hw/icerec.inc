; icerec.inc - the pictures' changes as one stream through several pieces of RAM, and its replay.  Pairs of (low byte of a place in the
; page il_page, a byte E) that the player jumps to: into the LDIs: so many bytes for the address with low byte E follow; il_d: E = the
; address's high byte from now on; il_n: a line further down (high byte + 8), E = the low byte of its first run, whose place in the page
; follows; il_j: on to the next piece of RAM; il_end: the picture is complete
I_SCR   equ   I_BASE + 14         ; the field's first byte: its own part of the screen (split), at the 2 KB blocks' beginning
i_hi    equ   I_V + 10            ; the row's high byte on the screen
i_lo    equ   I_V + 11
i_was   equ   I_V + 12            ; the row the record's last one was + 1 (255: none)
i_wa    equ   I_V + 13            ; writing: the piece of RAM, the address
i_wp    equ   I_V + 14
i_wl    equ   I_V + 19            ; the piece's last page
i_phi   equ   I_V + 22            ; the row's high byte in the picture
i_flg   equ   I_V + 20            ; 1: the next run begins its row, by il_n
i_ra    equ   I_V + 16            ; reading
i_rp    equ   I_V + 17
; the pieces: bank (0xC0: the standard RAM), first page, last page (a row more fits)
i_ram:  defb  0xC6,0x40,0x7F, 0xC7,0x40,0x7F, 0xC4,0x60,0x7F, 0xC5,0x60,0x7F, 0xC0,0x60,0x7F, 0xC0,0x5A,0x5B
I_RAMS  equ   6
; ---- piece A of the RAM -> A: its bank, HL: its pages
i_ent:  ld    l,a
        add   a,a
        add   a,l
        add   a,i_ram & 255
        ld    l,a
        ld    h,i_ram >> 8
        assert (i_ram >> 8) = (i_ram + 17 >> 8)
        ld    a,(hl)
        inc   hl
        ret
; the writer's: in, also after an interrupt.  -> HL: its first page's number, DE stays
i_seg:  call  i_ent
        push  hl
        push  de
        ld    (S_CFG),a
        call  bank_in
        pop   de
        pop   hl
        ret
; the player's, in an interrupt; S_CFG: the next frame's interrupt may come meanwhile (the caller puts it back)
i_rseg: call  i_ent
        push  hl
        ld    (S_CFG),a
        call  bank_in
        pop   hl
        ret

; ---- replay the next picture
i_play: ld    a,(i_ra)
        call  i_rseg
        ld    hl,(i_rp)
        ld    ix,il_next
        jp    il_next
        align 256
il_page:
        DUP   ICE_COLS
        ldi
        EDUP
il_next:
        ld    a,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    ixl,a
        jp    (ix)
il_n:   ld    a,d
        add   a,8
        ld    d,a
        ld    a,(hl)
        inc   hl
        ld    ixl,a
        jp    (ix)
il_d:   ld    d,e
        ld    a,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    ixl,a
        jp    (ix)
il_j:   push  de
        ld    a,(i_ra)
        inc   a
        cp    I_RAMS
        jr    c,$ + 3
        xor   a
        ld    (i_ra),a
        call  i_rseg
        ld    h,(hl)
        ld    l,0
        pop   de
        jr    il_next
il_end: ld    (i_rp),hl
        ret
        assert (il_end >> 8) = (il_page >> 8)

; ---- the map of new bytes -> the stream; it is all 0 again
i_scan: ld    a,(i_wa)
        call  i_seg
        inc   hl
        ld    a,(hl)
        ld    (i_wl),a
        ld    a,255
        ld    (i_was),a
        ld    de,(i_wp)
        exx                       ; DE': the stream
        ld    a,(i_r8)
        add   a,a
        add   a,a
        add   a,a
        ld    b,a                 ; B: rows left, C: the row
        ld    a,(i_r0)
        ld    c,a
ix_row: ld    l,c
        ld    h,I_CHG >> 8
        ld    a,(hl)              ; anything in it?
        inc   h
        or    (hl)
        inc   h
        or    (hl)
        inc   h
        or    (hl)
        set   7,l
        dec   h
        or    (hl)
        dec   h
        or    (hl)
        dec   h
        or    (hl)
        jp    z,ix_none
        res   7,l
        push  bc
        ld    a,l
        ld    (i_lo),a
        ld    l,c                 ; its bytes' place in the picture: IXL, i_phi
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        ld    de,I_PIC
        add   hl,de
        ld    a,l
        ld    ixl,a
        ld    a,h
        ld    (i_phi),a
        ld    a,c                 ; IYL, B on the screen: the char row x 80
        add   a,3
        and   0xF8
        rrca
        ld    e,a                 ; x 4
        ld    d,0
        ld    h,d
        ld    l,e
        add   hl,hl
        add   hl,hl               ; x 16
        add   hl,de               ; x 20
        add   hl,hl
        add   hl,hl               ; x 80
        ld    de,I_SCR
        add   hl,de
        ld    a,c
        add   a,3
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,h
        ld    (i_hi),a
        ld    b,a
        ld    a,l
        ld    iyl,a
        exx
        ld    a,(i_wl)            ; room for a row in this piece?
        cp    d
        jr    nz,ix_r1
        ld    a,e
        cp    160
        call  nc,ix_j
ix_r1:  exx
        ld    a,(i_was)           ; the row after the last one, not on a char row's first line: a byte less
        cp    c
        ld    a,c
        inc   a
        ld    (i_was),a
        ld    a,0
        ld    (i_flg),a
        jr    nz,ix_r2
        ld    a,c
        add   a,3                 ; (row 0 is a char row's fourth line)
        and   7
        jr    z,ix_r2
        ld    a,iyl
        add   a,ICE_COLS - 1
        jr    c,ix_r2             ; (its line crosses a page)
        ld    a,1
        ld    (i_flg),a
        jr    ix_r3
ix_r2:  ld    a,b
        exx
        ld    b,a
        ld    a,il_d & 255
        ld    (de),a
        inc   de
        ld    a,b
        ld    (de),a
        inc   de
        exx
ix_r3:
        ld    a,(i_lo)
        ld    l,a
        ld    h,I_CHG >> 8
        ld    de,0                ; D: the run's first column, E: its last + 2 (0: none)
        ld    c,d                 ; C: the column
ix_grp: ld    a,(hl)
        or    a
        jr    z,ix_g0
        ld    (hl),0
        ex    de,hl               ; most have one run
        ld    ixh,d
        ld    iyh,e               ; (HL: the run, DE: the map)
        ld    d,I_RUN >> 8
        ld    e,a
        ld    a,(de)
        ld    d,ixh
        ld    b,e
        ld    e,iyh
        ex    de,hl
        or    a
        jp    m,ix_gap
        ld    b,a
        and   7
        add   a,c                 ; it begins there
        cp    e
        jr    z,ix_s1
        jr    c,ix_s1             ; the last + 2 >= it: goes on
        ld    ixh,a
        ld    a,e
        or    a
        call  nz,ix_put
        ld    d,ixh
ix_s1:  ld    a,b
        rrca
        rrca
        rrca
        rrca
        and   7
        add   a,c
        add   a,2
        ld    e,a
        jr    ix_g0
ix_gap: ld    a,b
ix_bit: srl   a
        jr    nc,ix_b0
        ld    b,a
        ld    a,e
        cp    c
        jr    c,ix_new
        ld    e,c
        inc   e
        inc   e
        ld    a,b
ix_b0:  inc   c
        or    a
        jr    nz,ix_bit
        ld    a,c                 ; to the next group
        dec   a
        or    7
        ld    c,a
        inc   c
        jp    ix_g2
ix_new: or    a                   ; a new run; the one before it is written
        call  nz,ix_put
        ld    d,c
        ld    e,c
        inc   e
        inc   e
        ld    a,b
        inc   c
        or    a
        jr    nz,ix_bit
        ld    a,c
        dec   a
        or    7
        ld    c,a
        inc   c
        jp    ix_g2
ix_g0:  ld    a,c
        add   a,8
        ld    c,a
ix_g2:  ld    a,l                 ; half a page further
        xor   128
        ld    l,a
        jp    m,ix_g1
        inc   h
ix_g1:  ld    a,c
        cp    ICE_COLS
        jr    c,ix_grp
        ld    a,e
        or    a
        call  nz,ix_put
        pop   bc
ix_none:
        inc   c
        dec   b
        jp    nz,ix_row
        exx
        ld    a,il_end & 255
        ld    (de),a
        inc   de
        inc   de
        ld    (i_wp),de
        ret
; the run D - E-2
ix_put: push  de
        exx
        pop   bc
        ld    a,b
        add   a,iyl
        jr    c,ix_far
ix_p1:  ld    l,a
        ld    a,(i_flg)
        or    a
        jr    nz,ix_nl
ix_p2:  ld    a,c                 ; bytes
        sub   b
        dec   a
        ld    c,a
        add   a,a
        neg
        add   a,2 * ICE_COLS
        ld    (de),a
        inc   de
        ld    a,l
        ld    (de),a
        inc   de
ix_p3:  ld    a,ixl               ; from the picture
        add   a,b
        ld    l,a
        ld    a,(i_phi)
        adc   a,0
        ld    h,a
        ld    b,0
        ldir
        exx
        ret
ix_nl:  xor   a                   ; il_n, the low byte, the place
        ld    (i_flg),a
        ld    a,il_n & 255
        ld    (de),a
        inc   de
        ld    a,l
        ld    (de),a
        inc   de
        ld    a,c
        sub   b
        dec   a
        ld    c,a
        add   a,a
        neg
        add   a,2 * ICE_COLS
        ld    (de),a
        inc   de
        jr    ix_p3
; the piece is full: the stream goes on in the next one
ix_j:   push  bc
        push  hl
        ld    a,il_j & 255
        ld    (de),a
        ld    a,(i_wa)
        inc   a
        cp    I_RAMS
        jr    c,$ + 3
        xor   a
        ld    (i_wa),a
        call  i_seg
        ld    d,(hl)
        ld    e,0
        inc   hl
        ld    a,(hl)
        ld    (i_wl),a
        pop   hl
        pop   bc
        ret
ix_far: ld    l,a                 ; it begins on the next page
        ld    a,il_d & 255
        ld    (de),a
        inc   de
        ld    a,(i_hi)
        inc   a
        ld    (de),a
        inc   de
        ld    a,l
        jr    ix_p1
