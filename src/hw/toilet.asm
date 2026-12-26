; toilet.asm - the raytraced toilet (tools/hwtoilet.py: the pictures, the model).  Runs from
; its cart page's beginning (bubbles.asm jumps there); three blocks:
;   0xC000   the beginning, in the page itself
;   T_HORG   the frame's interrupt and its variables
;   T_ORG    the player, where bubbles.asm was
; Mode 0, two screens, a picture in three frames: only what differs from the one two before
; is written, straight from the cart page, every line twice.  The bobs' interrupt with the white
; rules goes on.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_n.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "toi_n.inc"
GA_ROMS equ   0x81
S_CFG   equ   S_DRAW
S_ROMS  equ   S_V + 30
S_PAGE  equ   S_V + 31
PAL     equ   ASIC_PAL
BLUE    equ   0x14
TWI_PAGE equ  71
T_HORG  equ   0x9480              ; .. 0x95FF
T_ORG   equ   0xA410
T_BUF   equ   0xAC00              ; .. 0xB690

        org   0xC000
        ld    de,-(TOI_T0 - 3)    ; the bubbles have faded
ti_1:   halt
        ld    hl,(G_T)
        add   hl,de
        jr    nc,ti_1
        ld    hl,ti_h
        ld    de,T_HORG
        ld    bc,th_end - T_HORG
        ldir
        ld    hl,t_out
        di
        ld    (bi_fr - 2),hl
        ld    hl,t_fr
        ld    (bi_hk + 1),hl
        ei
ti_2:   halt                      ; bubbles.asm's lines are still used until the next line 255
        ld    a,(T_SW)
        or    a
        jr    nz,ti_2
        ld    hl,ti_p
        ld    de,T_ORG
        ld    bc,tp_end - T_ORG
        ldir
        jp    T_ORG

ti_h:   disp  T_HORG
T_SW:   defb  1                   ; 1: the display is still the bubbles'
T_MB:   defb  0                   ; 1: the music is being made
T_DUE:  defw  0                   ; when the picture that is ready is due
t_ink:  defs  32,0                ; the inks

t_out:  ld    sp,(G_ISP)
        pop   af
        ei
        ret
; ---- line 255, from b_int, as bubbles.asm's u_fr: it may interrupt itself anywhere
t_fr:   pop   hl
        pop   bc
        ld    a,(G_ISP + 1)
        sub   (G_ISTK >> 8) - 1
        cp    2
        ld    sp,G_ISTK
        jr    nc,tf_s
        ld    sp,(G_ISP)
tf_s:   push  bc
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
        ld    hl,T_MB
        ld    a,(hl)
        or    a
        jr    nz,tf_9             ; (it is still being made)
        inc   (hl)
        call  mus_go              ; first of all: at the same line in every frame
        ld    hl,(G_T)
        inc   hl
        ld    (G_T),hl
        ld    a,(T_SW)
        or    a
        call  nz,tf_new
        ld    a,(S_RDY)
        or    a
        jr    z,tf_1
        ld    hl,(G_T)
        ld    de,(T_DUE)
        sbc   hl,de               ; (no carry from OR)
        jr    c,tf_1
        ld    a,(S_SCR)
        dec   a
        and   0x30
        ld    (bi_sh + 1),a
        ld    (ASIC_SSA),a
        ld    hl,t_ink
        ld    de,B_F
        ld    bc,8
        ldir
        ld    de,PAL + 8
        ld    c,24
        ldir
        xor   a
        ld    (S_RDY),a
tf_1:   call  bank_out
        ei
        call  mus_build
        call  up_step
        call  next_f
        ld    a,(S_PAGE)
        call  map_page
        xor   a
        ld    (T_MB),a
tf_9:   ld    a,(S_ROMS)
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
        jp    t_out

; ---- once: mode 0, all blue, no sprites, the rules as before the bubbles
tf_new: xor   a
        ld    (T_SW),a
        ld    hl,ASIC_SPR + 4
        ld    de,8
        ld    b,16
tn_1:   ld    (hl),a
        add   hl,de
        djnz  tn_1
        ld    hl,t_blue
        ld    de,B_F
        ld    c,8                 ; (B = 0)
        ldir
        ld    hl,PAL + 8
        ld    b,12
tn_2:   ld    (hl),BLUE
        inc   hl
        ld    (hl),0
        inc   hl
        djnz  tn_2
        ld    hl,t_disp
        ld    de,E_BUF
        ld    c,t_dispe - t_disp
        ldir
        ld    de,bi_top           ; (bubbles.asm had its own there)
        ld    c,3
        ldir
        ld    de,bi_bot
        ld    c,3
        ldir
        ld    a,0x80
        ld    (bi_md + 1),a
        ret
t_blue: defw  BLUE,BLUE,BLUE,BLUE
t_disp: defb  0,7
        defb  2,0,0,0,0,20
        defb  1,207,0x10,0,0,214
        defb  4,216,0x10,80,0,255
        defb  0
t_dispe:
        defb  0x23,0x23,0x23
        defb  0x7E,0x23,0xE5
th_end:
        assert $ <= 0x9600
        ent

ti_p:   disp  T_ORG
        ld    a,0x0C              ; the ROMs out: an interrupt's return address is on the screen
        ld    (S_ROMS),a
        call  b_rom
        ld    (tp_sp + 1),sp      ; both screens empty
        ld    sp,0
        ld    hl,0
        ld    b,l
tp_1:   rept  32
        push  hl
        endr
        djnz  tp_1
        ld    sp,0x4000
tp_2:   rept  32
        push  hl
        endr
        djnz  tp_2
tp_sp:  ld    sp,0
        xor   a
        ld    (S_ROMS),a
        call  b_rom
        ld    hl,tt_ink
        ld    de,t_ink
        ld    bc,32
        ldir

; ---- picture N
t_l:    ld    a,(T_K)
        call  t_get
        ld    (T_R),hl
        ld    a,(T_N)             ; the window's first line
        ld    l,a
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de               ; 3N
        ex    de,hl
        ld    hl,68
        or    a
        sbc   hl,de
        jr    nc,tl_1             ; it opens: (68 - 3N) / 2
        ld    hl,-672
        add   hl,de
        jr    c,tl_1              ; it closes: (3N - 672) / 2
        ld    hl,0
tl_1:   srl   h
        rr    l
        ld    a,l
        cp    35
        jr    c,tl_2
        ld    a,35
tl_2:   ld    (T_E2),a
        ld    b,a
        ld    a,(S_SCR)
        dec   a
        and   0xC0
        ld    (tr_b + 1),a
        ld    (tb_b + 1),a
        ld    a,(T_E0)            ; what differs, where the window was and is
        cp    b
        jr    nc,tl_3
        ld    a,b
tl_3:   ld    hl,(T_R)
        call  t_ren
        ld    a,(T_E2)
        ld    b,a
        ld    a,(T_E0)
        cp    b
        jr    z,tl_5
        jr    c,tl_4
        ld    a,(T_N)             ; the lines it uncovers
        add   a,36 - TOI_N1
        call  t_get
        ld    de,T_BUF
        push  de
        call  s_unz
        pop   hl
        xor   a
        call  t_ren
        jr    tl_5
tl_4:   ld    c,a                 ; the lines it has left: C .. B - 1 and from below
        ld    a,b
        sub   c
        ld    b,a
tl_6:   ld    a,c
        call  t_bl
        ld    a,69
        sub   c
        call  t_bl
        inc   c
        djnz  tl_6
tl_5:   ld    hl,(T_E1)           ; E1, E2 -> E0, E1
        ld    (T_E0),hl
        ld    hl,(T_T)
        ld    (T_DUE),hl
        inc   hl
        inc   hl
        inc   hl
        ld    (T_T),hl
        ld    a,1
        ld    (S_RDY),a
tl_7:   halt
        ld    a,(S_RDY)
        or    a
        jr    nz,tl_7
tl_10:  ld    hl,S_SCR
        ld    a,(hl)
        xor   1
        ld    (hl),a
        ld    hl,T_K
        inc   (hl)
        ld    a,(hl)
        cp    36
        jr    nz,tl_8
        ld    (hl),0
tl_8:   ld    hl,T_N
        inc   (hl)
        ld    a,(hl)
        cp    TOI_N2 + 3
        jp    nz,t_l
tl_9:   ld    a,TWI_PAGE          ; twist.asm, in its page
        ld    (S_PAGE),a
        call  map_page
        jp    0xC000

T_N:    defb  TOI_N1
T_K:    defb  TOI_N1
T_R:    defw  0
T_E0:   defb  35
T_E1:   defb  35
T_E2:   defb  35
T_T:    defw  TOI_T0 + 3 * TOI_N1 - 1

; ---- record A: its page in, HL = its address
t_get:  ld    l,a
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        ld    de,tt_tab
        add   hl,de
        ld    a,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    (S_PAGE),a
        call  map_page
        ex    de,hl
        ret

; ---- the runs at HL -> the screen, but for the first and last A lines
t_ren:  ld    (tr_lo + 1),a
        neg
        add   a,70
        ld    (tr_hi + 1),a
        ld    ixh,tr_e >> 8
        ld    iy,tt_rows
        ld    c,0
tr_r:   ld    a,(hl)
        inc   hl
        or    a
        jr    z,tr_n
        ld    b,a
        ld    a,c
tr_lo:  cp    0
        jr    c,tr_sk
tr_hi:  cp    0
        jr    nc,tr_sk
        ld    e,(iy + 0)
        ld    a,(iy + 1)
tr_b:   or    0
        ld    d,a
tr_1:   push  bc
        ld    a,(hl)              ; skip
        inc   hl
        add   a,e
        ld    e,a
        jr    nc,tr_2
        inc   d
tr_2:   ld    a,(hl)              ; so many LDI
        inc   hl
        add   a,a
        cpl
        add   a,(tr_e & 255) + 1
        ld    ixl,a
        push  hl
        push  de
        call  tr_j
        pop   de
        pop   hl
        set   3,d
        call  tr_j
        res   3,d
        pop   bc
        djnz  tr_1
tr_n:   inc   iy
        inc   iy
        inc   c
        ld    a,c
        cp    70
        jr    nz,tr_r
        ret
tr_sk:  inc   hl
        ld    e,(hl)
        inc   hl
        ld    d,0
        add   hl,de
        djnz  tr_sk
        jr    tr_n
tr_j:   jp    (ix)

; ---- line A: blue
t_bl:   push  bc
        add   a,a
        ld    l,a
        ld    h,0
        ld    de,tt_rows
        add   hl,de
        ld    e,(hl)
        inc   hl
        ld    a,(hl)
tb_b:   or    0
        ld    h,a
        ld    l,e
        call  tb_1
        set   3,h
        call  tb_1
        pop   bc
        ret
tb_1:   push  hl
        ld    b,43                ; (LDIR would read the ROM over the screen)
tb_2:   ld    (hl),0
        inc   hl
        djnz  tb_2
        pop   hl
        ret

        if    ($ & 255) > 256 - 87
        ds    256 - ($ & 255),0
        endif
        rept  43
        ldi
        endr
tr_e:   ret
        include "toi_t.inc"
tp_end:
        assert $ <= T_BUF
        display "toilet.asm: ",/D,$ - T_ORG," + ",/D,th_end - T_HORG," bytes"
        ent
        assert $ <= 0xC000 + TOI_CODE
        ds    0xC000 + TOI_CODE - $,0
