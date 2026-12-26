; zoom.asm - the zooming logos and the wire box (tools/hwzoom.py: the script and the lists).  An
; overlay: the credits' end (credits.inc) copies it from the top of cart page
; ZM_PAGE to OVL and jumps there; the kernel's routines are at the addresses
; build/kern.inc says (build_hw.sh writes it from the kernel's symbols).
; Then the wire box, the same way in the credits' 256 lines (zb_start), and
; hwbobs.py's part, which the box's script has copied to BOB_OVL.
; No interrupts: a frame is what follows the raster interrupt at line 223, and
; the drawing takes its lists with the stack.
        include "kern.inc"
        include "zoom_n.inc"
OVL     equ   0x9000              ; the credits copy 0x400 bytes, zoom.asm the rest
Z_TAB   equ   0x9800              ; made here: pens -> first byte, last byte
Z_FWD   equ   0x9A00              ; 78 x ld (hl),a : inc l
Z_BACK  equ   0x9B00              ; 78 x ld (hl),a : dec l
LINE    equ   223

        org   OVL
        jp    zoom
Z_PTR:  defw  0xC000 + ZM_HEAD
Z_WAIT: defb  0
Z_FLAG: defb  0
Z_DRAW: defb  0,0,0               ; bank, address
Z_SPG:  defb  0                   ; the code: its page, address
Z_SRC:  defw  0
Z_BNK:  defb  0                   ; the lists: bank, address
Z_DST:  defw  0
Z_ROW:  defw  0
Z_SP:   defw  0
Z_CPY:  defb  0                   ; a copy: page, from, to, bytes
        defw  0,0,0

; ---- the frame the credits hand over in: they have set R4 = 42 for it, which
; puts the next one's line 223 312 lines after this one's line 255
zoom:   di
        xor   a
        ld    (C_ON),a
        ld    (ASIC_SPLT),a
        ld    (ASIC_SSCR),a
        ld    a,LINE
        ld    (ASIC_PRI),a
        ld    hl,ASIC_PAL
        ld    b,8
z_1:    ld    (hl),0
        inc   hl
        djnz  z_1
        ld    de,0x0C10           ; the blank page
        call  crtc
        ld    de,0x0D00
        call  crtc
        call  mus_build
        call  up_step
        ld    de,0x0426           ; from here on 39 rows, 25 of them seen
        call  crtc
        ld    de,0x071E
        call  crtc
        ld    de,0x0619
        call  crtc
        call  z_wait              ; the tables: a frame of their own
        call  mus_build
        call  up_step
        ld    a,ZM_PAGE
        call  map_page
        ld    hl,z_dict - OVL + 0xC000
        ld    de,z_dict
        ld    bc,512
        ldir
        call  z_make
        ld    hl,z_clr            ; the two screens cleared
z_2:    push  hl
        call  z_wait
        call  mus_build
        call  up_step
        pop   hl
        ld    a,(hl)
        inc   hl
        push  hl
        ld    (C_CLR),a
        call  cr_clr
        di
        pop   hl
        ld    a,(hl)
        inc   a
        jr    nz,z_2

zframe: call  z_wait
        call  z_step
        call  mus_build
        call  up_step
        call  z_work
        jr    zframe

z_wait: call  next_f
        ei
        halt
        di
        jp    mus_go

; ---- the script: what the next picture needs, now, below this one
z_step: ld    hl,Z_WAIT
        xor   a
        ld    (Z_FLAG),a
        cp    (hl)
        jr    z,zs_1
        dec   (hl)
        ret
zs_1:
zs_pg:  ld    a,ZM_PAGE
        call  map_page
        ld    hl,(Z_PTR)
        ld    a,(hl)
        cp    0xFF
zs_end: jp    z,zb_start          ; the end; the box's: BOB_OVL
        inc   hl
        ld    (Z_FLAG),a
        or    a
        jr    nz,zs_2
        ld    a,(hl)
        inc   hl
        dec   a
        ld    (Z_WAIT),a
        jr    zs_9
zs_2:   rrca
        jr    nc,zs_3
        ld    d,12
        ld    e,(hl)
        inc   hl
        call  crtc
        ld    d,13
        ld    e,(hl)
        inc   hl
        call  crtc
zs_ink: ld    de,0x0FFF           ; pen 3 is the white one: black until the first
        ld    (ASIC_PAL + 6),de   ; picture, as lists are written to the blank page
zs_3:   ld    a,(Z_FLAG)
        bit   1,a
        jr    z,zs_4
        ld    c,(hl)
        inc   hl
        ld    b,a
        ld    a,c
        ld    (ASIC_SSCR),a
        ld    a,b
zs_4:   bit   2,a
        jr    z,zs_5
        ld    c,(hl)
        inc   hl
        ld    b,a
        ld    a,c
        ld    (ASIC_BORDER),a
        and   15
        ld    (ASIC_BORDER + 1),a
        ld    a,b
zs_5:   bit   3,a
        jr    z,zs_7
        ld    de,Z_SPG
        ld    bc,4
        ldir
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    b,a
        ld    a,d
        or    e
        jr    z,zs_6
        ld    (Z_DST),de
zs_6:   ld    a,b
zs_7:   bit   5,a
        jr    z,zs_8
        ld    de,Z_DRAW
        ld    bc,3
        ldir
zs_8:   bit   6,a
        jr    z,zs_9
        ld    de,Z_CPY
        ld    bc,7
        ldir
zs_9:   ld    (Z_PTR),hl
        ret

z_work: ld    a,(Z_FLAG)
        and   0x20
        call  nz,zm_draw
        ld    a,(Z_FLAG)
        and   0x40
        call  nz,z_copy
        ld    a,(Z_FLAG)
        and   0x10
        ret   z                   ; (else on into zm_code)

; ---- a stretch of the code -> lists.  HL = code, DE = lists, BC = the line
; pair's address (its first line, bit 11 = 0)
zm_code:
        ld    a,(Z_SPG)
        call  map_page
        ld    a,(Z_BNK)
        call  bank_in
        ld    hl,(Z_SRC)
        ld    de,(Z_DST)
        ld    bc,(Z_ROW)
zc_1:   ld    a,(hl)
        inc   hl
        cp    0x50
        jr    c,zc_x
        cp    0x80
        jr    c,zc_skip
        cp    0xD0
        jr    nc,zc_ctl
        ex    af,af'
        call  z_down
        ex    af,af'
        and   0x7F
zc_x:   add   a,c                 ; the address
        ld    (de),a
        inc   e
        ld    a,b
        adc   a,0
        and   0xF7                ; round in its 2K
zc_odd: or    0                   ; (0 / 8: the pokes' line)
        ld    (de),a
        inc   de                  ; (a list may start at any even address)
        ld    a,(hl)
        inc   hl
zc_val: jr    zc_run              ; (or 0: a poke)
        push  hl
        ld    h,Z_TAB >> 8
        jr    zc_2
zc_run: or    a
        jr    z,zc_esc
        push  hl
        ld    h,z_dict >> 8
zc_2:   ld    l,a
        ld    a,(hl)
        ld    (de),a
        inc   e
        inc   h
        ld    a,(hl)
        ld    (de),a
        inc   de
        pop   hl
        jr    zc_1
zc_esc: ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   hl
        ld    (de),a
        inc   de
        jr    zc_1
zc_skip:
        sub   0x4F
zc_3:   ex    af,af'
        call  z_down
        ex    af,af'
        dec   a
        jr    nz,zc_3
        jr    zc_1
zc_ctl: jr    z,zc_end            ; 0xD0
        sub   0xD2
        jr    z,zc_pk
        jr    c,zc_adr
        dec   a
        jr    z,zc_rs
        ld    a,(hl)              ; 0xD4: the pokes' line
        inc   hl
        ld    (zc_odd + 1),a
        jr    zc_1
zc_adr: ld    c,(hl)              ; 0xD1
        inc   hl
        ld    b,(hl)
        inc   hl
        jr    zc_1
zc_rs:  ld    (zc_odd + 1),a      ; 0xD3 (A = 0)
        ld    a,zc_run - zc_val - 2
        ld    (zc_val + 1),a
        jr    zc_1
zc_pk:  ld    (zc_val + 1),a      ; 0xD2 (A = 0)
        ex    de,hl
        ld    (hl),SCRATCH & 255
        inc   hl
        ld    (hl),SCRATCH >> 8
        inc   hl
        ld    (hl),0xF0
        inc   hl
        ld    (hl),a
        inc   hl
        ex    de,hl
        ldi                       ; (BC - 2)
        ldi
        inc   bc
        inc   bc
        jp    zc_1
zc_end: ld    (Z_SRC),hl
        ld    (Z_DST),de
        ld    (Z_ROW),bc
        jp    bank_out

z_copy: ld    a,(Z_CPY)
        call  map_page
        ld    hl,(Z_CPY + 1)
        ld    de,(Z_CPY + 3)
        ld    bc,(Z_CPY + 5)
        ldir
        ret

; ---- the zooms are over, both screens black: 256 lines a frame again, the
; first 200 of them seen.  As cred_start: one frame of 35 rows.
zb_start:
        pop   hl
        ld    de,0x0422
        call  crtc
        ld    a,16                ; the next one's line 16
        ld    (ASIC_PRI),a
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    hl,0x0FFF           ; pen 1: the lines; 3: the faces, 0x104
        ld    (ASIC_PAL + 2),hl
        ld    hl,0x0014
        ld    (ASIC_PAL + 6),hl
        ld    (zs_ink + 1),hl
        ld    a,BX_PAGE
        ld    (zs_pg + 1),a
        ld    hl,BX_SCR
        ld    (Z_PTR),hl
        ld    hl,BOB_OVL
        ld    (zs_end + 1),hl
        call  mus_build
        call  up_step
        ei
        halt
        di
        ld    de,0x0426
        call  crtc
        ld    de,0x0722
        call  crtc
        ld    a,255
        ld    (ASIC_PRI),a
        jp    zframe

z_down: ld    a,b                 ; BC: a line pair down
        add   a,0x10
        ld    b,a
        and   0x30
        ret   nz
        ld    a,b
        sub   0x40
        ld    b,a
        ld    a,c
        add   a,80
        ld    c,a
        ret   nc
        inc   b
        res   3,b
        ret

; ---- a list drawn: runs of 50 NOPs + 6 a byte, pokes of 15
SCRATCH equ   0x8C00
zm_draw:
        ld    a,(Z_DRAW)
        call  bank_in
        ld    (Z_SP),sp
        ld    sp,(Z_DRAW + 1)
        ld    b,Z_TAB >> 8
        ld    ixh,Z_FWD >> 8
zd_1:   pop   hl
        pop   de                  ; E = where to enter + the value, D = the pens
        ld    c,d
        ld    a,(bc)
        ld    (hl),a
        set   3,h
        ld    (hl),a
        inc   l
        inc   b
        ld    a,(bc)
        dec   b
        ld    d,a
        ld    a,e
        rra
        sbc   a,a
        res   0,e
        ld    ixl,e
        jp    (ix)                ; the second line, to the right
zd_2:   ld    (hl),d
        res   3,h
        ld    (hl),d
        dec   l
        inc   ixh
        jp    (ix)                ; the first, back to the left
zd_3:   dec   ixh
        jp    zd_1
zd_4:   pop   bc                  ; the pokes: C rounds, B in the first
        inc   c
        dec   c
        jr    z,zd_6
zd_5:   pop   hl
        pop   de
        ld    (hl),e
        inc   l
        ld    (hl),d
        djnz  zd_5
        dec   c
        jr    nz,zd_5
zd_6:   ld    sp,(Z_SP)
        jp    bank_out

z_make: ld    hl,Z_TAB            ; the tables
zk_1:   ld    a,l
        and   0xF0
        ld    c,a
        rrca
        rrca
        rrca
        rrca
        or    c
        ld    (hl),a
        inc   h
        ld    a,l
        and   15
        ld    c,a
        add   a,a
        add   a,a
        add   a,a
        add   a,a
        or    c
        ld    (hl),a
        dec   h
        inc   l
        jr    nz,zk_1
        ld    hl,Z_FWD
        ld    c,0x2C              ; inc l
        ld    de,zd_2
        call  zk_2
        ld    (hl),0xC3           ; the end's entry
        inc   l
        ld    (hl),zd_4 & 255
        inc   l
        ld    (hl),zd_4 >> 8
        ld    hl,Z_BACK
        ld    c,0x2D              ; dec l
        ld    de,zd_3
zk_2:   ld    b,78
zk_3:   ld    (hl),0x77           ; ld (hl),a
        inc   l
        ld    (hl),c
        inc   l
        djnz  zk_3
        ld    (hl),0xC3
        inc   l
        ld    (hl),e
        inc   l
        ld    (hl),d
        ld    l,0xF0
        ret
z_clr:  defb  0xC0,0xD0,0xE0,0xF0,0x00,0x10,0x20,0x30,0xFF
        assert $ <= OVL + 0x400
        ds    OVL + 0x400 - $,0
z_dict: incbin "zoom_t.bin"       ; at a page's start: entries, 256 on: pens
OVL_N   equ   $ - OVL
        assert OVL_N <= ZM_HEAD
        display "zoom.asm: ",/D,OVL_N," bytes"
