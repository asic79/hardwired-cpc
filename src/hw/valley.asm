; valley.asm - page 75: the chequered valley (tools/hwvalley.py).  The stars' code (page 74) has it rise from this page's rows
; and leaves its raster interrupt (x_bnd, x_val), its way out in RAM: 0xB100-0xB3FF, 0xBC00-0xBF7F are not ours.
; The balls: 32, 50 Hz.  Their moves are reckoned here, a step ahead or more (V_REC); 16 sprites hold them, one to five each.
; A sprite's new picture is made in RAM (V_PIC), then copied right after line 255, the topmost first: the beam comes later.
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "val_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
V_B     equ   0x8C00              ; 32 balls: vx, x, vy - the gravity, y (9.7 bits)
V_S     equ   0x8D80              ; 16 sprites: the ball that places it (its x's low byte in V_B), its place in the picture: x + 4, y; -
V_VAR   equ   0x8D00
V_REC   equ   0x9500              ; 8 steps to come, 128 bytes each (4-7: V_REC2): 16 x (X, Y), how many new pictures, (sprite's page, page)
V_REC2  equ   0x8E00
V_PIC   equ   0xA0                ; 16 pages for pictures (the first step needs them all)
V_PICN  equ   16
MANY    equ   8                   ; so many a frame

        org   0xC000
        jr    v_go
        include "val_t.inc"       ; 0xC002: the rows' addresses
v_go:   ld    sp,0x9DFE
        ei
        ld    hl,vi_var
        ld    de,V_VAR
        ld    bc,vi_e - vi_var
        ldir
        ld    hl,vi_b
        ld    de,V_B
        ld    bc,256
        ldir
        ld    hl,V_S
        ld    b,64
v_i1:   ld    (hl),0xFF           ; no ball: off
        inc   l
        djnz  v_i1
        ld    a,0xC6
        ld    (S_CFG),a
        call  bank_in
        ld    hl,v_dat
        ld    de,0x4000
        call  s_unz
        ld    hl,VB_BF            ; the bounces' eight fields -> records
        ld    de,VB_REC
        ld    a,8
v_i2:   push  de
        ld    bc,VAL_NB
v_i3:   ldi
        inc   de
        inc   de
        inc   de
        inc   de
        inc   de
        inc   de
        inc   de
        jp    pe,v_i3
        pop   de
        inc   de
        dec   a
        jr    nz,v_i2
        call  v_make              ; the first pictures: they are there before they can be seen
v_i4:   halt
        ld    hl,(G_T)
        ld    de,-(VAL_GO - 1)
        add   hl,de
        jr    nc,v_i4
        di
        ld    a,VAL_PAGE
        ld    (wf_pg),a
        ld    hl,v_sw
        ld    (wf_nc),hl
        ei
; ---- step after step
v_loop: ld    hl,(V_LEFT)
        dec   hl
        ld    (V_LEFT),hl
        ld    a,h
        or    l
        jr    z,v_end
v_wt:   ld    a,(V_N)             ; is there a free record
        cp    8
        jr    nc,v_wt
        call  v_move
        call  v_make
        jr    v_loop
v_end:  ld    hl,0xC000           ; dots.asm: the ball of dots.  (The interrupt here still shows the last steps)
        push  hl
        ld    a,VAL_PAGE + 1
        di
        ld    (S_PAGE),a
        jp    map_page

; ---- the balls move: free flight, then this step's bounces
v_move: ld    hl,V_B              ; (those that are gone fly on: no sprite looks at them)
        ld    b,16
        MACRO FLY
        ld    e,(hl)              ; x + vx
        inc   l
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        add   a,e
        ld    (hl),a
        inc   l
        ld    a,(hl)
        adc   a,d
        ld    (hl),a
        inc   l
        ld    a,(hl)              ; vy + the gravity: what it was, one step ago
        add   a,VAL_GR
        ld    (hl),a
        ld    e,a
        inc   l
        ld    a,(hl)
        adc   a,0
        ld    (hl),a
        inc   l
        ld    d,a
        ld    a,(hl)
        add   a,e
        ld    (hl),a
        inc   l
        ld    a,(hl)
        adc   a,d
        ld    (hl),a
        inc   l
        ENDM
vm_1:   FLY
        FLY
        dec   b
        jp    nz,vm_1
vm_3:   ld    hl,(V_PBN)
        ld    a,(hl)
        inc   hl
        ld    (V_PBN),hl
        or    a
        ret   z
        ld    b,a
vm_4:   ld    hl,(V_PBW)
        ld    a,(hl)
        inc   hl
        ld    (V_PBW),hl
        ld    c,a
        add   a,a
        add   a,a
        add   a,a                 ; (the two flags go)
        ld    l,a
        ld    h,V_B >> 8
        bit   7,c
        jr    nz,vm_7
        bit   6,c
        jr    nz,vm_6
        ld    a,l
        ld    (V_LAST),a
        ld    de,(V_PBF)
        or    a
        DUP   4
        ld    a,(de)
        inc   de
        add   a,(hl)
        ld    (hl),a
        inc   l
        ld    a,(de)
        inc   de
        adc   a,(hl)
        ld    (hl),a
        inc   l
        EDUP
        ld    (V_PBF),de
        djnz  vm_4
        ret
vm_6:   ex    de,hl               ; with the one before
        ld    hl,(V_LAST)
        push  bc
        ld    bc,8
        ldir
        pop   bc
        djnz  vm_4
        ret
vm_7:   djnz  vm_4
        ret

; ---- a record: this step's new pictures, where the sprites are
v_make: ld    hl,(V_PSN)
        ld    a,(hl)
        inc   hl
        ld    (V_PSN),hl
        ld    b,a
        ld    a,(V_W)
        call  v_rec
        ld    (V_RP),hl
        ld    a,l
        or    64
        ld    l,a
        ld    (hl),0
        ld    a,b
        or    a
        jr    z,vk_9
vk_2:   push  bc
        call  v_one
        pop   bc
        djnz  vk_2
vk_9:   ld    de,(V_RP)           ; the places
        ld    hl,V_S
        ld    iyl,16
vk_3:   ld    c,(hl)              ; its ball
        inc   l
        ld    b,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        cp    0xFF
        jr    z,vk_8
        push  hl
        ld    l,c
        ld    c,a
        ld    h,V_B >> 8
        ld    a,(hl)              ; 2 x (x - its place in the picture - 4)
        rla
        inc   l
        ld    a,(hl)
        rla
        push  hl
        ld    h,0
        rl    h
        sub   b
        jr    nc,vk_4
        dec   h
vk_4:   ld    l,a
        add   hl,hl
        ex    de,hl
        ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        ex    de,hl
        pop   hl
        inc   l
        inc   l
        inc   l
        ld    a,(hl)              ; y - its place + 1
        rla
        inc   l
        ld    a,(hl)
        rla
        ld    h,0
        rl    h
        sub   c
        jr    nc,vk_5
        dec   h
vk_5:   ld    l,a
        inc   hl
        ex    de,hl
        ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        ex    de,hl
        pop   hl
vk_6:   inc   l
        dec   iyl
        jp    nz,vk_3
        ld    hl,V_W              ; it is ready
        ld    a,(hl)
        inc   a
        and   7
        ld    (hl),a
        ld    hl,V_N
        inc   (hl)
        ret
vk_8:   xor   a                   ; off: below the screen
        ld    (de),a
        inc   e
        ld    (de),a
        inc   e
        ld    a,300 & 255
        ld    (de),a
        inc   e
        ld    a,300 >> 8
        ld    (de),a
        inc   e
        jr    vk_6

v_rec:  ld    h,V_REC >> 8        ; record A -> HL
        bit   2,a
        jr    z,vr_1
        ld    h,V_REC2 >> 8
vr_1:   ld    l,0
        rra
        rr    l
        rra
        ret   nc
        inc   h
        ret

; ---- one sprite: off, or a new picture
v_one:  ld    hl,(V_PSK)
        ld    a,(hl)
        inc   hl
        ld    (V_PSK),hl
        ld    c,a
        and   15
        ld    b,a                 ; B the sprite
        add   a,a
        add   a,a
        add   a,V_S & 255
        ld    l,a
        ld    h,V_S >> 8
        ld    a,c
        rrca
        rrca
        rrca
        rrca
        and   15
        jr    nz,vo_1
        inc   l
        inc   l
        ld    (hl),0xFF
        ret
vo_1:   ld    c,a                 ; C balls
        ex    de,hl
        ld    hl,(V_PSB)
        ld    a,(hl)
        inc   hl
        ld    (V_PSB),hl
        ld    (de),a
        inc   e
        ld    hl,(V_PSP)          ; its own place: x + 4, y
        ld    a,(hl)
        rrca
        rrca
        rrca
        rrca
        and   15
        add   a,4
        ld    (de),a
        inc   e
        ld    a,(hl)
        and   15
        ld    (de),a
        bit   3,c                 ; only another ball: the picture stays
        jr    z,vo_3
        inc   hl
        ld    (V_PSP),hl
        ret
vo_3:   ld    a,(V_FREE)          ; a page for it
        or    a
        jr    z,vo_3
        ld    hl,V_FREE
        dec   (hl)
        ld    hl,V_PG
        ld    a,(hl)
        inc   a
        cp    V_PIC + V_PICN
        jr    c,vo_4
        ld    a,V_PIC
vo_4:   ld    (hl),a
        ld    d,a                 ; D the page
        ld    hl,(V_RP)
        ld    a,l
        or    64
        ld    l,a
        ld    a,(hl)
        inc   (hl)
        add   a,a
        inc   a
        add   a,l
        ld    l,a
        ld    a,b
        add   a,0x40              ; the sprite's own
        ld    (hl),a
        inc   l
        ld    (hl),d
        ld    e,0                 ; empty: PUSHed from its end down (an interrupt's bytes are wiped, too), but for the last 32
        ld    h,d
        ld    l,e
        inc   h
        ld    (V_SP),sp
        ld    sp,hl
        ld    h,e
        ld    l,e
        ld    b,14
vo_5:   DUP   8
        push  hl
        EDUP
        djnz  vo_5
        ld    sp,(V_SP)
        ld    h,d
        xor   a
        DUP   31
        ld    (hl),a
        inc   l
        EDUP
        ld    (hl),a
        ld    a,h
        ld    b,c
vo_6:   push  bc
        ld    b,a
        push  af
        ld    hl,(V_PSP)
        ld    a,(hl)
        inc   hl
        ld    (V_PSP),hl
        rlca                      ; x << 4 | y -> y << 4 | x
        rlca
        rlca
        rlca
        ld    l,a
        ld    h,b
        ld    d,1
        ld    e,2
        ld    c,3
        call  v_ball
        pop   af
        pop   bc
        djnz  vo_6
        ret
v_ball:
        include "val_d.inc"

; ---- every frame at line 255, the ASIC at 0x4000
v_sw:   ld    hl,0                ; above the valley: all black
        ld    (ASIC_PAL),hl
        ld    (ASIC_PAL + 2),hl
        ld    (ASIC_PAL + 4),hl
        ld    (ASIC_PAL + 6),hl
        ld    (ASIC_BORDER),hl
        ld    hl,(G_T)            ; the balls' inks
        ld    de,-VAL_FAD
        add   hl,de
        ld    a,0
        jr    nc,vs_1
        ld    a,h
        or    a
        ld    a,15
        jr    nz,vs_1
        srl   l
        cp    l
        jr    c,vs_1
        ld    a,l
vs_1:   ld    c,a
        add   a,a
        add   a,c
        add   a,a
        ld    c,a
        ld    b,0
        ld    hl,v_fad
        add   hl,bc
        ld    de,ASIC_SPRPAL
        DUP   6
        ldi
        EDUP
        ld    a,(V_ONCE)
        or    a
        jr    nz,vs_2
        inc   a
        ld    (V_ONCE),a
        ld    hl,ASIC_SPRPAL      ; (what others have left in the sprites is not to be seen)
        xor   a
        ld    b,30
vs_8:   ld    (hl),a
        inc   l
        djnz  vs_8
        ld    hl,vs_evt           ; the raster interrupt: only the valley's line
        ld    de,E_BUF + 2
        ld    bc,vs_evte - vs_evt
        ldir
vs_2:   ld    a,(V_N)
        or    a
        ret   z
        ld    hl,(G_T)
        ld    de,(V_TT)
        or    a
        sbc   hl,de
        ret   c
        ld    a,h
        or    l
        jr    z,vs_3
        ld    a,(V_ONCE)          ; (the first one may take its time)
        cp    2
        jr    c,vs_3
        ld    hl,V_LATE
        inc   (hl)
vs_3:   ld    a,(V_R)             ; its record
        call  v_rec
        ld    de,ASIC_SPR
        ld    a,16
vs_4:   DUP   4
        ldi
        EDUP
        ex    de,hl
        ld    (hl),9              ; twice as wide: mode 1's pixels
        ex    de,hl
        inc   e
        inc   e
        inc   e
        inc   e
        dec   a
        jr    nz,vs_4
        ld    a,(hl)              ; the new pictures
        inc   l
        or    a
        jr    z,vs_9
        ld    c,a
        ld    a,(V_DONE)          ; (those that were done a frame ago)
        ld    b,a
        ld    a,c
        sub   b
        ld    c,a
        ld    a,b
        add   a,a
        add   a,l
        ld    l,a
        ld    b,MANY
vs_5:   push  bc
        ld    d,(hl)
        inc   l
        ld    a,(hl)
        inc   l
        push  hl
        ld    h,a
        xor   a
        ld    l,a
        ld    e,a
        ld    bc,256
vs_6:   DUP   32
        ldi
        EDUP
        jp    pe,vs_6
        ld    hl,V_FREE
        inc   (hl)
        ld    hl,V_DONE
        inc   (hl)
        pop   hl
        pop   bc
        dec   c
        jr    z,vs_9
        djnz  vs_5
        ret                       ; the rest in the next frame
vs_9:   xor   a
        ld    (V_DONE),a
        ld    hl,V_R
        ld    a,(hl)
        inc   a
        and   7
        ld    (hl),a
        ld    hl,V_N
        dec   (hl)
        ld    a,(V_ONCE)
        cp    1
        ld    hl,VAL_FAL
        jr    z,vs_7              ; the first step is on until they fall
        ld    hl,(V_TT)
        inc   hl
vs_7:   ld    (V_TT),hl
        ld    a,2
        ld    (V_ONCE),a
        ret
vs_evt: defb  1,0,0,0,0,VAL_TOP - 3
        defb  2,0,0,0,0,255
        defb  0
vs_evte:
v_fad:  incbin "val_f.bin"

vi_var: disp  V_VAR
V_PBN:  defw  VB_BN + 1
V_PBW:  defw  VB_BW
V_PBF:  defw  VB_REC
V_PSN:  defw  VB_SN
V_PSK:  defw  VB_SK
V_PSB:  defw  VB_SB
V_PSP:  defw  VB_SP
V_LAST: defw  V_B
V_SP:   defw  0
V_LEFT: defw  VAL_ST
V_RP:   defw  0
V_TT:   defw  VAL_GO
V_W:    defb  0                   ; the record that is written, shown, how many are ready
V_R:    defb  0
V_N:    defb  0
V_FREE: defb  V_PICN
V_PG:   defb  V_PIC
V_DONE: defb  0
V_ONCE: defb  0
V_LATE: defb  0
        ent
vi_e:
vi_b:   incbin "val_b.bin"
v_dat:  incbin "val_s.zx"
val_r:  incbin "val_r.bin"
        include "hand.asm"
        display "valley.asm: ",/D,$ - 0xC000," bytes"
        assert $ <= 0x10000
