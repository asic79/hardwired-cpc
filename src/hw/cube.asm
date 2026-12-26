; cube.asm - the cube that sprays the logo (tools/hwcube.py: the numbers, the model).  A cart
; page of its own; torus.asm jumps to its beginning.
; Mode 1.  Lines 8-103 are a strip that is there once: the logo and the dots flying to it, one
; more a frame, 50 Hz, drawn by the frame's interrupt after the music.  Lines 104-199 are one of
; three screens with the cube, a picture every second frame, one ahead: its corners, then every
; line once across all faces (cub_l.inc), then the holes: AND at places worked out before the
; part begins (hol_1: from the face's corners, for each of the poses that show it).
;   0x0000 + 54, 0xC000 + 54, 0xC000 + 1078   the cube's three screens;  0x0000 + 1024 the strip
;   bank 0xC7    the ring of dots, tables, holes;  bank 0xC6 holes
;   C_ORG        the drawing;  C_LOW what the interrupts need
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "cub_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
BLANK   equ   0x1140              ; empty rows behind the captions (twist.asm)
STRIP   equ   0x0200
C_LOW   equ   0x9B30              ; .. 0x9D7F
C_ORG   equ   0xA000              ; .. 0xA9FF
CSQ     equ   0xA0                ; only while the holes are worked out: i * i / 4, low, high; a line's address
CLN     equ   0xA4
CUT     equ   0xA6
VTX     equ   0x9500              ; the picture's corners, then the rest of its record
V_Y     equ   VTX + 16            ; its lines, those of what is on that screen
V_BANK  equ   VTX + 20
V_PAGE  equ   VTX + 21
V_BND   equ   VTX + 22
SLOPES  equ   0x7E00              ; bank 0xC7: the edges' steps, pose after pose; from SLOPE2 on the rest
SLOPE2  equ   0x96
RING    equ   0x4000              ; 32 dots x 32 places x (address, mask, -); a mask of 0: below the strip, there it is a sprite
SPX     equ   0xBC00              ; for 16 frames 16 sprites: x (mode 1 pixels); from SPY on the line of its pixel - 8
SPY     equ   0xBD00
SPR_NO  equ   250                 ; (its pixel is in row 8: out of sight)
SPR_N   equ   0xA9FF              ; so many have their pixel
SPR_SP  equ   0xA9FD
HMAX    equ   88

        org   0xC000
ci_1:   halt                      ; the torus is gone: an empty field
        ld    hl,(G_T)
        ld    de,-8797
        add   hl,de
        jr    nc,ci_1
        di
        ld    a,CUB_PAGE
        ld    (wf_pg),a
        ld    hl,c_sw
        ld    (wf_nc),hl
        ld    hl,c_dot
        ld    (wf_wc),hl
        ld    hl,cl_i
        ld    de,C_LOW
        ld    bc,cl_e - C_LOW
        ldir
        ld    hl,c_out            ; (torus.asm has a jump there)
        ld    (w_out + 1),hl
        ei
        ld    hl,0                ; both screens
        call  ci_z
        ld    hl,0xC000
        call  ci_z
        ld    hl,STRIP
        ld    (C_TOP),hl
; ---- tables for the holes
ci_tab: ld    hl,0
        ld    b,h
        ld    c,h                 ; BC = i, HL = i * i / 4, from (i * i) / 4 = (i / 2) * (i / 2) + (i & 1) * (i / 2)
ci_2:   push  bc
        push  hl
        ld    a,b
        add   a,CSQ
        ld    d,a
        ld    e,c
        ld    a,l
        ld    (de),a
        inc   d
        inc   d
        ld    a,h
        ld    (de),a
        pop   hl
        pop   bc
        inc   bc                  ; + i / 2
        ld    d,b
        ld    e,c
        srl   d
        rr    e
        add   hl,de
        bit   1,b
        jr    z,ci_2
        ld    hl,0xC000 + 62 + 4 * 0x800
        ld    c,0
ci_3:   ld    b,CLN
        ld    a,l
        ld    (bc),a
        inc   b
        ld    a,h
        ld    (bc),a
        call  ci_ln
        inc   c
        ld    a,c
        cp    HMAX
        jr    nz,ci_3
; ---- the holes of the poses that show their face
        ld    iy,cd + CD_PAR_O
        ld    b,CUB_NPAR
hol_1:  push  bc
        ld    a,(iy + 18)         ; what to add to a line's address for its screen
        ld    (C_ADD),a
        ld    a,(iy + 16)
        ld    (S_CFG),a
        call  bank_in
        ld    d,(iy + 17)
        ld    e,0
        ld    (C_DST),de
        call  sides
        ld    hl,cd + CD_SPOT_O
        ld    b,CUB_HOLES
hol_2:  push  bc
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        push  hl
        call  wall                ; A = 0, 4, 8: the wall's pen
        push  af
        call  place               ; -> B = x, A = y
        ld    l,a
        ld    h,CLN
        ld    a,b
        srl   a
        srl   a
        add   a,(hl)
        inc   h
        ld    e,a
        ld    a,(C_ADD)
        add   a,(hl)
        ld    d,a                 ; DE = its address
        pop   af                  ; the mask: by the pen, x & 3
        ld    l,a
        ld    a,b
        and   3
        add   a,l
        add   a,ho_m & 255
        ld    l,a
        ld    a,ho_m >> 8
        adc   a,0
        ld    h,a
        ld    a,(hl)
        ld    hl,(C_DST)          ; pairs of holes: address, both masks, address
        bit   0,l
        jr    nz,ho_1
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        ld    (hl),a
        inc   hl
        jr    ho_2
ho_1:   ld    (hl),a
        inc   hl
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
ho_2:   ld    (C_DST),hl
        pop   hl
        pop   bc
        djnz  hol_2
        ld    bc,19
        add   iy,bc
        pop   bc
        djnz  hol_1
        xor   a
        ld    (S_CFG),a
        call  bank_out
; ---- the drawing's code, its tables
        ld    hl,cr_i
        ld    de,C_ORG
        ld    bc,cr_e - C_ORG
        ldir
        ld    a,0xC7
        ld    (S_CFG),a
        call  bank_in
        ld    hl,RING             ; no dots
        ld    bc,0x1000
ci_4:   ld    (hl),0
        inc   hl
        dec   bc
        ld    a,b
        or    c
        jr    nz,ci_4
        ld    hl,SPY
ci_s:   ld    (hl),SPR_NO
        inc   l
        jr    nz,ci_s
        ld    hl,cd + CD_PENS_O   ; a border's byte: pen P left of x, Q from x on
        ld    d,CP_C7
ci_5:   ld    a,(hl)
        inc   hl
        ld    ixl,a
        ld    a,(hl)
        inc   hl
        ld    ixh,a
        ld    e,0
ci_6:   call  keep
        ld    c,a
        and   ixl
        ld    b,a
        ld    a,c
        cpl
        and   ixh
        or    b
        ld    (de),a
        inc   e
        jp    p,ci_6
        inc   d
        ld    a,d
        cp    CP_C7 + CUB_NPAIR
        jr    nz,ci_5
        ld    e,0
ci_9:   ld    d,CP_KEEP
        call  keep
        cpl
        ld    (de),a
        ld    d,CP_XB
        ld    a,e
        rrca
        rrca
        and   0x3F
        neg
        ld    (de),a
        inc   e
        jp    p,ci_9
        ld    hl,CP_REC << 8      ; 65536 / n
        ld    (hl),0
        inc   l
ci_a:   push  hl
        ld    c,l
        ld    hl,0
        ld    de,0xFFFF           ; 65535 / n, which is the same but for 1 / 2, 4 .. 64
        ld    a,c
        dec   a
        jr    z,ci_c
        ld    b,16
        ex    de,hl               ; HL = the dividend, A = the rest
        xor   a
ci_b:   add   hl,hl
        rla
        cp    c
        jr    c,ci_b1
        sub   c
        inc   l
ci_b1:  djnz  ci_b
        inc   a                   ; (the rest n - 1: 65536 / n is one more)
        cp    c
        jr    nz,ci_b2
        inc   hl
ci_b2:  ex    de,hl
ci_c:   pop   hl
        ld    (hl),e
        inc   h
        ld    (hl),d
        dec   h
        inc   l
        jp    p,ci_a
        ld    hl,0xC000 + 62 + 4 * 0x800      ; the lines' addresses on the three screens (y + 128)
        ld    d,CP_LLO
        call  ci_l
        ld    hl,0xC400 + 62 + 4 * 0x800
        call  ci_l
        ld    hl,62 + 4 * 0x800
        call  ci_l
        ld    hl,0x400            ; the strip's
        ld    c,0
ci_e:   ld    b,CP_SLO
        ld    a,l
        ld    (bc),a
        inc   b
        ld    a,h
        ld    (bc),a
        call  ci_ln
        inc   c
        ld    a,c
        cp    96
        jr    nz,ci_e
        ld    e,0
ci_f:   ld    a,e
        rrca
        rrca
        and   0x3F
        ld    d,CP_SX
        ld    (de),a
        inc   d
        ld    a,e
        and   3
        ld    b,a
        ld    a,0x88
        jr    z,ci_h
ci_g:   rrca
        djnz  ci_g
ci_h:   ld    (de),a
        inc   e
        jr    nz,ci_f
        call  slopes
        ld    a,1
        ld    (C_GO),a
        jp    C_ORG

; ---- every pose's edges: how far a line's x is from the one before, 8.8
slopes: ld    hl,SLOPES
        ld    (C_DST),hl
        ld    hl,cd + CD_POSE_O
        ld    b,CUB_POSES
sl_1:   push  bc
        ld    de,VTX
        ld    bc,22
        ldir
        ld    c,(hl)
        inc   hl
        add   hl,bc
        ld    b,(hl)
        inc   hl
sl_2:   push  bc
        ld    e,(hl)              ; its corners, the upper one, the lower one
        inc   hl
        ld    a,(hl)
        inc   hl
        push  hl
        ld    l,a
        ld    h,VTX >> 8
        ld    d,(hl)
        inc   l
        ld    b,(hl)
        ld    l,e
        ld    e,(hl)
        inc   l
        ld    a,b
        sub   (hl)
        jp    z,sl_5
        ld    c,a
        ld    a,d
        sub   e
        ld    ixl,a
        jr    nc,sl_4
        neg
sl_4:
        ld    l,c                 ; |dx| * (65536 / dy) / 256
        ld    h,CP_REC
        ld    e,(hl)
        inc   h
        ld    d,(hl)
        ld    b,0
        ld    h,b
        ld    l,b
        add   a,a
        dup   7
        add   hl,hl
        rl    b
        add   a,a
        jr    nc,$ + 6
        add   hl,de
        jr    nc,$ + 3
        inc   b
        edup
        ld    e,h
        ld    d,b
        ld    a,ixl
        add   a,a
        jr    nc,sl_3
        xor   a
        sub   e
        ld    e,a
        sbc   a,a
        sub   d
        ld    d,a
sl_3:   ld    hl,(C_DST)
        ld    (hl),e
        inc   hl
        ld    (hl),d
        inc   hl
        bit   7,h
        jr    z,sl_6
        ld    a,h
        cp    SLOPE2
        jr    nc,sl_6
        ld    h,SLOPE2
sl_6:   ld    (C_DST),hl
sl_5:   pop   hl
        pop   bc
        dec   b
        jp    nz,sl_2
        pop   bc
        dec   b
        jp    nz,sl_1
        ret

ci_l:   ld    e,128               ; 88 lines from HL on, to the pages D, D + 1
ci_l1:  ld    a,l
        ld    (de),a
        inc   d
        ld    a,h
        ld    (de),a
        dec   d
        call  ci_ln
        inc   e
        ld    a,e
        cp    128 + HMAX
        jr    nz,ci_l1
        inc   d
        inc   d
        ret
ci_ln:  ld    a,h                 ; HL: a line down (rows of 80 bytes)
        add   a,8
        ld    h,a
        and   0x38
        ret   nz
        push  de
        ld    de,80 - 0x4000
        add   hl,de
        pop   de
        ret
keep:   ld    a,e                 ; the pixels left of x & 3
        and   3
        ld    b,a
        ld    a,0
        ret   z
ke_1:   scf
        rra
        djnz  ke_1
        ld    b,a
        rrca
        rrca
        rrca
        rrca
        or    b
        ret
ci_z:   xor   a                   ; 16K
        ld    c,64
ci_y:   ld    b,16
ci_x:   dup   16
        ld    (hl),a
        inc   hl
        edup
        djnz  ci_x
        dec   c
        jr    nz,ci_y
        ret
ho_m:   defb  0x77,0xBB,0xDD,0xEE ; the wall's pen 0: both bits go
        defb  0xF7,0xFB,0xFD,0xFE ; 1
        defb  0x7F,0xBF,0xDF,0xEF ; 2

; ---- which wall is behind the hole at C, B (/ 256 of the face)?  -> A = its pen x 4
wall:   ld    a,(iy + 8)
        sub   c
        jr    c,wa_1
        jr    z,wa_1
        ld    d,(iy + 12)
        jr    wa_2
wa_1:   ld    a,c
        sub   (iy + 9)
        ld    d,(iy + 13)
        jr    nc,wa_2
        xor   a
wa_2:   ld    e,a                 ; E = how far beside the wall behind, D = of so many
        ld    a,(iy + 10)
        sub   b
        jr    c,wa_3
        jr    z,wa_3
        ld    h,(iy + 14)
        jr    wa_4
wa_3:   ld    a,b
        sub   (iy + 11)
        ld    h,(iy + 15)
        jr    nc,wa_4
        xor   a
wa_4:   ld    l,a
        or    e
        ld    a,4                 ; the wall behind
        ret   z
        ld    a,e
        or    a
        ret   z
        ld    a,l
        or    a
        ld    a,8
        ret   z
        push  bc
        push  hl
        push  de
        ld    a,e
        ld    c,h
        call  mu
        pop   de
        pop   hl
        push  af
        ld    a,l
        ld    c,d
        call  mu
        ld    b,a
        pop   af
        cp    b
        pop   bc
        ld    a,0
        ret   z
        ret   c
        ld    a,8
        ret
; ---- the hole's place in the box: a corner + the sides (IY: hwcube.py, params).  C = u, B = v  -> B = x, A = y
        macro MULS                ; A (signed) * C / 256
        or    a
        jp    p,.p
        neg
        call  mu
        neg
        jr    .e
.p:     call  mu
.e:
        endm
mu:     ld    l,a                 ; A * C / 256, rounded
        ld    h,0
        ld    e,c
        ld    d,h
        add   hl,de
        ld    a,h
        add   a,CSQ
        ld    h,a
        ld    e,(hl)
        inc   h
        inc   h
        ld    d,(hl)
        ld    a,l
        sub   c
        sub   c
        jr    nc,mu_1
        neg
mu_1:   ld    l,a
        ld    h,CSQ
        ld    a,e
        sub   (hl)
        ld    e,a
        ld    h,CSQ + 2
        ld    a,d
        sbc   a,(hl)
        sla   e
        adc   a,0
        ret
; for every u: two pages x, two y: the place on the face's upper side (v = 0), what v changes there
        macro SIDE n
        ld    a,(iy + n + 2)
        MULS
        add   a,(iy + n)
        ld    h,CUT + n / 2
        ld    l,c
        ld    (hl),a
        ld    a,(iy + n + 3)
        MULS
        add   a,(iy + n + 1)
        ld    h,CUT + n / 2 + 1
        ld    l,c
        ld    (hl),a
        endm
sides:  ld    de,94
        ld    b,63
sd_1:   push  de
        ld    a,e                 ; / 8
        srl   d
        rra
        srl   d
        rra
        srl   d
        rra
        ld    c,a
        SIDE  0
        SIDE  4
        pop   de
        ld    hl,30
        add   hl,de
        ex    de,hl
        djnz  sd_1
        ret
        macro AXIS n
        ld    h,CUT + n + 1
        ld    l,b
        ld    a,(hl)
        MULS
        ld    h,CUT + n
        ld    l,b
        add   a,(hl)
        endm
place:  ld    a,b                 ; B = u, C = v
        ld    b,c
        ld    c,a
        AXIS  0
        push  af
        AXIS  2
        pop   bc
        ret

; ---- every frame, line 255: the strip's address, the next picture if there is one and it is time, the inks
c_sw:   ld    a,(C_NEW)
        or    a
        jr    z,cs_0
        xor   a                   ; once: here no event is on its way
        ld    (C_NEW),a
        ld    hl,c_evt
        ld    de,E_BUF + 2
        ld    bc,c_evte - c_evt
        ldir
        ld    a,0xC3
        ld    (bi_bo + 6),a
        ld    hl,c_ink
        ld    (bi_bo + 7),hl
        ld    a,0x81
        ld    (bi_md + 1),a
        ld    hl,0x0014
        ld    (B_F),hl
        xor   a
        ld    (SPR_N),a
cs_0:   call  c_spr
   ld    hl,(C_TOP)
        ld    a,h
        ld    (ASIC_SSA),a
        ld    a,l
        ld    (ASIC_SSA + 1),a
        ld    a,(C_Q)
        or    a
        jr    z,cs_2
        ld    hl,(G_T)
        ld    de,(C_TT)
        or    a
        sbc   hl,de
        jr    c,cs_2
        ld    a,h
        or    l
        jr    z,cs_1
        ld    hl,C_LATE
        inc   (hl)
cs_1:   inc   de
        inc   de
        ld    (C_TT),de
        ld    hl,C_Q
        dec   (hl)
        ld    a,(C_SB)
        ld    c,a
        ld    b,0
        inc   a
        cp    3
        jr    nz,cs_3
        xor   a
cs_3:   ld    (C_SB),a
        ld    hl,cs_t
        add   hl,bc
        add   hl,bc
        ld    a,(hl)
        inc   hl
        ld    (E_BUF + 10),a
        ld    a,(hl)
        ld    (E_BUF + 11),a
cs_2:   ld    hl,(G_T)
        ld    de,-CUB_F_IN
        add   hl,de
        ld    a,0
        jr    nc,cs_6
        ld    a,h
        or    a
        ld    a,l
        jr    nz,cs_4
        cp    CUB_FADE
        jr    c,cs_6
cs_4:   ld    de,CUB_F_IN - CUB_F_OUT
        add   hl,de
        ld    a,CUB_FADE
        jr    nc,cs_6
        ld    a,h
        or    a
        ld    a,0
        jr    nz,cs_6
        ld    a,CUB_FADE
        sub   l
        jr    nc,cs_6
        xor   a
cs_6:   ld    l,a
        ld    h,0
        add   hl,hl
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        ld    de,cd + CD_FADE_O
        add   hl,de
        ld    de,C_CUBE
        ld    bc,6
        ldir
        ret
; ---- the dots below the strip are sprites: first a sprite's pixel a frame, then where they are
c_spr:  ld    hl,(G_T)
        ld    de,-CUB_F_OUT
        add   hl,de
        ld    a,0
        jp    c,cp_mg             ; all have landed
        ld    a,(SPR_N)
        cp    16
        jr    nc,cp_1
        ld    h,a
        inc   a
        ld    (SPR_N),a
        set   6,h                 ; (ASIC_SPRRAM)
        xor   a
        ld    l,a
cp_2:   ld    (hl),a
        inc   l
        jr    nz,cp_2
        ld    l,0x80
        ld    (hl),1
        ld    a,(SPR_N)           ; its attributes: X, line 250, 2 x 1
        dec   a
        add   a,a
        add   a,a
        add   a,a
        add   a,4
        ld    l,a
        ld    h,ASIC_SPR >> 8
        ld    (hl),9
        dec   l
        ld    (hl),0
        dec   l
        ld    (hl),SPR_NO
        ld    hl,0x0FFF
        ld    (ASIC_SPRPAL),hl
        ret
cp_1:   ld    a,(C_GO)
        or    a
        ret   z
        ld    (SPR_SP),sp
        ld    a,(G_T)             ; this frame's 16
        and   15
        rlca
        rlca
        rlca
        rlca
        ld    l,a
        ld    h,SPX >> 8
        ld    sp,hl
        ex    de,hl
        ld    b,0
CP_N = 0
        dup   8
        pop   hl
        ld    a,l
        add   a,a
        ld    (ASIC_SPR + CP_N),a
        ld    a,b
        rla
        ld    (ASIC_SPR + CP_N + 1),a
        ld    a,h
        add   a,a
        ld    (ASIC_SPR + CP_N + 8),a
        ld    a,b
        rla
        ld    (ASIC_SPR + CP_N + 9),a
CP_N = CP_N + 16
        edup
        ex    de,hl
        inc   h
        ld    sp,hl
CP_N = 2
        dup   8
        pop   hl
        ld    a,l
        ld    (ASIC_SPR + CP_N),a
        ld    a,h
        ld    (ASIC_SPR + CP_N + 8),a
CP_N = CP_N + 16
        edup
        ld    sp,(SPR_SP)
        ret
cp_mg:  ld    hl,ASIC_SPR + 4
        ld    de,8
        ld    b,16
cp_3:   ld    (hl),a
        add   hl,de
        djnz  cp_3
        ret
cs_t:   defb  0x30,27,0x32,27,0x00,27
; events as in bobs.asm: inks; the cube's screen; its inks, empty rows from line 200 on (c_ink); the captions'
c_evt:  defb  2,0,0,0,0,10
        defb  1,103,BLANK >> 8,BLANK & 255,0,105
        defb  2,0,0,0,0,201
        defb  1,207,0x10,0,0,214
        defb  4,216,0x10,80,0,255
        defb  0
c_evte:

; ---- every frame, after the music: the dots.  In the ring each has its 32 places; a dot's first is
; 32 frames before it lands
dots:   ld    a,(C_GO)
        or    a
        ret   z
        ld    a,0xC7
        call  bank_in
        ld    a,4                 ; the strip is under the lower ROM
        call  b_rom
        ld    a,(G_T)
        and   31
        ld    (C_SLOT),a
        ld    c,a                 ; the dots after this one in the ring are the oldest: place 30 -> 31 ..
        ld    b,0
        ld    hl,do_t
        add   hl,bc
        add   hl,bc
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        push  de
        inc   a                   ; (slot + 1) * 128 + 120
        ld    h,a
        ld    l,0
        srl   h
        rr    l
        ld    a,l
        or    120
        ld    l,a
        ld    a,h
        add   a,RING >> 8
        ld    h,a
        pop   de
        ld    bc,118
        call  do_j
        ld    a,(C_SLOT)          ; .. then those before it, but the two youngest: they are still below the strip (hwcube.py)
        cp    3
        jr    c,do_2
        ld    c,a
        dec   a
        add   a,a
        add   a,a
        push  af
        ld    a,33
        sub   c
        ld    c,a
        ld    b,0
        ld    hl,do_t
        add   hl,bc
        add   hl,bc
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        pop   af
        ld    l,a
        ld    h,RING >> 8
        ld    bc,118
        call  do_j
do_2:   ld    a,(C_SLOT)          ; this one's place in the ring
        ld    h,a
        ld    l,0
        srl   h
        rr    l
        ld    a,h
        add   a,RING >> 8
        ld    h,a
        ld    de,(G_T)            ; does a dot leave now?
        ld    a,e
        cp    CUB_ONE & 255
        jr    nz,do_3
        ld    a,d
        cp    CUB_ONE >> 8
        jr    z,do_4
do_3:   push  hl
        ld    hl,-CUB_DOTS
        add   hl,de
        ex    de,hl
        pop   hl
        jr    nc,do_n
        push  hl
        ld    hl,-1334
        add   hl,de
        pop   hl
        jr    c,do_n
do_4:   push  hl
        call  target              ; B, C
        ld    hl,(C_SP)
        ld    d,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    (C_SP),hl
        pop   hl
        push  hl
        call  launch
        pop   hl                  ; its first place
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        ex    de,hl
        or    (hl)
        ld    (hl),a
do_9:   xor   a
        call  b_rom
        jp    bank_out
do_n:   inc   l                   ; no: masks of 0
        inc   l
        ld    b,32
        xor   a
do_5:   ld    (hl),a
        inc   l
        inc   l
        inc   l
        inc   l
        djnz  do_5
        ld    hl,(G_T)            ; all have landed: that RAM is the next part's soon (its code is there)
        ld    de,-CUB_F_OUT
        add   hl,de
        jr    c,do_9
        call  sp_at
        call  sp_no
        jr    do_9
do_j:   push  de
        ret
        macro STEP                ; from one place to the next; the next dot's is 124 bytes on
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        inc   l
        ex    de,hl
        cpl
        and   (hl)
        ld    (hl),a
        ex    de,hl
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        ex    de,hl
        or    (hl)
        ld    (hl),a
        ex    de,hl
        add   hl,bc
        endm
do_s:   STEP
do_s1:  dup   30
        STEP
        edup
        ret
DO_N = 0
do_t:   dup   32                  ; so many are not to go
        defw  do_s + DO_N * (do_s1 - do_s)
DO_N = DO_N + 1
        edup

; ---- the logo's next pixel -> B = x, C = its line in the strip
target: ld    hl,(C_LP)
        ld    de,(C_LX)           ; E = the byte in the line, D = the line
        ld    a,(C_LM)            ; what is left of the byte
        or    a
        jr    nz,ta_2
ta_1:   inc   hl
        inc   e
        ld    a,e
        cp    20
        jr    nz,ta_3
        ld    e,0
        inc   d
ta_3:   ld    a,(hl)
        or    a
        jr    z,ta_1
        ld    (C_LP),hl
        ld    (C_LX),de
        ld    b,0
        ld    c,a
        jr    ta_4
ta_2:   ld    c,a
        ld    a,(C_LB)
        ld    b,a
ta_4:   ld    a,c
ta_5:   inc   b
        add   a,a
        jr    nc,ta_5
        ld    (C_LM),a
        ld    a,b
        ld    (C_LB),a
        ld    a,e
        add   a,a
        add   a,a
        add   a,a
        add   a,b
        add   a,CUB_LX - 1
        ld    b,a
        ld    a,d
        add   a,CUB_LY
        ld    c,a
        ret
; ---- D, E = where a dot starts (x, line), B, C = where it lands; HL = its 128 bytes
launch: ld    (la_h),hl
        ld    a,b                 ; its steps: 1 / 32 of the way, 8.8
        sub   d
        ld    l,a
        sbc   a,a
        ld    h,a
        add   hl,hl
        add   hl,hl
        add   hl,hl
        push  hl
        ld    a,c
        sub   e
        ld    l,a
        sbc   a,a
        ld    h,a
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    b,h
        ld    c,l
        ld    ixh,e
        ld    ixl,128
        ld    h,d
        ld    l,128
        pop   de
        exx
        ld    hl,(la_h)
        exx
        add   hl,de               ; the first place is always below the strip (hwcube.py), and not seen
        add   ix,bc
        exx
        inc   l
        inc   l
        ld    (hl),0
        inc   l
        inc   l
        call  sp_at
        exx
la_1:   add   hl,de               ; not in the strip yet: a sprite, for 16 frames
        add   ix,bc
        ld    a,ixh
        cp    96
        jr    c,la_2
        exx
        ld    (de),a
        inc   l
        inc   l
        ld    (hl),0
        inc   l
        inc   l
        dec   d
        exx
        ld    a,h
        exx
        ld    (de),a
        inc   d
        ld    a,e
        add   a,16
        ld    e,a
        dec   b
        exx
        jr    nz,la_1
la_3:   add   hl,de               ; its sprite is a younger dot's
        add   ix,bc
        ld    a,ixh
        cp    96
        jr    c,la_2
        exx
        inc   l
        inc   l
        ld    (hl),0
        inc   l
        inc   l
        exx
        jr    la_3
sp_at:  ld    a,(G_T)             ; DE = the sprite's line in the next frame, B = 16 frames
        inc   a
        rlca
        rlca
        rlca
        rlca
        and   0xF0
        ld    e,a
        ld    a,(C_SLOT)
        and   15
        or    e
        ld    e,a
        ld    d,SPY >> 8
        ld    b,16
        ret
sp_no:  ld    a,b                 ; no sprite in the frames that are left
        or    a
        ret   z
sp_n1:  ld    a,SPR_NO
        ld    (de),a
        ld    a,e
        add   a,16
        ld    e,a
        djnz  sp_n1
        ret
la_2:   exx                       ; from here on it is: so many places more
        call  sp_no
        push  hl
        ld    a,l                 ; 2 * (32 - place)
        and   0x7C
        rrca
        neg
        add   a,64
        ld    c,a
        ld    b,0
        ld    hl,la_t
        add   hl,bc
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        pop   hl
        push  bc
        ld    a,ixh
        ret
        macro PLACE
        ld    e,a
        ld    d,CP_SLO
        ld    a,(de)
        ld    c,a
        inc   d
        ld    a,(de)
        ld    b,a
        exx
        ld    a,h
        add   hl,de
        add   ix,bc
        exx
        ld    e,a
        ld    d,CP_SX
        ld    a,(de)
        add   a,c
        ld    (hl),a
        inc   l
        ld    a,b
        adc   a,0
        ld    (hl),a
        inc   l
        inc   d
        ld    a,(de)
        ld    (hl),a
        inc   l
        inc   l
        ld    a,ixh
        endm
la_u:   PLACE
la_u1:  dup   31
        PLACE
        edup
        exx
        ret
LA_N = 32
la_t:   dup   33
        defw  la_u + LA_N * (la_u1 - la_u)
LA_N = LA_N - 1
        edup

; ---- what the interrupts need in the RAM
cl_i:   disp  C_LOW
c_dot:  ld    a,CUB_PAGE
        call  map_page
        jp    dots
c_ink:  pop   hl                  ; the event's end: which one?
        ld    a,l
        cp    (E_BUF + 7) & 255
        push  hl
        jr    nz,ck_1
        ld    hl,(C_CUBE)         ; line 1: the strip's inks are in, next the cube's
        ld    (B_F + 2),hl
        ld    hl,(C_CUBE + 2)
        ld    (B_F + 4),hl
        ld    hl,(C_CUBE + 4)
        jr    ck_2
ck_1:   ld    a,199               ; line 108: the next split
        ld    (ASIC_SPLT),a
        ld    a,BLANK >> 8
        ld    (ASIC_SSA),a
        ld    a,BLANK & 255
        ld    (ASIC_SSA + 1),a
        ld    hl,0x0FFF
        ld    (B_F + 2),hl
        ld    (B_F + 4),hl
ck_2:   ld    (B_F + 6),hl
        pop   hl
        jp    bi_out
; an interrupt's end: AF and the return address were pushed where SP was; if that was in a list of holes ..
c_out:  ld    a,(G_ISP + 1)
        cp    0x80
        jr    c,co_1
        cp    0xAA
        jr    c,co_0
        cp    0xB7
        jr    c,co_1
co_0:   ld    sp,(G_ISP)
        pop   af
        ei
        ret
co_1:   push  hl
        push  de
        push  bc
        ld    hl,(G_ISP)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (C_AF),de
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (co_pc + 1),de
        ld    (co_sp + 1),hl
        ld    (co_s2 + 1),hl
        ld    a,(V_PAGE)          ; .. which two registers have the words popped last?  (SP - list) mod 6
        ld    e,a
        ld    a,h
        sub   e
        add   a,a
        add   a,a
        add   a,l
        jr    nc,co_2
        add   a,4
co_2:   ld    e,192
co_3:   cp    e
        jr    c,co_4
        sub   e
co_4:   srl   e
        bit   1,e
        jr    z,co_3
        cp    6
        jr    c,co_5
        sub   6
co_5:   pop   bc
        pop   de
        pop   hl
co_s2:  ld    sp,0
        cp    2
        jr    c,co_6
        jr    z,co_7
        push  bc
        push  hl
        jr    co_8
co_6:   push  de
        push  bc
        jr    co_8
co_7:   push  hl
        push  de
co_8:   ld    sp,C_AF
        pop   af
co_sp:  ld    sp,0
        ei
co_pc:  jp    0
C_AF:   defw  0
C_TOP:  defw  BLANK               ; the strip's address
C_GO:   defb  0
C_NEW:  defb  1
C_ADD:  defb  0
C_Q:    defb  0                   ; pictures that are ready
C_TT:   defw  CUB_IN              ; when the next is due
C_SB:   defb  CUB_BUF0            ; its screen
C_LATE: defb  0
C_CUBE: defs  6,0x14              ; the cube's inks
C_SLOT: defb  0
C_SP:   defw  cd + CD_DOT_O
C_LP:   defw  cd + CD_LOGO_O - 1
C_LX:   defb  255,0
C_LM:   defb  0
C_LB:   defb  0
C_DST:  defw  0
la_h:   defw  0
cl_e:
        assert $ <= 0x9D80
        ent

cr_i:   disp  C_ORG
c_go:   ld    a,(C_Q)             ; one ahead
        cp    2
        jr    nc,c_go
        ld    hl,(C_T)
        ld    de,-CUB_OFF
        add   hl,de
        jr    nc,cg_1
cg_e:   ld    hl,(G_T)            ; the end: the logo stays
        ld    de,-CUB_END
        add   hl,de
        jr    nc,cg_e
        ld    a,BLR_PAGE          ; the next part: blur.asm
        ld    (S_PAGE),a
        call  map_page
        jp    0xC000
cg_1:   ld    hl,(C_T)            ; how many holes: every fifth dot
        ld    d,h
        ld    e,l
        inc   hl
        inc   hl
        ld    (C_T),hl
        ld    hl,-CUB_DOTS
        add   hl,de
        ex    de,hl
        jr    c,cg_2
        ld    de,-CUB_ONE         ; (HL = the time)
        add   hl,de
        ld    a,1
        jr    nc,cg_4
        ld    (C_HR),a
        jr    cg_4
cg_2:   ld    hl,C_HA
        inc   (hl)
        inc   (hl)
        ld    a,(hl)
        sub   5
        jr    c,cg_4
        ld    (hl),a
        ld    hl,C_HR
        ld    a,(hl)
        cp    CUB_HOLES
        jr    z,cg_4
        inc   (hl)
cg_4:   ld    a,0xC7
        ld    (S_CFG),a
        call  bank_in
        ld    hl,(C_RP)           ; the pose's record
        ld    de,VTX
        ld    bc,22
        ldir
        ld    c,(hl)
        inc   hl
        ldir
        push  hl
        pop   ix
        call  edges
        ld    hl,C_LEFT
        dec   (hl)
        jr    nz,cg_5
        ld    (hl),CUB_POSES
        ld    hl,SLOPES
        ld    (C_SL),hl
        ld    ix,cd + CD_POSE_O
cg_5:   ld    (C_RP),ix
        ld    a,0x0C
        ld    (W_ROM),a
        call  b_rom
        ld    a,(C_B)             ; its screen's lines
        ld    (L2_t + 1),a
        ld    (L3_t + 1),a
        ld    (L4_t + 1),a
        ld    (bl_l + 1),a
        add   a,2
        cp    CP_LLO + 6
        jr    nz,cg_6
        ld    a,CP_LLO
cg_6:   ld    (C_B),a
        ld    hl,(V_Y)            ; L, H = its first line, behind its last
        ld    de,(V_Y + 2)
        ld    a,e                 ; blue where only the old one was
        cp    l
        ld    a,l
        call  c,blue
        ld    hl,(V_Y)
        ld    de,(V_Y + 2)
        ld    a,h
        cp    d
        ld    e,h
        ld    a,d
        call  c,blue
        ld    a,(V_Y)
        ld    e,a
        ld    ix,V_BND
        call  paint
        ld    a,(V_PAGE)          ; holes in it?
        or    a
        jr    z,cg_9
        ld    a,(C_HR)
        or    a
        jr    z,cg_9
        ld    a,(V_BANK)
        cp    0xC7
        jr    z,cg_7
        xor   a                   ; (bank_in is in the lower ROM)
        ld    (W_ROM),a
        call  b_rom
        ld    a,(V_BANK)
        ld    (S_CFG),a
        call  bank_in
        ld    a,0x0C
        ld    (W_ROM),a
        call  b_rom
cg_7:   ld    a,(C_HR)
        call  holes
cg_9:   xor   a
        ld    (W_ROM),a
        call  b_rom
        ld    hl,C_Q
        inc   (hl)
cg_z:   jp    c_go
C_T:    defw  CUB_IN
C_HR:   defb  0                   ; holes
C_HA:   defb  255                  ; dots since then
C_B:    defb  CP_LLO + 2 * CUB_BUF0
C_LEFT: defb  CUB_LEFT
        assert CUB_SL0 < 0x200
C_SL:   defw  SLOPES + CUB_SL0
C_RP:   defw  cd + CD_POSE_O + CUB_REC0

; ---- IX -> how many edges, their corners (upper, lower; x 2): their x in every line, a page each
edges:  ld    a,(ix + 0)
        inc   ix
        ld    (e_n + 1),a
        ld    a,CP_EDG
        ld    (e_pg + 1),a
e_1:    ld    h,VTX >> 8
        ld    l,(ix + 0)
        ld    e,(hl)
        inc   l
        ld    c,(hl)
        ld    l,(ix + 1)
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        ld    l,c
        ld    h,e
        ld    (e_x + 1),hl
        sub   c
        jp    z,e_nx
        ld    c,a
        ld    hl,(C_SL)           ; its step: from the list (slopes)
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        jr    nz,e_2
        inc   h                   ; (it goes on where the bank ends)
        jp    p,e_2
        ld    h,SLOPE2
e_2:    ld    (C_SL),hl
e_3:    ld    a,HMAX
        sub   c
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        ld    bc,e_un
        add   hl,bc
        ld    (e_jp + 1),hl
e_x:    ld    bc,0
        ld    h,b
        ld    l,128
e_pg:   ld    b,0
e_jp:   jp    0
e_un:   dup   HMAX
        ld    a,h
        ld    (bc),a
        inc   c
        add   hl,de
        edup
e_nx:   inc   ix
        inc   ix
        ld    hl,e_pg + 1
        inc   (hl)
e_n:    ld    a,0
        dec   a
        ld    (e_n + 1),a
        jp    nz,e_1
        ret
; ---- IX -> bands: the corner they end at (x 2 + 1), how many borders, the first byte, 24 - the last, for each border [the colour before it], edge's page,
; pattern's page; 255.  E = the first line
paint:  ld    (b_sc + 1),ix
band:
b_sc:   ld    hl,0
        ld    a,(hl)
        inc   a
        ret   z
        dec   a
        inc   hl
        ld    c,a
        ld    b,VTX >> 8
        ld    a,(bc)
        cp    e
        jr    z,b_no
        ld    c,(hl)
        inc   hl
        dec   c
        dec   c
        jp    z,L2_set
        dec   c
        jp    z,L3_set
        jp    L4_set
b_no:   ld    c,(hl)              ; an empty one
        inc   hl
        ld    a,c
        add   a,c
        add   a,c
        inc   a
        ld    c,a
        ld    b,0
        add   hl,bc
        ld    (b_sc + 1),hl
        jr    band
; ---- lines E .. A - 1 are blue
blue:   ld    (bl_e + 1),a
        ld    a,e
bl_l:   ld    d,0
bl_1:
bl_e:   cp    0
        ret   z
        ld    e,a
        ld    a,(de)
        ld    l,a
        inc   d
        ld    a,(de)
        ld    h,a
        dec   d
        xor   a
        dup   24
        ld    (hl),a
        inc   l
        edup
        ld    (hl),a
        inc   e
        ld    a,e
        jr    bl_1
; ---- A holes of the list at page V_PAGE, two by two with POP.  What an interrupt pushes over the list is always
; the last two words, and these are in the registers: c_out puts them back
holes:  ld    (ho_sp + 1),sp
        ld    c,a
        srl   a
        ld    b,a
        and   7
        ld    e,a                 ; HL = where in the eight: 9 bytes a pair
        add   a,a
        add   a,a
        add   a,a
        add   a,e
        ld    e,a
        ld    d,0
        ld    hl,ho_8
        or    a
        sbc   hl,de
        ld    (ho_j + 1),hl
        ld    a,b
        srl   a
        srl   a
        srl   a
        inc   a
        ld    ixl,a
        ld    a,c
        and   1
        ld    ixh,a
        ld    a,(V_PAGE)
        ld    h,a
        ld    l,0
        dec   hl                  ; the two words before the list
        ld    d,(hl)
        dec   hl
        ld    e,(hl)
        dec   hl
        ld    b,(hl)
        dec   hl
        ld    c,(hl)
        inc   hl
        inc   hl
        inc   hl
        inc   hl
        ld    sp,hl
ho_j:   jp    0
ho_7:   dup   8
        pop   hl
        pop   bc
        ld    a,(hl)
        and   c
        ld    (hl),a
        pop   de
        ld    a,(de)
        and   b
        ld    (de),a
        edup
ho_8:   dec   ixl
        jp    nz,ho_7
        ld    a,ixh
        or    a
        jr    z,ho_sp
        pop   hl
        pop   bc
        ld    a,(hl)
        and   c
        ld    (hl),a
ho_sp:  ld    sp,0
        ret
        include "cub_l.inc"
cr_e:
        assert $ <= SPR_SP
        display "cube.asm: ",/D,$ - C_ORG," bytes of code at C_ORG"
        ent
cd:     incbin "cub_d.bin"
        assert $ <= 0x10000
        display "cube.asm: ",/D,$ - 0xC000," bytes"
