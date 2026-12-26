; logo.asm - page 62, from 0xD000 (the drums' last bytes are before it), shapes in page 81: the big logo rises, the ship flies over it (tools/hwlogo.py).
; A screen is a ring of 256 lines of 64 bytes (R1 32), all white round it, mode 1 throughout.  The logo grows in both buffers and, clean, in bank 7 while it
; rises; its inks are the ship's from the start: black, blue (not in the logo), a grey, white.  bank 6 has the logo as it is stored: columns.
; ship.asm's code is still in the RAM and used here: the drawing (cubedraw.inc), the unpacking; it jumps here when the doors are open and all is white.
; The drawing's last part, the filling, is replaced: logofill.inc.
        define LIGHT
        define SHIP
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "ship_n.inc"
        include "ship_s.inc"
        include "ship_k.inc"
        include "end_n.inc"
END_PAGE equ  78
        include "logo_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
LOG_PAGE equ  62
PAL     equ   ASIC_PAL
SH_NXT  equ   0x9FF0              ; when what waits is to come
O_OFF   equ   0x9FF2              ; how many lines the logo has to go; as it is with what waits
O_SHW   equ   0x9FF3              ; its buffer: CRTC register 12
SH_AP   equ   0x9FF4
SH_W    equ   0x9FF6              ; frames from this shape to the next
O_FIN   equ   0x9FF7              ; the vertical soft scroll as it is on: bobs.asm's interrupt clears it in every frame
SH_RDY  equ   0x9FF8              ; a shape, a step waits
SH_LAT  equ   0x9FF9              ; frames the latest was late
O_PH    equ   0x9FFA              ; 0: the interrupt's first time
O_PAL   equ   0x9FFB              ; from what waits on: 1 the logo's colours, 2 those for the ship, 3 all black
O_OLD   equ   0x9FFE              ; the lines are there for this O_OFF

        org   0xD000
        ld    sp,0x9DFE
        ld    a,LOG_PAGE
        ld    (wf_pg),a
        ld    (sd_pg + 1),a       ; s_dec comes back to this page
        ld    hl,o_fr
        ld    (wf_nc),hl
        ld    hl,s_ret
        ld    (wf_wc),hl
        ld    a,250
        ld    (O_OFF),a
        xor   a
        ld    (O_PH),a
        ei
og_1:   halt
        ld    a,(O_PH)
        or    a
        jr    z,og_1
; ---- all white
        ld    a,0xC7
        call  s_cfg
        ld    hl,0x4000
        ld    a,0xFF
        call  o_fill
        ld    a,0xC0
        call  s_cfg
        ld    hl,0x4000
        ld    a,0xFF
        call  o_fill
        ld    hl,0xC000
        ld    a,0xFF
        call  o_fill
        ld    hl,sf_              ; the filling, the ship's colours (into the RAM under the ROM)
        ld    de,ci_0
        ld    bc,sf_e - sf_
        ldir
        ld    de,c_lut
og_5:   ld    a,e
        rrca
        rrca
        rrca
        and   7
        ld    c,a
        ld    hl,o_pen
        add   hl,bc
        ld    a,(hl)
        ld    (de),a
        inc   e
        jr    nz,og_5
        call  m_tab
        ld    ix,C_ADR            ; pair y: row y / 4: 64 bytes, lines 2 (y & 3)
        ld    hl,0x4000
og_2:   ld    (ix+0),l
        inc   ixh
        ld    (ix+0),h
        dec   ixh
        ld    a,h
        add   a,0x10
        ld    h,a
        jp    p,og_3
        sub   0x40
        ld    h,a
        ld    de,64
        add   hl,de
og_3:   inc   ixl
        ld    a,ixl
        cp    128                 ; + 128: the same again
        jr    nz,$ + 5
        ld    hl,0x4000
        or    a
        jr    nz,og_2
        ld    hl,C_PTS
        ld    b,128
og_4:   ld    (hl),a
        inc   l
        djnz  og_4
; ---- it rises: a step every 4 frames
        ld    hl,LOG_T0
        ld    (SH_NXT),hl
        ld    a,1
        ld    (O_PAL),a
        ld    a,0x10              ; buffer 1: the ship's first shape goes into the other one
        ld    (O_SHW),a
        ld    a,250
        ld    (O_OFF),a
        ld    (O_OLD),a
        xor   a
        call  o_line
op_1:   call  op_stp
        cp    LOG_OFF
        jr    nz,op_1
; ---- the ship
        ld    hl,LOG_F0
        ld    (SH_NXT),hl
        xor   a
        ld    (SH_LAT),a
        ld    (C_BUF),a
        ld    (SH_SA + 9),a
        ld    (SH_SB + 9),a
        ld    hl,o_cha
        ld    (SH_SA + 10),hl
        ld    hl,o_chb
        ld    (SH_SB + 10),hl
        ld    hl,LOG_NA
        ld    (SH_SA + 15),hl
        ld    hl,LOG_NB
        ld    (SH_SB + 15),hl
        ld    a,2                 ; with the first shape its colours
        ld    (O_PAL),a
        ld    b,LOG_N
op_3:   push  bc
        call  m_rec
        ld    hl,SH_W             ; steps up with it, frames
        ld    a,(hl)
        rlca
        rlca
        and   3
        ld    b,a
        ld    a,(hl)
        and   63
        ld    (hl),a
        ld    a,(O_OFF)
        sub   b
        ld    (O_OFF),a
        call  m_drw
        call  o_hid
        xor   0x20                ; the one just drawn
        call  o_shw
        ld    a,(SH_W)
        call  o_nxt
op_4:   ld    a,(O_OFF)           ; the lines that can come next
        ld    hl,O_OLD
        cp    (hl)
        jr    z,op_5
        dec   (hl)
        ld    a,250
        sub   (hl)
        call  o_line
        jr    op_4
op_5:   pop   bc
        djnz  op_3
; ---- the last one was empty: only the logo is there; it gets its greys back
        ld    hl,LOG_T1
        ld    (SH_NXT),hl
        ld    a,1
        ld    (O_PAL),a
        ld    a,(O_SHW)
        call  o_shw
        ld    hl,LOG_END
        ld    (SH_NXT),hl
        ld    a,3
        ld    (O_PAL),a
        ld    a,1                 ; (the picture stays)
        ld    (SH_RDY),a
op_7:   ld    hl,END_ORG          ; meanwhile the end credits get ready (nothing but bank 7); they take over when all is black
        push  hl
        ld    a,END_PAGE
        di
        ld    (S_PAGE),a
        jp    map_page

; one step up, 4 frames after the last -> A = O_OFF
op_stp: ld    hl,O_OFF
        dec   (hl)
        ld    a,(O_SHW)
        call  o_shw
        ld    a,4
        call  o_nxt
        ld    a,(O_OFF)
        ld    (O_OLD),a
        ld    b,a
        ld    a,250
        sub   b
        call  o_line
        ld    a,(O_OFF)
        ret
o_nxt:  ld    e,a                 ; the next one A frames later
        ld    d,0
        ld    hl,(SH_NXT)
        add   hl,de
        ld    (SH_NXT),hl
        ret
o_shw:  ld    (O_SHW),a           ; buffer A is to be shown at SH_NXT: until it is
        ld    a,1
        ld    (SH_RDY),a
ow_1:   halt
        ld    a,(SH_RDY)
        or    a
        jr    nz,ow_1
        ret
o_hid:  ld    a,(C_BUF)           ; -> the hidden buffer (C_BUF) as register 12 wants it
        or    a
        ld    a,0x30
        ret   z
        ld    a,0x10
        ret
o_fill: ld    b,64                ; 16K from HL on: A
of_f:   DUP   16
        ld    (hl),a
        inc   l
        EDUP
        jr    nz,of_f
        inc   h
        djnz  of_f
        ret

; ---- the logo's line A (0 - 249, else nothing) to its place in the ring
o_line: cp    250
        ret   nc
        push  af
        ld    a,0xC6
        call  s_cfg
        pop   af
        push  af
        ld    l,a
        ld    h,0x40
        ld    a,(C_SN)            ; through the free set of tables
        ld    d,a
        ld    e,0
        push  de
        ld    bc,250
ol_1:   ld    a,(hl)
        ld    (de),a
        inc   e
        add   hl,bc
        bit   6,e
        jr    z,ol_1
        pop   hl
        pop   af
        add   a,5
        ld    c,a                 ; line C -> DE
        and   7
        rlca
        rlca
        rlca
        ld    d,a
        ld    a,c
        rlca
        rlca
        and   3
        or    d
        ld    d,a
        ld    a,c
        and   0x38
        rlca
        rlca
        rlca                      ; (bits 3 - 5: bits 6, 7 and one into bit 0)
        ld    c,a
        and   0xC0
        ld    e,a
        ld    a,c
        and   1
        ld    c,a
        ld    a,d
        and   3
        rlca
        or    c
        ld    c,a
        ld    a,d
        and   0x38
        or    c
        ld    d,a
        push  hl                  ; buffer 0: writing goes through the ROM
        push  de
        or    0xC0
        ld    d,a
        ld    bc,64
        ldir
        pop   de
        pop   hl
        ld    a,0xC7              ; bank 7, buffer 1
        call  ol_m
        ld    a,0xC0
ol_m:   push  hl
        push  de
        call  s_cfg
        pop   de
        pop   hl
        push  hl
        push  de
        set   6,d
        ld    bc,64
        ldir
        pop   de
        pop   hl
        ret

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
o_fr:   ld    a,(O_PH)
        or    a
        jr    nz,of_1
        inc   a                   ; the first time: all white
        ld    (O_PH),a
        xor   a
        ld    (O_FIN),a
        ld    (SH_RDY),a
        ld    (ASIC_SPLT),a
        ld    (E_BUF + 1),a       ; no split screen, no second palette
        ld    (E_BUF + 8),a
        dec   a
        ld    (E_BUF + 7),a
        ld    b,16
        ld    hl,ASIC_SPR + 4
        ld    de,8
of_0:   ld    (hl),0
        add   hl,de
        djnz  of_0
        ld    hl,PAL
        ld    b,17                ; (the border's is behind them)
of_w:   ld    (hl),0xFF
        inc   l
        ld    (hl),0x0F
        inc   l
        djnz  of_w
        ld    bc,0xBC01
        out   (c),c
        ld    bc,0xBD00 + 32
        out   (c),c
        ld    de,0x432A           ; R2 = 42
        ld    b,8
        call  hs_mv
        call  of_6
of_1:   ld    a,(SH_RDY)          ; a step, a shape?
        or    a
        jr    z,of_md
        ld    hl,(G_T)
        ld    de,(SH_NXT)
        or    a
        sbc   hl,de
        jr    c,of_md
        ld    a,h                 ; the most it came too late
        or    l
        jr    z,of_3
        ld    a,(SH_LAT)
        cp    l
        jr    nc,of_3
        ld    a,l
        ld    (SH_LAT),a
of_3:   xor   a
        ld    (SH_RDY),a
        ld    a,(O_PAL)
        or    a
        call  nz,of_pal
        ld    a,(O_OFF)           ; the ring's line that is the first
        neg
        ld    e,a
        and   7
        rlca
        rlca
        rlca
        rlca
        ld    (O_FIN),a
        ld    a,e
        and   0xF8
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl               ; 32 characters a row
        ld    a,(O_SHW)
        or    h
        ld    h,a
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),h
        ld    bc,0xBC0D
        out   (c),c
        inc   b
        out   (c),l
        call  of_6
of_md:  ld    a,(O_FIN)
        ld    (ASIC_SSCR),a
        ld    a,(B_MODE)
        and   0xFC
        or    1
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        out   (c),a
        ret
of_6:   ld    bc,0xBC06           ; rows: the last one is not shown while the logo rises
        out   (c),c
        inc   b
        ld    a,(O_OFF)
        cp    1
        ld    a,32
        jr    c,$ + 3
        dec   a
        out   (c),a
        ret
of_pal: ld    c,a
        xor   a
        ld    (O_PAL),a
        ld    a,c
        cp    3
        jr    z,of_b
        dec   a
        ld    hl,o_pal
        jr    z,$ + 5
        ld    hl,o_pal + 32
        ld    de,PAL
        ld    bc,32
        ldir
        ret
of_b:   ld    hl,PAL
        ld    b,34
        xor   a
of_c:   ld    (hl),a
        inc   l
        djnz  of_c
        ret

        include "ship_m.inc"
        include "logo_t.inc"
        include "logofill.inc"
        assert $ <= LOG_D
        display "logo.asm: ",/D,$ - 0xD000," bytes, ",/D,LOG_D - $," free"
        ds    LOG_D - $,0
        incbin "logo_d.bin"
        assert $ <= 0x10000
