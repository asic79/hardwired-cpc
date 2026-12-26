; bubbles.asm - the bubbles (tools/hwbubbles.py: the tables, the model).  An overlay in
; the elastic spline's cart page: elastic.asm copies it to BUB_ORG at its end; the bobs' interrupt with its rules goes on.
;
; 120 points and one offset for all, live every frame.  The 16 nearest balls are the
; hardware sprites, made in the frame's interrupt after the music (u_spr): exactly for
; every second frame, halfway between for the others: always 50 Hz.
; The far ones are a few pixels of mode 1 on two screens, drawn with the time that is left:
; a picture every second frame.  They are written without a look at what is there (so the
; ROMs may stay): two in one byte are rare.
; A point's product by logarithms; its low bits are the offset's, so a table's page.
;
; Sprites do not know the white rules: those that cross line 217 are switched off just
; before it, those that cross line 3 are switched on after it.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "bub_n.inc"
TOI_PAGE equ  30
GA_ROMS equ   0x81
S_CFG   equ   S_DRAW
S_ROMS  equ   S_V + 30
S_PAGE  equ   S_V + 31
PAL     equ   ASIC_PAL
MAG     equ   9                   ; x2, y1: a mode-1 pixel
NEARS   equ   16
CROSS   equ   6                   ; so many sprites may cross a rule at once
UC_AT   equ   44                  ; and the pictures' table
uh_all  equ   BUB_R + 6
UG_AT   equ   12                  ; bub_r.asm: its table, behind the jumps
UPMAX   equ   8                   ; new pictures a frame
BALLS   equ   42                  ; small balls on a screen: 3 bytes each and the end in U_LIST's 128

U_RLO   equ   0x9800              ; a line's address: low byte, high byte (+ the screen's)
U_RHI   equ   0x9900
U_SLOT  equ   0x9A00              ; 16 x 8: x, y, magnification, its picture, the next with it, its point
U_HEAD  equ   0x9A80              ; by picture: the first free sprite that has it (0xFF: none)
U_PEND  equ   0x9A90              ; balls whose picture no sprite has: which, x, y, point
U_MID   equ   0x9700              ; as U_SLOT: the frame shown next
U_WHO   equ   0x9600              ; by point: its sprite
U_TAB   equ   0x9AE0              ; the small balls' code: 8 that draw, 8 that erase
U_LIST  equ   0x9C00              ; the small balls on screen 0, 0x9D00: 1: first line, byte, code; 0xFF
U_DOTS  equ   0x9C80              ; the dots: addresses
; where u_init and what it needs were: the dots a frame later (bub_r.asm)
DM_S    equ   0xB300              ; by point: the last picture in which it was a dot
DM_A    equ   0xB400              ; the addresses, 128 bytes a screen
DM_X    equ   0xB500              ; by point: x / 2; from 0x80 on: what is written, 64 bytes a screen
DM_Y    equ   0xB600              ; by point: its line
DM_V    equ   0xB680              ; the screen shown; 1: its dots have not moved yet
        struct UV
OX      word
OY      word
OZ      word
S0      word                      ; the places in the sine
S1      word
S2      word
I0      byte                      ; the nearest point
FAR     byte                      ; the first point that is no sprite
BUSY    byte                      ; the sprites are being made
MBUSY   byte                      ; the music is
TI      block 6                   ; the text's lines' inks 1-3
BAND    byte                      ; 1: no small balls on the text's lines
EV      word                      ; the next of the script
NUP     byte                      ; what goes with U_SLOT: new pictures
UPQ     block 2 * UPMAX           ; sprite, picture
TOPL    block 2 * CROSS + 1       ; sprites to switch on after line 3 (addresses), off before 217
BOTL    block 2 * CROSS + 1
MNUP    byte                      ; the same with U_MID
MUPQ    block 2 * UPMAX
MTOPL   block 2 * CROSS + 1
MBOTL   block 2 * CROSS + 1
PH      byte                      ; 0: the sprites' next frame, 1: the one between
WOT     word                      ; the frame WOX, WOY, WOZ are for
WT      word                      ; the small balls' own copies
WOX     word
WOY     word
WOZ     word
WS0     word
WS1     word
WS2     word
TXN     block 2                   ; letters on screen 0, 1
TXC     block 2                   ; how far it is cleared
ND      block 2                   ; dots on screen 0, 1
OT      word                      ; the frame OX, OY, OZ are for
MISS    byte                      ; 1: the sprites' step for a frame is still to be made
LATE    byte                      ; 1: the frame interrupt's long part waits, for a picture that is nearly ready
        ends
UVA     equ   0xA180
V       UV = UVA

        org   BUB_ORG             ; (the first BUB_K bytes come last: u_init)

; ---- the interrupt's end, line 255: as in elastic.asm
u_out:  ld    sp,(G_ISP)
        pop   af
        ei
        ret
u_fr:   pop   hl
        pop   bc
        ld    a,(G_ISP + 1)       ; did it interrupt itself (a frame that takes too long)?  Then on
        sub   (G_ISTK >> 8) - 1     ; below what is on that stack: there is no moment when it may not
        cp    2
        ld    sp,G_ISTK
        jr    nc,uf_s
        ld    sp,(G_ISP)
uf_s:
        push  bc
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
        ld    a,(V.LATE)
        or    a
        jr    nz,uf_l
        ld    a,(V.MBUSY)         ; first of all the music: at the same line in every frame
        or    a
        jp    nz,uf_2             ; (it is still being made)
        inc   a
        ld    (V.MBUSY),a
        call  mus_go
        ld    hl,(G_T)
        inc   hl
        ld    (G_T),hl
        ld    a,(S_RDY)
        or    a
        jr    z,uf_1
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        xor   a
        ld    (S_RDY),a
        inc   a
uf_1:   ld    (uf_r + 1),a        ; 0: no new picture
        ld    a,(V.BUSY)          ; u_spr is still at work (a very full frame)?  What it had made for now is complete (U_MID); u_mid's is not
        ld    hl,V.PH
        cp    (hl)
        jr    z,uf_3
        jr    nc,uf_4
uf_3:   call  u_show
        call  u_scr
        call  u_pics
        jr    uf_5
uf_4:   call  u_scr
uf_5:
        call  bank_out
; The screen's address is read in line 7 only: is a picture due that is not ready (this frame is the one between), the main program goes on, and
; what is long comes after it (um_7), or from line 3 on in any case (u_top).  Else those that are late by a few lines were shown two frames later
uf_r:   ld    a,0
        ld    hl,V.BUSY
        or    (hl)
        jr    nz,uf_n
        ld    a,(V.PH)
        dec   a
        jr    nz,uf_n
        ld    a,(S_PAGE)
        call  map_page
        di
        ld    a,(B_EV)            ; has line 3 been already (many new pictures)?  Then nobody would begin it
        cp    (E_BUF & 255) + 2
        jr    nz,uf_n
        ld    a,1
        ld    (V.LATE),a
        jp    uf_2
uf_l:   xor   a
        ld    (V.LATE),a
uf_n:   ei
        ld    a,(V.BUSY)
        or    a
        call  z,BUB_R             ; the dots of the second frame
        call  mus_build
        call  up_step
        call  next_f
        ld    a,(S_PAGE)
        call  map_page
        ld    a,(S_CFG)
        or    a
        call  nz,bank_in
        ld    hl,V.MBUSY
        ld    (hl),0
        ld    hl,V.BUSY
        ld    a,(hl)
        or    a
        jr    nz,uf_m
        inc   (hl)
uf_w:   ld    hl,V.PH
        ld    a,(hl)
        xor   1
        ld    (hl),a
        push  af
        call  nz,u_spr
        pop   af
        call  z,u_mid
        di
        ld    hl,V.MISS           ; did a frame come meanwhile?  Its step now
        ld    a,(hl)
        ld    (hl),0
        or    a
        jr    z,uf_z
        ei
        jr    uf_w
uf_z:   ld    (V.BUSY),a
        ei
        jr    uf_2
uf_m:   ld    a,1
        ld    (V.MISS),a
uf_2:   ld    a,(S_ROMS)
        or    a
        call  nz,b_rom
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
        jp    u_out

; ---- after line 255, the ASIC page and the cart page are in: what u_spr has made
u_show: ld    hl,U_MID
        ld    de,ASIC_SPR
        call  uh_all              ; bub_r.asm
uh_8:   ld    hl,V.MTOPL          ; the rules' lists
        ld    de,uk_t
        call  uh_c
        ld    hl,V.MBOTL
        ld    de,uk_b
        call  uh_c
        ; the inks: 5112 on they come, before BUB_CLR they go
        ld    hl,(G_T)
        ld    de,-(BUB_CLR - 14)
        add   hl,de
        jr    c,uh_6              ; going: 13, 12, ..
        ld    de,BUB_CLR - 14 - BUB_T
        add   hl,de
        ld    a,0                 ; (before: all is blue, while the first pictures come)
        jr    nc,uh_7
        ld    a,h
        or    a
        ret   nz
        ld    a,l
        cp    16
        ret   nc
        cp    3
        adc   a,1                 ; 2, 3, 4, 4, 5 ..
        cp    16
        ret   nc
        jr    uh_7
uh_6:   ld    a,14
        sub   l
        jr    nc,uh_7
        xor   a
uh_7:   ld    l,a                 ; x 20
        ld    h,0
        add   hl,hl
        add   hl,hl
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,de
        ld    de,BP_FADE
        add   hl,de
        ld    de,ASIC_SPRPAL
        ld    bc,14
        ldir
        ld    de,B_F + 2
        ld    c,6
        ldir
        ld    a,(V.BAND)          ; the text's lines too, but not while a text is being wiped
        or    a
        ret   nz
        ld    hl,B_F + 2
        ld    de,V.TI
        ld    c,6
        ldir
        ret
; ---- the new pictures.  They can take longer than the lines without a picture, so the raster
; interrupts go on: they leave the ASIC page in meanwhile (R_CUR)
u_pics: ld    a,(V.MNUP)
        or    a
        ret   z
        ld    b,a
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        ei
        ld    a,b
        ld    hl,V.MUPQ
uh_2:   push  af
        ld    d,(hl)              ; the sprite's page
        inc   hl
        ld    a,(hl)              ; the picture (bit 7: a larger one was there)
        inc   hl
        push  hl
        add   a,a
        jr    nc,uh_9
        ld    h,d
        ld    l,0
        ld    b,16
        ex    af,af'
        call  uh_k0
        ex    af,af'
        jr    uh_9
uh_k0:  xor   a
uh_k:   rept  16
        ld    (hl),a
        inc   l
        endr
        djnz  uh_k
        ret
uh_9:   add   a,a                 ; its pixels, its size's code (bub_r.asm)
        add   a,UC_AT
        ld    l,a
        ld    h,BUB_R >> 8
        ld    c,(hl)
        inc   l
        ld    b,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        ld    h,(hl)
        ld    l,a
        ld    (uh_j + 1),hl
        ld    h,b
        ld    l,c
uh_j:   call  0
        pop   hl
        pop   af
        dec   a
        jp    nz,uh_2
        ret                       ; (bank_out goes on; a DI here could hold up the rule's line)
uh_c:   rept  CROSS               ; the addresses go into the code: LD (nn),A
        inc   de
        ldi
        ldi
        endr
        ret

; ---- the raster interrupts that differ (bobs.asm: bi_top, bi_bot)
u_top:  ld    a,(hl)              ; 0: the field begins, 1: the text's lines, 2: they end
        inc   l
        inc   l
        inc   l
        inc   l
        push  hl
        or    a
        jr    nz,uk_1
        nop
        ld    a,(B_ROM)           ; the same 17 NOPs later as there
        or    0x81
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        ld    hl,(B_F)
        ld    (PAL),hl
        ld    hl,(B_F + 2)
        ld    (PAL + 2),hl
        ld    hl,(B_F + 4)
        ld    (PAL + 4),hl
        ld    hl,(B_F + 6)
        ld    (PAL + 6),hl
        ld    hl,0x0014
        ld    (ASIC_BORDER),hl
        ld    a,MAG
uk_t:   rept  CROSS
        ld    (0xBFFF),a
        endr
        pop   hl
        ld    a,(V.LATE)
        or    a
        jp    z,bi_out
        ld    a,(hl)              ; the picture is still not ready: the frame interrupt's long part now
        inc   hl
        ld    (ASIC_PRI),a
        ld    (B_EV),hl
        jp    u_fr
uk_1:   dec   a
        ld    hl,(V.TI)
        jr    z,uk_2
        ld    hl,(B_F + 2)
        ld    (PAL + 2),hl
        ld    hl,(B_F + 4)
        ld    (PAL + 4),hl
        ld    hl,(B_F + 6)
        ld    (PAL + 6),hl
        pop   hl
        jp    bi_out
uk_2:   ld    (PAL + 2),hl
        ld    hl,(V.TI + 2)
        ld    (PAL + 4),hl
        ld    hl,(V.TI + 4)
        ld    (PAL + 6),hl
        pop   hl
        jp    bi_out
u_bot:  xor   a                   ; a line (64 NOPs) earlier than bi_bot was
uk_b:   rept  CROSS
        ld    (0xBFFF),a
        endr
        ld    a,(hl)
        inc   hl
        push  hl
        ld    b,7                 ; 1 + 6 x 4 + 2 + 27 + 4 + 3 + 3 = 64
        djnz  $
        nop
        nop
        nop
        nop
        jp    bi_bot + 3

; ==== the points: what u_spr and the small balls share, each with its own operands
; the operands from OX, OY, OZ; C = the first value a nearest point has
        macro OFFSETS OPX, PFX, WX, WY, WZ
        ld    hl,(WX)
        ld    a,l
        and   3
        add   a,BP_LX >> 8
        ld    (PFX_lx + 1),a
        srl   h
        rr    l
        srl   h
        rr    l
        ld    a,l
        sub   128
        ld    (OPX + 1),a
        ld    hl,(WY)
        ld    a,l
        and   3
        add   a,BP_LX >> 8
        ld    (PFX_ly + 1),a
        srl   h
        rr    l
        srl   h
        rr    l
        ld    a,l
        sub   128
        ld    (PFX_oy + 1),a
        ld    hl,(WZ)
        ld    a,l
        and   7
        add   a,BP_LZ >> 8
        ld    (PFX_lz + 1),a
        srl   h
        rr    l
        srl   h
        rr    l
        srl   h
        rr    l
        ld    a,l
        ld    (PFX_oz + 1),a
        ld    (PFX_gz + 1),a
        neg
        ld    c,a
        endm
; the offset goes on: a frame
        macro STEP SA, SB, SC, AX, AY, AZ
        ld    hl,(SA)           ; the offset goes on
        inc   hl
        res   1,h
        ld    (SA),hl
        call  us_sin
        ld    hl,(AX)
        sra   e
        sra   e
        call  us_add
        ld    (AX),hl
        ld    hl,(SB)
        inc   hl
        inc   hl
        res   1,h
        ld    (SB),hl
        call  us_sin
        ld    hl,(AY)
        sra   e
        sra   e
        call  us_add
        ld    (AY),hl
        ld    hl,(SC)
        inc   hl
        res   1,h
        ld    (SC),hl
        call  us_sin
        ld    hl,(AZ)
        call  us_add
        ld    (AZ),hl
        endm
; eight points from HL (the x page): those that may be seen go to HITR
        macro EIGHT PFX, HITR
        ld    a,l
        add   a,7
        ld    l,a
        dec   h
        ld    a,(hl)
        inc   h
@PFX_gz:  add   a,0
        ld    c,a
        ld    a,l
        sub   7
        ld    l,a
        ld    b,BP_BND >> 8
        ld    a,(bc)
        ld    b,a
        add   a,a
        dec   a
        ld    e,a
        rept  8
        ld    a,(hl)
        add   a,d
        add   a,b
        cp    e
        call  c,HITR
        inc   l
        endr
        endm
; one of them, in EXX: A' = its x, L = its number -> PFX_y: 0-223 or -1 to -8, A = how far x is
; from the middle, E = x (bit 7: left); C, B = its distance's logarithm; to OUT if it is not seen
        macro POINT PFX, OUTR
        ld    h,BP_Z >> 8
        ld    a,(hl)
@PFX_oz:  add   a,0
        ld    (PFX_s + 1),a
        ld    e,a
@PFX_lz:  ld    d,0
        ld    a,(de)
        ld    c,a
        set   3,d
        ld    a,(de)
        ld    b,a
        ld    h,BP_Y >> 8
        ld    a,(hl)
@PFX_oy:  add   a,0
        ld    e,a
@PFX_ly:  ld    d,0
        ld    a,(de)
        sub   c
        ld    l,a
        set   2,d
        ld    a,(de)
        sbc   a,b
        cp    8
        jr    nc,.y0
        or    BP_EXP >> 8
        ld    h,a
        ld    a,(hl)
.y1:    bit   7,e
        jr    z,.y2
        cp    141
        jp    nc,OUTR
        cpl
        add   a,133
        jr    .y3
.y0:    rla
        jp    nc,OUTR
        xor   a
        jr    .y1
.y2:    add   a,133
        jp    c,OUTR
        cp    224
        jp    nc,OUTR
.y3:    ld    (PFX_y + 1),a
        ex    af,af'
        ld    e,a
@PFX_lx:  ld    d,0
        ld    a,(de)
        sub   c
        ld    l,a
        set   2,d
        ld    a,(de)
        sbc   a,b
        cp    8
        jr    nc,.x0
        or    BP_EXP >> 8
        ld    h,a
        ld    a,(hl)
        cp    177
        jp    nc,OUTR
        jr    .x1
.x0:    rla
        jp    nc,OUTR
        xor   a
.x1:
        endm

; ==== the sprites of the next frame but two; what it had made before is shown next
u_spr:  ld    hl,U_SLOT
        ld    de,U_MID
        ld    bc,128
us_cp:  rept  16
        ldi
        endr
        jp    pe,us_cp
        ld    hl,V.NUP
        ld    de,V.MNUP
        ld    bc,V.MNUP - V.NUP
        ldir
        call  u_step
        call  u_step
        ld    hl,(V.OT)
        inc   hl
        inc   hl
        ld    (V.OT),hl
        OFFSETS us_x, ux, V.OX, V.OY, V.OZ

        ld    a,(V.I0)
        call  u_near
        ld    (us_l + 1),a

        ld    hl,U_HEAD           ; which sprite has which picture
        ld    a,0xFF
        rept  16
        ld    (hl),a
        inc   l
        endr
        ld    h,U_SLOT >> 8
        ld    d,h
        ld    l,127
        ld    bc,0xFF             ; B = 0
us_5:   ld    (hl),c              ; no point
        dec   l
        dec   l
        ld    a,(hl)
        or    U_HEAD & 255
        ld    e,a
        ld    a,(de)
        inc   l
        ld    (hl),a
        dec   l
        dec   l
        ld    (hl),b              ; and off
        ld    a,l
        sub   4
        ld    (de),a
        ld    l,a
        dec   l
        jp    p,us_5
        ld    hl,U_PEND
        ld    (us_p + 1),hl
        ld    hl,V.TOPL
        ld    (us_t + 1),hl
        ld    hl,V.BOTL
        ld    (us_b + 1),hl
        ld    a,NEARS
        ld    (us_n + 1),a
        xor   a
        ld    (us_pc + 1),a
        ld    (us_sp + 1),sp
us_l:   ld    l,0                 ; the points, near to far
        ld    h,BP_X >> 8
us_x:   ld    d,0
        ld    iyh,15
us_6:   EIGHT ux, us_hit
        dec   iyh
        jp    nz,us_6
        ld    a,(us_f + 1)        ; the last sprite's point + 1
us_e:
us_sp:  ld    sp,0
        ld    a,(us_f + 1)
        inc   a
        ld    h,a
        ld    a,(us_l + 1)
        ld    l,a
        ld    (V.I0),hl
        jp    us_pn

us_out: exx
        ret
us_hit: sub   b
        ex    af,af'
        ld    a,l
        ld    (us_f2 + 1),a
        exx
        ld    l,a
us_pt:  POINT ux, us_out
        ld    l,a                 ; the screen's x x 2
        ld    h,0
        add   hl,hl
        bit   7,e
        ld    de,288
        jr    nz,us_7
        add   hl,de
        jr    us_8
us_7:   dec   de
        dec   de
        ex    de,hl
        or    a
        sbc   hl,de
us_8:   ex    de,hl               ; DE = x
ux_s:   ld    a,0                 ; its size
        cp    LASTS * 16
        jr    nc,us_e2            ; no sprites for these, nor for any after it
        rrca
        rrca
        rrca
        rrca
        and   15
        ld    c,a
        or    U_HEAD & 255
        ld    l,a
        ld    h,U_HEAD >> 8
        ld    a,(hl)
        cp    0xFF
        jr    nz,us_z
        ld    a,l                 ; the other picture of this size will do
        xor   1
        ld    l,a
        ld    a,(hl)
        cp    0xFF
        jr    z,us_9
us_z:   ld    b,l                 ; this one: off its list
        ld    l,a
        ld    c,a
        or    6
        ld    l,a
        ld    a,(hl)
        inc   l
        ex    af,af'
us_f2:  ld    a,0
        ld    (us_f + 1),a
        cp    120
        jr    c,us_y
        sub   120
us_y:   ld    (hl),a              ; its point, and by point the sprite
        ex    af,af'
        ld    l,b
        ld    (hl),a
        ex    af,af'
        ld    l,a
        ld    h,U_WHO >> 8
        ld    (hl),c
ux_y:   ld    a,0
        call  us_set
us_n:   ld    a,0
        dec   a
        ld    (us_n + 1),a
        jp    z,us_e
        jp    us_out
us_e2:  ld    a,(us_n + 1)        ; the small ones begin after the last sprite; if there is none, with this point
        cp    NEARS
        jp    nz,us_e
        ld    a,(us_f2 + 1)
        dec   a
        ld    (us_f + 1),a
        jp    us_e
us_9:
us_p:   ld    hl,0
        ld    (hl),c
        inc   l
        ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        ld    a,(ux_y + 1)
        ld    (hl),a
        inc   l
        ld    a,(us_f2 + 1)
        ld    (us_f + 1),a
        cp    120
        jr    c,us_x2
        sub   120
us_x2:  ld    (hl),a
        inc   l
        ld    (us_p + 1),hl
        ld    hl,us_pc + 1
        inc   (hl)
        jr    us_n
us_f:   ld    a,0

; sprite C (x 8): x = DE, its middle line = A; HL, B changed
us_set: ld    h,U_SLOT >> 8       ; (or U_MID)
        ld    l,c
        ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        sub   7
        ld    (hl),a
        inc   l
        ld    b,a
        cp    0xE0
        ccf
        sbc   a,a
        ld    (hl),a
        inc   l
        ld    (hl),MAG
        ld    a,b
        cp    0xE0
        jr    nc,us_t0            ; above line 0
        cp    4
        jr    c,us_t0
        cp    217 - 15
        ret   c
        ld    a,(us_b + 1)
us_bl:  cp    (V.BOTL & 255) + 2 * CROSS
        jr    z,us_no
        ld    b,l
us_b:   ld    hl,0                ; its magnification's address
        ld    a,b
        ld    (hl),a
        inc   hl
        ld    (hl),ASIC_SPR >> 8
        inc   hl
        ld    (us_b + 1),hl
        ret
us_t0:  ld    (hl),0
        ld    a,(us_t + 1)
us_tl:  cp    (V.TOPL & 255) + 2 * CROSS
        ret   z
        ld    b,l
us_t:   ld    hl,0
        ld    a,b
        ld    (hl),a
        inc   hl
        ld    (hl),ASIC_SPR >> 8
        inc   hl
        ld    (us_t + 1),hl
        ret
us_no:  ld    (hl),0
        ret

u_near: ld    l,a                 ; the nearest point: the first that is >= C, from A on -> A
        ld    h,BP_Z >> 8
us_1:   ld    a,l
        or    a
        jr    z,us_2
        dec   l
        ld    a,(hl)
        cp    c
        jr    nc,us_1
        inc   l
us_2:   ld    a,l
        cp    120
        jr    z,us_3
        ld    a,(hl)
        cp    c
        ld    a,l
        ret   nc
        inc   l
        jr    us_2
us_3:   xor   a
        ret
u_step: STEP V.S0, V.S1, V.S2, V.OX, V.OY, V.OZ
        ret
us_sin: ld    de,BP_SINE
        add   hl,de
        ld    e,(hl)
        ret
us_add: ld    a,e                 ; HL + the signed E
        rla
        sbc   a,a
        ld    d,a
        add   hl,de
        ret

us_pn:  xor   a                   ; those that need a new picture: any free sprite
        ld    (V.NUP),a
us_pc:  ld    a,0                 ; so many
        or    a
        jr    z,us_q
        cp    UPMAX + 1
        jr    c,us_a
        ld    a,UPMAX
us_a:   ld    (V.NUP),a
        ld    b,a
        ld    de,V.UPQ
        ld    hl,U_PEND
us_c:   push  bc
        push  hl
        ld    a,(hl)
        or    1
        sub   3
        jr    nc,us_h
        xor   a
us_h:   or    U_HEAD & 255
        ld    l,a
        ld    h,U_HEAD >> 8
        ld    b,l
us_d:   ld    a,(hl)
        cp    0xFF
        jr    nz,us_m
        inc   l
        ld    a,l
        cp    (U_HEAD & 255) + 16
        jr    nz,us_d
        ld    l,b                 ; none: from there to the larger ones; all of it is cleared then
us_j:   dec   l
        ld    a,(hl)
        cp    0xFF
        jr    z,us_j
        jr    us_i                ; (carry)
us_m:   or    a
us_i:   ld    c,a
        ld    a,0
        rra
        ld    (us_k + 1),a
        ld    b,l
        ld    a,c
        or    6
        ld    l,a
        ld    a,(hl)
        ld    l,b
        ld    (hl),a              ; off its list
        ld    a,c                 ; its pixels' page
        rrca
        rrca
        rrca
        add   a,ASIC_SPRRAM >> 8
        ld    (de),a
        inc   de
        pop   hl
        ld    a,(hl)
        ld    b,a
us_k:   or    0
        ld    (de),a
        inc   de
        inc   l
        push  de
        ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        push  af
        ld    a,(hl)              ; its point
        inc   l
        push  hl
        ld    l,a
        ld    h,U_WHO >> 8
        ld    (hl),c
        ex    af,af'
        ld    a,c                 ; it has that from now on
        or    5
        ld    l,a
        ld    h,U_SLOT >> 8
        ld    (hl),b
        inc   l
        inc   l
        ex    af,af'
        ld    (hl),a
        pop   hl
        pop   af
        push  hl
        call  us_set
        pop   hl
        pop   de
        pop   bc
        djnz  us_c
us_q:   ld    hl,(us_t + 1)       ; the rest of the rules' lists: a place that does not matter
        ld    a,(us_tl + 1)
        call  us_r
        ld    hl,(us_b + 1)
        ld    a,(us_bl + 1)
        jp    us_r

; ---- the frame between: each sprite as it was shown now, halfway to where its point is then
; (U_SLOT, on whatever sprite): u_mid
u_mid   equ   BUB_R + 9           ; bub_r.asm
u_scr:  ld    hl,(V.EV)           ; the text's lines' inks
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        ld    hl,(G_T)
        or    a
        sbc   hl,de
        pop   hl
        ret   c
        ld    a,(hl)
        inc   hl
        ld    (V.BAND),a
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (V.EV),hl
        ex    de,hl
        ld    de,V.TI
        ld    bc,6
        ldir
        ret
us_r:   ld    bc,0xBFFF
        cp    l
        ret   z
us_r1:  ld    (hl),c
        inc   l
        ld    (hl),b
        inc   l
        cp    l
        jr    nz,us_r1
        ret
LASTS   equ   12

; the script: from this frame on: no small balls on the text's lines?  Their inks
u_ev:   defw  BT_A1 - 9            ; no more balls there; when both screens are without: its inks
        defb  1
        defw  B_F + 2
        defw  BT_A1 - 2
        defb  1
        defw  u_txt
        defw  BT_E1               ; gone at once; then there is time to clear it
        defb  1
        defw  u_blu
        defw  BT_E1 + 24
        defb  0
        defw  B_F + 2
        defw  BT_A2 - 9            ; no more balls there; when both screens are without: its inks
        defb  1
        defw  B_F + 2
        defw  BT_A2 - 2
        defb  1
        defw  u_txt
        defw  BT_E2
        defb  1
        defw  u_blu
        defw  0x7FFF
u_txt:  defw  TI_1,TI_2,TI_3
u_blu:  defw  0x14,0x14,0x14

; ==== the small balls: a picture is begun when the one before is on, after the interrupt that made the sprites' frame between (V.PH = 0).
; It is shown two frames later, with the sprites of the frame it is made for (they are two behind) and of the one before: so a ball goes from one to
; the other in its place, seen in every frame
bub:    call  u_init
        ld    hl,DM_S             ; u_init was there: no point has been seen yet
        ld    b,120
um_0:   ld    a,(V.WOT)
        add   a,128
        ld    (hl),a
        inc   l
        djnz  um_0
um_1:   ld    a,(S_RDY)
        or    a
        jr    nz,um_1
um_pp:  ld    a,(V.PH)
        or    a
        jr    nz,um_pp
        ld    hl,V.OX             ; the sprites' offsets are for this frame or before: from there on
        ld    de,V.WOX
        rept  12
        ldi
        endr
        ld    hl,(V.OT)
        ld    (V.WOT),hl
um_2:   ld    hl,(G_T)
        ld    (V.WT),hl
        ld    de,(V.WOT)
        inc   hl
        or    a
        sbc   hl,de
        jr    z,um_g
        ex    de,hl
        inc   hl
        ld    (V.WOT),hl
        STEP V.WS0, V.WS1, V.WS2, V.WOX, V.WOY, V.WOZ
        jr    um_2
um_g:   ld    hl,(V.WT)
        ld    de,-BUB_END
        add   hl,de
        jp    c,um_end
        ld    hl,(V.I0)           ; I0, FAR: both or, if the interrupt comes, both of its next
        ld    (um_i0 + 1),hl
        OFFSETS um_x, uw, V.WOX, V.WOY, V.WOZ
um_i0:  ld    de,0                ; which is the nearest now?  D counts from the old one
        push  de
        ld    a,e
        call  u_near
        pop   de
        ld    b,a
        sub   e                   ; (from 0 to 119 or back)
        jr    c,um_d
        cp    60
        jr    c,um_e
        ld    a,d
        add   a,120
        ld    d,a
        jr    um_e
um_d:   cp    256 - 60
        jr    nc,um_e
        ld    a,d
        sub   120
        ld    d,a
um_e:   ld    a,d
        ld    (um_ff + 1),a
        ld    a,b
        ld    (um_f + 1),a
        ld    a,(V.BAND)
        ld    (um_bd + 1),a

        ld    a,(S_SCR)           ; (the last one shown; the other is drawn on)
        xor   1
        ld    (S_SCR),a
        ld    l,a
        dec   a
        and   0xC0
        ld    (um_sd + 1),a       ; the screen's high byte
        ld    (up_s + 1),a
        ld    a,l
        ld    hl,U_LIST
        ld    de,V.ND
        or    a
        jr    z,um_3
        inc   h
        inc   e
um_3:   ld    (um_li + 1),hl
        push  de
        push  hl
        ld    a,(de)              ; what was there: the dots
        or    a
        jr    z,up_0
        ld    b,a
        ld    l,U_DOTS & 255
        xor   a
up_2:   ld    e,(hl)
        inc   l
        ld    d,(hl)
        inc   l
        ld    (de),a
        djnz  up_2
up_0:   pop   hl                  ; and the balls
up_1:   ld    a,(hl)
        cp    0xFF
        jr    z,up_3
        inc   l
        ld    d,(hl)
        inc   l
        ld    e,(hl)
        inc   l
        push  hl
        ld    l,a
        ld    c,d
        ld    d,U_TAB >> 8
        ld    a,(de)
        ld    (up_j + 1),a
        inc   e
        ld    a,(de)
        ld    (up_j + 2),a
        ld    h,U_RLO >> 8
up_s:   ld    b,0
up_j:   call  0
        pop   hl
        jr    up_1
up_3:   call  u_text

        ld    hl,(um_li + 1)      ; the new ones
        ld    a,l
        or    U_DOTS & 255
        ld    l,a
        ld    (um_dp + 1),hl
        ld    a,(V.WOT)
        ld    iyh,a               ; (u_text uses it)
um_f:   ld    a,0                 ; from the first that is no sprite to the last that is near enough
        add   a,8 * BUB_GR
        ld    c,a
        ld    hl,um_ff + 1
        sub   (hl)
        jr    z,um_6
        jr    c,um_6
        add   a,7
        and   0xF8
        ld    b,a
        rrca
        rrca
        rrca
        ld    iyl,a
        ld    a,c
        sub   b
        ld    l,a
        ld    h,BP_X >> 8
um_x:   ld    d,0
um_4:   EIGHT uw, um_hit
        dec   iyl
        jp    nz,um_4
um_6:   ld    hl,(um_li + 1)
        ld    (hl),0xFF
        pop   de                  ; so many dots
        ld    a,(um_dp + 1)
        sub   U_DOTS & 255
        rrca
        ld    (de),a
um_7:   ld    hl,(G_T)            ; not a frame too early
        ld    de,(V.WT)
        or    a
        sbc   hl,de
        jr    z,um_7
        di
        ld    a,(V.LATE)
        or    a
        jr    nz,um_l
        inc   a
        ld    (S_RDY),a
        ei
        jp    um_1
um_l:   ld    bc,GA_PORT + RMR2_P0_ASIC    ; just in time: shown now; then what the interrupt has left, as if it came here
        out   (c),c
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        ld    hl,um_1
        push  hl
        push  af
        ld    (G_ISP),sp
        ld    sp,G_XSTK
        push  bc
        push  hl
        jp    u_fr
um_out: exx
        ret
um_hit: sub   b
        ex    af,af'
        ld    a,l
um_ff:  cp    0
        ret   c
        exx
        ld    l,a
        POINT uw, um_out
        bit   7,e                 ; the left pixel: 143 - A or 144 + A
        jr    nz,um_8
        add   a,144
        ld    e,a
        rra
        cp    316 / 2
        jr    nc,um_o2
        jr    um_9
um_8:   cpl
        add   a,144
        jr    nc,um_o2
        ld    e,a
        srl   a
um_9:   ld    b,a                 ; x / 2
        srl   a
        ld    c,a                 ; its byte
uw_y:   ld    a,0
        cp    10
        jr    c,um_o2
        cp    206
        jr    nc,um_o2
um_bd:  ld    l,0
        dec   l
        jr    nz,um_a
        cp    112
        jr    nc,um_a
        cp    90
        jr    nc,um_o2
um_a:   ld    d,a
        jp    BUB_R + 3           ; bub_r.asm: there in the picture's second frame, halfway from the last one in its first
uw_s    equ   $ - 1
        defb  0                   ; its size
um_o2:  exx
        ret
um_sd   equ   $ - 1
        defb  0                   ; the screen's high byte
um_dp   equ   $ - 1
        defw  0                   ; the next dot's place in the list
um_li   equ   $ - 1
        defw  0                   ; the next ball's
U_BALLS equ   BALLS
        align 4
um_ds:  defb  0x80,0x40,0x20,0x10

; ---- the text: a letter every second frame, each screen what it lacks; later the clearing
u_text: ld    hl,(V.WT)
        inc   hl
        inc   hl
        ld    de,BT_E1            ; which one?
        push  hl
        or    a
        sbc   hl,de
        pop   hl
        ld    de,BT_A1
        ld    a,0
        jr    c,ut_1
        push  hl
        ld    de,BT_A2
        or    a
        sbc   hl,de
        pop   hl
        jp    c,ut_c              ; the first one's end
        push  hl
        ld    de,BT_E2
        or    a
        sbc   hl,de
        pop   hl
        jp    nc,ut_c
        ld    de,BT_A2
        ld    a,20
ut_1:   ld    (ut_w + 1),a
        or    a
        sbc   hl,de
        ret   c
        srl   h
        rr    l
        ld    a,h
        or    a
        ld    a,l
        jr    nz,ut_2
        cp    20
        jr    c,ut_3
ut_2:   ld    a,19
ut_3:   inc   a
        ld    (ut_7 + 1),a        ; so many letters should be there
ut_7:   ld    c,0
        call  ut_p
        ld    a,(hl)
        cp    c
        ret   nc
        inc   (hl)
        ld    c,a
ut_w:   add   a,0
        add   a,BP_WORDS & 255
        ld    l,a
        ld    a,BP_WORDS >> 8
        adc   a,0
        ld    h,a
        ld    l,(hl)              ; x 60
        ld    h,0
        add   hl,hl
        add   hl,hl
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        or    a
        sbc   hl,de
        ld    de,BP_GL
        add   hl,de
        ld    a,c
        add   a,a
        add   a,a
        ld    c,a                 ; its byte
        call  ut_b
ut_4:   push  bc
        push  hl
        ld    a,ixl
        ld    l,a
        ld    h,U_RLO >> 8
        ld    a,(hl)
        add   a,c
        ld    e,a
        inc   h
        ld    a,(hl)
        adc   a,b
        ld    d,a
        pop   hl
        ldi
        ldi
        ldi
        ldi
        pop   bc
        inc   ixl
        ld    a,ixl
        cp    109
        jr    nz,ut_4
        jr    ut_7                ; (this screen was drawn four frames ago: two letters)
ut_b:   ld    a,(S_SCR)
        dec   a
        and   0xC0
        ld    b,a
        ld    ixl,94
        ret
ut_p:   ld    hl,V.TXN
        ld    a,(S_SCR)
        add   a,l
        ld    l,a
        ret
ut_c:   call  ut_p                ; four letters' width at a time, the last ones first
        ld    a,(hl)
        or    a
        ret   z
        dec   (hl)
        dec   a
        add   a,a
        add   a,a
        ld    c,a
        ld    a,(hl)
        sub   3
        jr    nc,ut_d
        xor   a
ut_d:   ld    e,a                 ; (one letter was there: the others' counts too)
        ld    (hl),a
        add   a,a
        add   a,a
        ld    e,a
        ld    a,c
        sub   e
        add   a,4                 ; so many bytes from E on
        ld    c,e
        ld    iyh,a
        call  ut_b
ut_5:   ld    a,ixl
        ld    l,a
        ld    h,U_RLO >> 8
        ld    a,(hl)
        add   a,c
        ld    e,a
        inc   h
        ld    a,(hl)
        adc   a,b
        ld    d,a
        ld    a,iyh
        rrca                      ; (letters have 4 bytes)
        rrca
        ld    h,a
        xor   a
ut_6:   rept  4
        ld    (de),a
        inc   de
        endr
        dec   h
        jr    nz,ut_6
        inc   ixl
        ld    a,ixl
        cp    109
        jr    nz,ut_5
        ret

um_end: ld    a,2                 ; the interrupt needs this page's tables: no more of that
        ld    (V.BUSY),a
        ld    a,TOI_PAGE          ; toilet.asm, in its page
        ld    (S_PAGE),a
        call  map_page
        jp    0xC000

        include "bub_gen.inc"

; ---- the beginning, only once
u_init: ld    hl,UVA
        ld    de,UVA + 1
        ld    bc,UV - 1
        ld    (hl),0
        ldir
        ld    hl,u_off            ; the offsets, the places in the sine
        ld    de,V.OX
        ld    bc,12
        ldir
        ld    hl,u_ev
        ld    (V.EV),hl
        ld    hl,V.OX
        ld    de,V.WOX
        ld    bc,12
        ldir
        ld    hl,BUB_T0
        ld    (V.WOT),hl
        ld    (V.OT),hl
        ld    hl,O_NEAR           ; which points the first sprites are
        ld    (V.I0),hl
        ld    hl,B_F + 2
        ld    (hl),0x14
        inc   hl
        ld    (hl),0
        dec   hl
        ld    de,B_F + 4
        ld    bc,4
        ldir
        ld    hl,B_F + 2
        ld    de,V.TI
        ld    c,6
        ldir
        ld    a,0xFF
        ld    (U_LIST),a
        ld    (U_LIST + 256),a
        ld    hl,U_SLOT           ; no sprite; picture 0 (they come while all is still blue)
        ld    b,128
        xor   a
ui_1:   ld    (hl),a
        inc   l
        djnz  ui_1
        ld    b,16
        ld    l,5
ui_2:   ld    (hl),15             ; (none)
        inc   l
        inc   l
        ld    (hl),0xFF
        dec   l
        dec   l
        ld    a,l
        add   a,8
        ld    l,a
        djnz  ui_2
        ld    ix,U_RLO + 8        ; the lines' addresses
        ld    hl,0
        ld    c,25
ui_3:   ld    b,8
        push  hl
ui_4:   ld    (ix + 0),l
        push  ix
        inc   ixh
        ld    (ix + 0),h
        pop   ix
        inc   ixl
        ld    a,h
        add   a,8
        ld    h,a
        djnz  ui_4
        pop   hl
        ld    de,80
        add   hl,de
        dec   c
        jr    nz,ui_3
        ld    a,BUB_PAGE
        ld    (S_PAGE),a
        call  map_page
        ld    hl,BUB_R + UG_AT    ; the small balls' code
        ld    de,U_TAB
        ld    bc,32
        ldir
        xor   a
        ld    (S_ROMS),a
        ld    (S_RDY),a
        ld    a,0xC0
        call  s_in
        ld    d,0x40              ; the sprites' memory: anything is in it at power-on (AceDL shows
ui_8:   ld    hl,(G_T)            ; it, konCePCja has zeros).  8 sprites a frame, 6800 NOPs, right after
        ld    a,l                 ; the frame's interrupt: only that would take the ASIC page away
ui_9:   halt
        ld    hl,(G_T)
        cp    l
        jr    z,ui_9
        ld    a,RMR2_P0_ASIC
        call  ui_a
        ld    h,d
        ld    l,0
        ld    c,8
ui_7:   ld    b,16
        call  uh_k0
        inc   h
        dec   c
        jr    nz,ui_7
        ld    d,h
        ld    a,RMR2_P0
        call  ui_a
        bit   4,d
        jr    z,ui_8
ui_5:   halt
        ld    hl,(G_T)
        ld    de,-(BUB_T0)
        add   hl,de
        jr    nc,ui_5
ui_6:   halt                      ; from the next frame on: the raster interrupt is through with
        di                        ; the old list but for its end (line 255; all this takes 24 lines)
        ld    a,(B_EV)
        cp    (E_BUF & 255) + 20
        ei
        jr    nz,ui_6
        di
        ld    hl,u_disp
        ld    de,E_BUF
        ld    bc,u_dispe - u_disp
        ldir
        ld    hl,E_BUF + u_dispe - u_disp - 1
        ld    (B_EV),hl
        ld    hl,BUB_TMP          ; the elastic spline's interrupt was there until now
        ld    de,BUB_ORG
        ld    bc,BUB_K
        ldir
        ld    a,0xC3
        ld    (bi_top),a
        ld    hl,u_top
        ld    (bi_top + 1),hl
        ld    (bi_bot),a
        ld    hl,u_bot
        ld    (bi_bot + 1),hl
        ld    hl,u_out
        ld    (bi_fr - 2),hl
        ld    hl,u_fr
        ld    (bi_hk + 1),hl
        ei
        ret
ui_a:   ld    (R_CUR),a
        ld    b,GA_PORT >> 8
        out   (c),a
        ret
u_off:  defw  O_X0,O_Y0,O_Z0,O_I0,O_I1,O_I2
u_disp: defb  0,7
        defb  2,0,0,0,0,20
        defb  1,207,0x10,0,0,91
        defb  2,1,0,0,0,107
        defb  2,2,0,0,0,213
        defb  4,216,0x10,80,0,255
        defb  0
u_dispe:
        display "bubbles.asm: ",/D,$ - BUB_ORG," of ",/D,BUB_N - 3," bytes"
        assert $ <= BUB_ORG + BUB_N - 3
        ds    BUB_ORG + BUB_N - 3 - $,0
        jp    bub                 ; elastic.asm comes here
        assert $ <= BUB_TMP
        assert BUB_TMP + BUB_K <= 0xB690
