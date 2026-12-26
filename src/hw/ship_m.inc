; ship_m.inc - what the main programs of ship.asm and logo.asm share: waiting, a shape's drawing, its data
m_til:  halt                      ; until time HL
        push  hl
        ex    de,hl
        ld    hl,(G_T)
        or    a
        sbc   hl,de
        pop   hl
        jr    c,m_til
        ret

; ---- the shape into buffer (C_BUF), then the other one is meant; buffer 0 at 0x4000: 0xC3, buffer 1: 0xC1; bank 7 at 0xC000 in both
m_drw:  ld    a,(C_BUF)
        or    a
        ld    a,0xC3
        jr    z,$ + 4
        ld    a,0xC1
        call  s_cfg
        call  s_shp
        ld    hl,C_BUF
        ld    a,1
        xor   (hl)
        ld    (hl),a
        ret
m_tab:  ld    a,0xC0
        call  s_cfg
        ld    a,4                 ; the lower ROM out
        ld    (W_ROM),a
        call  b_rom
        call  c_tabs
        jp    s_on

; ---- a shape's data (tools/hwship.py: record): the points and edges into page C_PTP, the bands into page (C_PGN)
m_rec:  ld    iy,SH_SA
        call  s_dec
        ld    l,(iy+12)
        ld    h,(iy+13)
        ld    a,(hl)              ; so many points
        inc   hl
        ld    b,a
        add   a,a
        add   a,12
        ld    (C_ED),a
        ld    de,C_PTS
        inc   b
        jr    mp_3
mp_1:   ld    a,(hl)
        inc   hl
        or    a
        jr    z,mp_2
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
        djnz  mp_1
        jr    mp_4
mp_2:   ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
mp_3:   djnz  mp_1
mp_4:   ld    (SH_AP),hl          ; the bands' first pairs: into the free set of tables
        ld    a,(C_SN)
        ld    d,a
        ld    e,0
        ld    bc,SHY_L
        ldir
        ld    hl,C_PTS
        ld    de,C_PTP << 8 | 12
        ld    a,(C_ED)
        sub   e
        jr    z,mp_5
        ld    c,a
        ld    b,0
        ldir
mp_5:   ld    iy,SH_SB
        call  s_dec
        ld    l,(iy+12)
        ld    h,(iy+13)
        ld    a,(hl)
        inc   hl
        ld    (SH_W),a
        ld    a,(hl)              ; edges: 255: as before
        inc   hl
        cp    255
        jr    z,mp_6
        ld    (C_PTP << 8 | 11),a
        ld    c,a
        add   a,a
        add   a,c
        jr    z,mp_6
        ld    c,a
        ld    b,0
        ld    a,(C_ED)
        ld    e,a
        ld    d,C_PTP
        ldir
mp_6:   ld    b,(hl)              ; bands
        inc   hl
        ld    a,(C_PGN)
        ld    d,a
        ld    e,0
        ld    a,1
        ld    (de),a
        inc   e
        exx
        ld    a,(C_SN)
        ld    h,a
        ld    l,0
        exx
        inc   b
        jr    mp_9
mp_7:   exx
        ld    a,(hl)
        inc   l
        exx
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        or    a
        jr    z,mp_9
        push  bc
        ld    c,a
        ld    b,0
        ldir
        pop   bc
mp_9:   djnz  mp_7
        ld    (iy+12),l
        ld    (iy+13),h
        exx
        ld    a,(hl)              ; behind the last one
        inc   l
        ld    h,0
        ld    de,(SH_AP)
        add   hl,de
        ld    (SH_SA + 12),hl
        exx
        ex    de,hl
        ld    (hl),a
        inc   l
        ld    (hl),0
        inc   l
        ld    (hl),255
        ret

