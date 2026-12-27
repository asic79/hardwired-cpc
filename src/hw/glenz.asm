; glenz.asm - the glenz vectors: four titles, then the object (tools/hwglenz.py: the
; data, the model; glzcalc.asm / glzdraw.asm: the picture, in RAM banks 0xC7 / 0xC6).
; An overlay: spl.asm copies it to GLZ_ORG (where the bobs' discs were) at its end;
; the bobs' interrupt with its rules goes on, spl.asm's helpers too.
;
; The object's pictures take as long as they take: the picture after this one is the
; object as it is three frames on, and is shown when it is drawn.  Its corners and the
; marks of its edges are made while the one before still waits for its frame.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "glz_p.inc"
        include "glz_s.inc"
        include "ela_n.inc"
GA_ROMS equ   0x81
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
TFRAMES equ   33                  ; a title: 13 frames white, 14 fading, 6 without
LEAD    equ   3                   ; a picture's frames, most of the time

        org   GLZ_ORG
        ld    hl,G_XY             ; (up to the splines' variables)
        ld    de,G_XY + 1
        ld    bc,S_V - G_XY - 1
        ld    (hl),0
        ldir
        ld    a,5
        ld    (G_TN),a
        halt                      ; the next interrupt is 9 lines away at least
        di
        ld    hl,g_int            ; a stack of its own where spl.asm had a test
        ld    de,s_int + 1
        ld    bc,10
        ldir
        ld    a,0xC3              ; and its POP AF, EI, RET
        ld    (bi_fr - 3),a
        ld    hl,g_out
        ld    (bi_fr - 2),hl
        ld    a,(S_CNT)           ; frames until the splines' end (0, -1..: after it)
        ld    b,a
        ld    a,SPL_END - GZ_T
        sub   b
        ld    (G_CNT),a
        ld    l,a
        rla
        sbc   a,a
        ld    h,a
        ld    de,GZ_T
        add   hl,de
        ld    (G_T),hl
        ld    hl,g_fr
        ld    (bi_hk + 1),hl
        ei

; ---- the titles.  Each is unpacked into bank 0xC7 and copied while the one before is on
        ld    hl,GZ_TTL
        ld    b,4
gl_t:   push  bc
        ld    a,b
        dec   a                   ; the last is in its place: the object's code
        push  af
        ld    c,(hl)              ; line of the field, lines, packed
        inc   hl
        ld    b,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        push  bc
        ex    de,hl
        ld    a,0xC7
        call  g_unz
        ld    a,0xC7
        call  s_in
        pop   bc
        ld    hl,0x4000
        call  g_copy
        call  s_out
        ld    a,1
        ld    (S_RDY),a
        pop   hl
        pop   af
        jr    nz,gl_1
        push  hl
        ld    hl,GZ_DRAW
        ld    a,0xC6
        call  g_unz
        ld    hl,GZ_CALC
        ld    a,0xC7
        call  g_unz
        pop   hl
gl_1:   call  g_wait
        pop   bc
        djnz  gl_t
        call  g_wipe              ; the field without anything: in mode 0 from there on
        ld    a,1
        ld    (S_RDY),a
        call  g_wait
        call  g_wipe

; ---- the object
        ld    hl,G_TOPS           ; no marks, nothing on the screens (144 bytes a page:
gl_2:   ld    (hl),255            ; the bobs' variables follow the last)
        inc   l
        ld    (hl),0
        inc   l
        ld    a,l
        cp    144
        jr    nz,gl_2
        ld    l,0
        inc   h
        ld    a,h
        cp    (G_TOPS >> 8) + 3
        jr    nz,gl_2
        ld    hl,-1
        ld    (G_PREV),hl
        ld    hl,g_shp + 10
        ld    (G_SEG),hl
        ld    a,251
        ld    (G_LEFT),a
        ld    hl,0x4000
        ld    (G_R),hl
        ld    a,(S_SCR)           ; (g_fill takes the other one)
        xor   1
        ld    (S_SCR),a
gl_3:   halt
        call  g_when
        bit   7,h
        jr    nz,gl_3
gl_o:   call  g_when
        ld    de,GZ_N
        push  hl
        or    a
        sbc   hl,de
        pop   hl
        jr    nc,gl_e
        ld    (G_N),hl
        ld    de,(G_PREV)
        ld    (G_PREV),hl
        or    a
        sbc   hl,de
        push  hl
        ld    a,0xC7
        call  s_in
        pop   bc
        ld    b,c
gl_4:   push  bc                  ; the shape's spring: a step for every frame
        call  g_step
        pop   bc
        djnz  gl_4
        call  g_calc
        ld    a,0xC6
        call  s_in
        call  g_pic
        call  s_out
        ld    a,1
        ld    (S_RDY),a
        jr    gl_o
gl_e:   call  g_wait
        call  g_wipe              ; the end: nothing, on both screens
        ld    a,1
        ld    (S_RDY),a
        call  g_wait
        call  g_wipe
        ld    a,ELA_PAGE          ; the next part takes over
        ld    (S_PAGE),a
        call  map_page
        ld    hl,0xC000
        ld    de,ELA_ORG
        ld    bc,ELA_N
        ldir
        jp    ELA_ORG

g_when: ld    hl,(G_T)            ; -> HL = the time of the picture begun now
        ld    de,LEAD - GZ_OBJ
        add   hl,de
        ld    a,(S_RDY)           ; (a frame more while the one before waits)
        ld    e,a
        ld    d,0
        add   hl,de
        ret

g_wait: halt                      ; until it is on; then the other screen
        ld    a,(S_RDY)
        or    a
        jr    nz,g_wait
        ld    a,(S_SCR)
        xor   1
        ld    (S_SCR),a
        ret

g_unz:  push  hl                  ; HL packed -> bank A
        call  s_in
        pop   hl
        ld    de,0x4000
        call  s_unz
        jp    s_out

; ---- lines C, B of them, of the screen that is not on: from HL / cleared
g_wipe: ld    bc,200 * 256
        scf
        jr    gc_0
g_copy: or    a
gc_0:   push  af
gc_1:   push  bc
        push  hl
        ld    a,c                 ; line C of the field: 80 x (C >> 3) + 0x800 x (C & 7)
        and   0xF8
        ld    l,a
        ld    h,0
        add   hl,hl               ; 80 = 8 x 10
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,de
        ld    a,c
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,h
        ld    h,a
        ld    a,(S_SCR)
        dec   a
        and   0xC0
        add   a,h
        ld    d,a
        ld    e,l
        pop   hl
        pop   bc
        pop   af
        push  af
        push  bc
        jp    c,gc_w
        rept  80
        ldi
        endr
gc_2:   pop   bc
        inc   c
        dec   b
        jp    nz,gc_1
        pop   af
        ret
gc_w:   ex    de,hl
        xor   a
        rept  80
        ld    (hl),a
        inc   hl
        endr
        jp    gc_2

; ---- the interrupt's beginning, after its PUSH AF: SP may be in the marks, and once
; the ASIC page is in, sprites would be there.  9 NOPs, as spl.asm has there
g_int:  ld    (G_ISP),sp
        ld    sp,G_XSTK
        jp    b_int
        assert $ - g_int == 10
g_out:  ld    a,1                 ; its end: AF and the return address were in the marks
        ld    (G_DIRTY),a
        ld    sp,(G_ISP)
        pop   af
        ei
        ret

; ---- line 255, from b_int: BC, HL are on its stack, the ASIC page is in
g_fr:   pop   hl
        pop   bc
        ld    sp,G_ISTK           ; (others may come while the music is made)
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
        xor   a                   ; the kernel's world: both ROMs (mus_go is in one), no bank (gr_go)
        ld    (B_ROM),a
        ld    a,GA_ROMS
        ld    (B_MODE),a
        ld    bc,GA_PORT
        out   (c),a
        call  mus_go              ; first of all: at the same line in every frame
        ld    hl,(G_T)
        inc   hl
        ld    (G_T),hl
        ld    a,(G_TN)
        or    a
        jr    z,gr_obj
        ld    hl,G_CNT
        inc   (hl)
        jp    m,gr_go             ; not yet
        ld    a,(hl)
        cp    TFRAMES
        jr    nz,gr_1
        xor   a
        ld    (hl),a
gr_1:   or    a
        jr    nz,gr_ink
        ld    a,(S_RDY)
        or    a
        jr    nz,gr_2
        dec   (hl)                ; not drawn yet: a frame later
        ld    hl,S_LATE
        inc   (hl)
        jr    gr_go
gr_2:   call  gr_flip
        ld    hl,G_TN
        dec   (hl)
        jr    nz,gr_3
        ld    a,0x80              ; the last: nothing; mode 0, the object's inks
        ld    (bi_md + 1),a
        ld    hl,g_inks
        ld    de,B_F
        ld    bc,8
        ldir
        ld    de,ASIC_PAL + 8
        ld    bc,8
        ldir
        jr    gr_go
gr_3:   xor   a
gr_ink: add   a,a
        ld    l,a
        ld    h,0
        ld    de,g_fade
        add   hl,de
        ld    de,B_F + 2
        ldi
        ldi
        jr    gr_go
gr_obj: ld    a,(S_RDY)
        or    a
        call  nz,gr_flip
gr_go:  call  bank_out
        ei
        call  mus_build
        call  up_step
        call  next_f
        ld    a,(S_PAGE)
        call  map_page
        ld    a,(S_CFG)
        or    a
        call  nz,bank_in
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
        jp    g_out

gr_flip:
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        xor   a
        ld    (S_RDY),a
        ret

g_fade: incbin "glz_fade.bin"     ; ink 1 for a title's frames
g_inks: incbin "glz_inks.bin"     ; the object's inks 0-7
        assert $ <= GLZ_ORG + GLZ_N
        assert $ <= G_TOPS
        display "glenz.asm: ",/D,$ - GLZ_ORG," of ",/D,GLZ_N," bytes"
