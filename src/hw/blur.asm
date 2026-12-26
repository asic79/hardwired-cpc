; blur.asm - page 72: the motion-blur vectors (tools/hwblur.py: the numbers, a model).  The logo's dots go over into a
; box, a ship, a star, a fan, a cylinder; mode 1, 25 Hz.  The last two pictures are on, the newer one in bit 0 of the
; pixels, the other in bit 1: three screens, picture p goes into screens p and p + 1 (mod 3) at once.  What is wiped, with PUSH: the words
; from page 73's list of what the two pictures there have in every row; a morph's bytes one by one.
;   0x0000, 0x4000, 0xC000: + 240 the 22 rows of lines 24-199; before them three rows: empty on 0x0000 (shown above
;   and below), the white rules' on 0x4000 (+ 80 the upper, + 160 the lower), the dots' lists on 0xC000 (V_LST)
;   0xA000 the line code (its end at 0xB200: the morph's dots), V_RAM the drawing, 0x9500 corners and lines (or shares)
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "sta_n.inc"
        include "blr_n.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
V_RAM   equ   0xBC00              ; .. 0xBF7F
V_SP0   equ   0x9DFE
VTX     equ   0x9500
V_PAR   equ   0x9540              ; a line: address, count and slope, its code, then the way on
V_ORG   equ   0xA000
D_XS    equ   0xB2                ; the dots: from, how far
D_YS    equ   0xB4
D_P     equ   0x95                ; how far of it now
T_YH    equ   0x8C
T_XB    equ   0x8E
V_TOP   equ   0xC8E0              ; the dots' lists: 6 x BLR_DOTS bytes, 0x800 apart, their ends (behind the screen's rows)
V_LST   equ   V_TOP - BLR_DOTS

        org   0xC000
        ld    sp,V_SP0
        xor   a
        ld    (W_ROM),a
        call  b_rom
        ld    hl,vr_i             ; (the frames go on with the cube's until the hooks change)
        ld    de,V_RAM
        ld    bc,vr_e - V_RAM
        ldir
        ld    a,0xC0              ; the standard RAM everywhere, no ASIC page
        ld    (S_CFG),a
        call  bank_in
        ld    hl,vl_z
        ld    de,V_ORG
        call  s_unz
        ld    h,T_YH              ; y -> its line's address, x -> its byte, its bits
        ld    l,0
vi_1:   ld    a,l
        rrca
        rrca
        rrca
        and   31
        ld    e,a                 ; row * 80
        ld    d,0
        push  hl
        ld    h,d
        ld    l,e
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ex    de,hl
        pop   hl
        ld    a,l
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,d
        ld    (hl),a
        inc   h
        ld    (hl),e
        inc   h
        ld    a,l
        rrca
        rrca
        and   63
        ld    (hl),a
        inc   h
        ld    a,l
        and   3
        inc   a
        ld    b,a
        ld    a,0x11
vi_2:   rrca
        djnz  vi_2
        ld    (hl),a
        ld    h,T_YH
        inc   l
        jr    nz,vi_1
vi_8:   ld    hl,0xC000           ; its screen: empty, but for the logo (no LDIR: it would read the ROM)
        ld    e,l
        ld    bc,0x0010           ; 16 x 256 x 4
vi_a:   dup   4
        ld    (hl),e
        inc   hl
        edup
        djnz  vi_a
        dec   c
        jr    nz,vi_a
        di
        ld    a,4
        ld    (W_ROM),a
        call  b_rom
        ei
        ld    b,40                ; from the strip (its lines are 8 higher there: + 1024 is line 8)
        ld    hl,0x0400 + 2 * 80 + 3 * 0x800 + 20
        ld    de,0xC000 + 3 * 80 + 3 * 0x800 + 20
vi_3:   push  bc
        push  hl
        push  de
        ld    bc,40
        ldir
        pop   hl
        call  vi_dn
        ex    de,hl
        pop   hl
        call  vi_dn
        pop   bc
        djnz  vi_3
        ld    hl,0                ; the empty rows (the cube was in them, its inks are the field's)
        ld    b,8
vi_4:   push  bc
        push  hl
        ld    d,h
        ld    e,l
        inc   de
        ld    bc,239
        ld    (hl),0
        ldir
        pop   hl
        ld    a,h
        add   a,8
        ld    h,a
        pop   bc
        djnz  vi_4
        di
        xor   a
        ld    (W_ROM),a
        call  b_rom
        ei
        ld    hl,0x4000 + 80      ; the upper rule once more
        ld    de,0x4000 + 81
        ld    bc,79
        call  vi_z
        ld    hl,0x5800 + 80
        ld    de,0x5800 + 81
        ld    c,79
        ld    (hl),0xFF
        ldir
vi_9:
        di                        ; from the next frame on it is ours
        ld    a,BLR_PAGE
        ld    (wf_pg),a
        ld    hl,v_sw
        ld    (wf_nc),hl
        ld    hl,vx_r
        ld    (wf_wc),hl
        ld    hl,v_out
        ld    (w_out + 1),hl
        ei
vi_7:   ld    a,(V_NEW)
        or    a
        jr    nz,vi_7
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        halt
        ld    hl,BLR_DOT          ; the first morph's dots
        ld    de,D_XS << 8
        ld    bc,0x400
        call  v_copy
        ld    a,4                 ; the other two are not on now
        ld    (W_ROM),a
        call  b_rom
        ld    hl,240
        call  vi_c
        xor   a
        ld    (W_ROM),a
        call  b_rom
        ld    hl,0x4000 + 240
        call  vi_c
        jp    v_main
vi_z:   ld    a,8                 ; 80 bytes in 8 lines
vz_1:   push  hl
        push  de
        push  bc
        ld    (hl),0
        ldir
        pop   bc
        pop   de
        pop   hl
        push  af
        ld    a,h
        add   a,8
        ld    h,a
        ld    a,d
        add   a,8
        ld    d,a
        pop   af
        dec   a
        jr    nz,vz_1
        ret
vi_c:   ld    a,8
vc_a:   push  hl
        ld    d,h
        ld    e,l
        inc   de
        ld    bc,1808 - 1
        ld    (hl),0
        ldir
        pop   hl
        ld    de,0x800
        add   hl,de
        dec   a
        jr    nz,vc_a
        ret
vi_dn:  ld    a,h                 ; a line down
        add   a,8
        ld    h,a
        and   0x38
        ret   nz
        ld    a,h
        sub   0x40
        ld    h,a
        ld    a,l
        add   a,80
        ld    l,a
        ret   nc
        inc   h
        ret

; ---- picture V_N
v_main: ld    hl,(V_N)
        ld    de,-BLR_N
        add   hl,de
        jr    c,v_end
        call  v_wipe              ; the list of what goes
        ld    a,(V_J)
        cp    BLR_M
        jr    nc,vm_1
        call  v_dots
        jr    vm_2
vm_1:   call  v_obj
vm_2:   ld    a,(V_Q)             ; until the picture before is on: then the third screen is free
        or    a
        jr    nz,vm_2
        call  v_ram
        ld    hl,V_Q
        inc   (hl)
        ld    hl,(V_N)
        inc   hl
        ld    (V_N),hl
        ld    hl,V_K              ; mod 3
        inc   (hl)
        ld    a,(hl)
        cp    3
        jr    c,vm_3
        ld    (hl),0
vm_3:   ld    hl,V_J              ; in the morph, then in the object
        inc   (hl)
        ld    a,(hl)
        cp    BLR_M + BLR_T
        jr    c,v_main
        ld    a,(V_O)
        cp    4
        jr    z,vm_4
        inc   a
        ld    (V_O),a
        ld    (hl),0
        jr    v_main
vm_4:   ld    (hl),BLR_M + 2      ; (the last one goes on; its corners have their own count)
        jr    v_main
v_end:  ld    hl,0xC000           ; the next part: stars.asm
        push  hl
        ld    a,STA_PAGE
        di                        ; (it lets them in again)
        ld    (S_PAGE),a
        jp    map_page

; ---- which pictures were on screen p + 1: p - 2, p - 3; the list of what goes there
v_wipe: ld    a,(V_K)
        ld    c,a
        ld    hl,v_x1
        call  v_tab
        ld    (V_CT),a            ; the screen
        ld    a,c
        ld    hl,V_DL             ; which of them were dots
        call  v_tab
        ld    (V_D3),a
        ld    (hl),0
        ld    a,c
        inc   a
        cp    3
        jr    c,vw_1
        xor   a
vw_1:   ld    hl,V_DL
        call  v_tab
        ld    (V_D2),a
        jp    v_list
v_tab:  add   a,l
        ld    l,a
        ld    a,(hl)
        ret
        align 4
v_x1:   defb  0x40,0xC0,0x00      ; screen p + 1
        align 4
v_x0:   defb  0x00,0x40,0xC0      ; screen p
        align 4
v_l1:   defb  0x00,0x40,0xC0      ; the same two, for lines
        align 4
v_l2:   defb  0x40,0xC0,0x00
        align 4
v_xk:   defb  0x40,0x80,0xC0

; ---- a morph's picture: how far every distance is by now
v_dots:
        ld    a,(V_J)
        ld    e,a
        ld    d,0
        ld    hl,v_share
        add   hl,de
        ld    a,(hl)
        or    a
        ld    d,a
        jr    nz,vd_2
        inc   a                   ; (all of it)
        ld    b,a
        jr    vd_3
vd_2:   ld    b,0
vd_3:   ld    c,d                 ; BC = the share of 1, 8.8
        ld    hl,D_P << 8
        ld    de,128
        exx
        ld    hl,D_P << 8
        exx
        exx
        ld    a,(V_O)             ; as far as this one's dots go
        ld    de,v_max
        add   a,e
        ld    e,a
        ld    a,(de)
        exx
vd_4:   ld    (hl),d              ; + n
        ex    af,af'
        ld    a,d
        neg
        exx
        ld    (hl),a              ; - n
        dec   l
        exx
        ex    af,af'
        inc   l
        ex    de,hl
        add   hl,bc
        ex    de,hl
        dec   a
        jr    nz,vd_4
        ld    a,(V_K)
        ld    c,a
        ld    hl,v_x0
        call  v_tab
        ld    (vq_b0 + 1),a
        ld    (vq_b1 + 1),a
        ld    a,c
        ld    hl,v_xk
        call  v_tab
        ld    (vq_x0 + 1),a
        ld    (vq_x1 + 1),a
        ld    a,c                 ; its list
        ld    hl,V_DL
        call  v_tab
        ld    (hl),1
        ld    a,1
        ld    (V_KIND),a
        ld    a,c
        add   a,a
        add   a,a
        add   a,a
        add   a,a                 ; 2 x 0x800 a picture
        add   a,V_TOP >> 8
        ld    h,a
        ld    l,V_TOP & 255
        ld    (vq_s0 + 1),hl
        add   a,8
        ld    h,a
        ld    (vq_s1 + 1),hl
        ret

; ---- an object's picture
v_obj:  xor   a
        ld    (V_KIND),a
        ld    a,(V_J)
        cp    BLR_M
        jr    nz,vo_1
        ld    a,(V_O)             ; a new one: its record
        ld    l,a
        add   a,a
        add   a,a
        add   a,l
        add   a,a                 ; x 10
        ld    e,a
        ld    d,0
        ld    hl,BLR_REC
        add   hl,de
        ld    de,V_REC
        ld    bc,10
        ldir
vo_1:   ld    hl,(V_KP)           ; the corners
        ld    de,VTX
        ld    a,(V_J)
        rrca
        ld    a,(V_P2)
        ld    c,a
        ld    b,0
        jr    nc,vo_2             ; (BLR_M is odd: the first one is on a stored one)
        ldir
        jr    vo_4
vo_2:   push  hl                  ; halfway to the next
        add   hl,bc
        ld    (V_KP),hl
        srl   c                   ; how many corners
        ld    b,c
        pop   de
        exx
        ld    hl,VTX
        exx
vo_3:   dup   2
        ld    a,(de)
        add   a,(hl)
        rra
        inc   de
        inc   hl
        exx
        ld    (hl),a
        inc   l
        exx
        edup
        djnz  vo_3
; ---- the lines
vo_4:   ld    a,(V_K)
        ld    c,a
        ld    hl,v_l1
        call  v_tab
        ld    ixh,a
        ld    a,c
        ld    hl,v_l2
        call  v_tab
        ld    ixl,a
        call  v_patch
        ld    a,(V_K)             ; screens 0xC000 and 0: two bits apart, so they have their own code
        cp    2
        ld    a,0
        jr    nz,vl_0
        ld    a,0x80
vl_0:   ld    (V_PL),a
        exx
        ld    hl,V_PAR
        ld    de,(V_LN)
        ld    a,(V_LC)
        ld    b,a
vl_1:   ld    a,(de)              ; HL' where the line goes, DE' the next corner's number, B' how many
        inc   de
        exx
        ld    h,VTX >> 8
        ld    l,a
        ld    c,(hl)
        inc   l
        ld    b,(hl)
        exx
        ld    a,(de)
        inc   de
        exx
        ld    l,a
        ld    e,(hl)
        inc   l
        ld    a,(hl)              ; from the upper corner C, B down to E
        sub   b
        jr    nc,vl_2
        ld    d,c
        ld    c,e
        ld    e,d
        ld    b,(hl)
        neg
vl_2:   ld    h,a                 ; the height
        ld    a,(V_PL)
        ld    d,a
        ld    a,e
        sub   c
        jr    nc,vl_3
        neg
        set   5,d                 ; to the left
vl_3:   ld    l,a
        cp    h
        ld    a,b
        jr    c,vl_5              ; steep
        jr    z,vl_5
        ld    a,h
        ld    h,l
        ld    l,a
        set   6,d
        ld    a,c
vl_5:   and   1
        ld    e,a                 ; 1: it starts on the second screen.  H the length, L the other way
        ld    a,h
        or    a
        jp    z,vl_no
        add   a,e
        inc   a
        rra
        exx
        ld    c,a                 ; (n + 1 + parity) / 2 pairs
        exx
        ld    a,e
        ex    de,hl               ; D the length, E the other way, H the code's bits
        or    a
        ld    a,ixh
        jr    z,vl_7
        ld    a,ixl
vl_7:   ld    l,b                 ; where: C, B
        ld    b,h
        ld    h,T_YH
        or    (hl)
        exx
        inc   l
        ld    (hl),a
        dec   l
        exx
        ld    a,l
        and   7
        or    b
        ld    b,a                 ; its code: which screens, flat, left, x & 3, y & 7
        inc   h
        ld    a,(hl)
        ld    l,c
        inc   h
        add   a,(hl)              ; + x / 4
        exx
        ld    (hl),a
        inc   l
        jr    nc,vl_6
        inc   (hl)
vl_6:   inc   l
        exx
        ld    a,c
        and   3
        add   a,a
        add   a,a
        add   a,a
        or    b
        ld    c,a
        ld    h,v_rec >> 8        ; slope: E * (65536 / D) as a product of 8 bits and shifts
        ld    l,d
        ld    a,(hl)
        ld    h,v_sq >> 8
        ld    b,a
        add   a,e
        ld    l,a
        jr    nc,vl_8
        inc   h
vl_8:   ld    a,b
        ld    b,(hl)              ; (a + b) ^ 2 / 4
        inc   h
        inc   h
        ld    h,(hl)
        sub   e
        jr    nc,vl_9
        neg
vl_9:   ld    e,h
        ld    l,a
        ld    h,v_sq >> 8
        ld    a,b
        sub   (hl)
        inc   h
        inc   h
        ld    b,a
        ld    a,e
        sbc   a,(hl)
        ld    h,a
        ld    l,b
        ld    a,d
vl_a:   add   hl,hl
        jr    c,vl_b
        add   a,a
        jr    nc,vl_a
        ld    a,h
        jr    vl_c
vl_b:   ld    a,255
vl_c:   ld    l,c
        ld    h,v_code >> 8
        ld    c,(hl)
        inc   h
        ld    b,(hl)
        exx
        ld    (hl),a
        inc   l
        ld    (hl),c
        inc   l
        exx
        ld    a,c
        exx
        ld    (hl),a
        inc   l
        exx
        ld    a,b
        exx
        ld    (hl),a
        inc   l
        ld    (hl),v_nx & 255
        inc   l
        ld    (hl),v_nx >> 8
        inc   hl
        dec   b
        jp    nz,vl_1
        jr    vl_d
vl_no:  exx
        dec   b
        jp    nz,vl_1
vl_d:   ld    a,l                 ; the last one
        sub   V_PAR & 255
        or    a
        jr    nz,vl_e
        ld    a,h
        sub   V_PAR >> 8
vl_e:   ld    (V_ANY),a
        dec   hl
        ld    (hl),v_ne >> 8
        dec   hl
        ld    (hl),v_ne & 255
        exx
        ret
; ---- the line code's way to the second screen: bit 6 (0, 0x4000) or bit 7 (0x4000, 0xC000)
v_patch: ld   a,(V_K)
        cp    2
        ret   z
        or    a
        ld    de,0xF4B4
        jr    z,vp_1
        ld    de,0xFCBC
vp_1:
        include "blr_f.inc"
        ret

; ---- every frame at line 255 (page 72 is in): what is on next, the inks
v_sw:   ld    a,(V_NEW)
        or    a
        jr    z,vs_1
        xor   a
        ld    (V_NEW),a
        ld    hl,v_evt
        ld    de,E_BUF + 2
        ld    bc,v_evte - v_evt
        ldir
        ld    hl,0x18E1           ; what cube.asm changed
        ld    (bi_bo + 6),hl
        ld    a,bi_out - bi_bo - 9 & 255
        ld    (bi_bo + 8),a
        ld    hl,0x1028           ; the upper rule's row
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),h
        ld    bc,0xBC0D
        out   (c),c
        inc   b
        out   (c),l
vs_1:   xor   a
        ld    (ASIC_SSA),a
        ld    (ASIC_SSA + 1),a
        ld    a,(V_Q)
        or    a
        jr    z,vs_3
        ld    hl,(G_T)
        ld    de,(V_TT)
        or    a
        sbc   hl,de
        jr    c,vs_3
        ld    a,h
        or    l
        jr    z,vs_2
        ld    hl,V_LATE
        inc   (hl)
vs_2:   inc   de
        inc   de
        ld    (V_TT),de
        ld    hl,V_Q
        dec   (hl)
        ld    a,(V_SB)
        inc   a
        cp    3
        jr    c,vs_4
        xor   a
vs_4:   ld    (V_SB),a
        ld    e,a
        ld    d,0
        ld    hl,vs_t
        add   hl,de
        ld    a,(hl)
        ld    (E_BUF + 10),a
vs_3:   ld    hl,(G_T)            ; the inks: white while the logo is still
        ld    de,-BLR_T0
        add   hl,de
        ld    hl,v_logo
        jr    nc,vs_6
        ld    hl,(G_T)
        ld    de,-BLR_OUT
        add   hl,de
        ld    a,BLR_FADE
        jr    nc,vs_5
        ld    a,h
        or    a
        ld    a,0
        jr    nz,vs_5
        ld    a,BLR_FADE
        sub   l
        jr    nc,vs_5
        xor   a
vs_5:   ld    l,a
        ld    h,0
        add   hl,hl
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,de
        ld    de,v_ink
        add   hl,de
vs_6:   ld    de,B_F + 2
        ld    bc,6
        ldir
        ret
vs_t:   defb  0x00,0x10,0x30
; events as in bobs.asm
v_evt:  defb  2,0,0,0,0,10
        defb  1,23,0x30,120,0,25
        defb  1,199,0,0,0,214
        defb  4,216,0x10,80,0,218
        defb  1,223,0,0,0,226
        defb  1,247,0,0,0,255
        defb  0
v_evte:
        assert v_evte - v_evt + 2 <= C_LOWB - E_BUF

vr_i:   disp  V_RAM
; ---- all that needs the screens' RAM: the wiping, the drawing.  Both ROMs are out
v_ram:  ld    a,0x0C
        ld    (W_ROM),a
        call  b_rom
        ld    a,(V_K)
        ld    c,a
        ld    a,(V_D2)            ; the dots of the picture before the last, on its own screen
        or    a
        jr    z,vr_1
        ld    a,c
        inc   a
        cp    3
        jr    c,$ + 3
        xor   a
        call  vr_l
        xor   a
        call  vr_e1
        ld    a,h
        add   a,(V_LST + 0x800 >> 8) - (V_TOP >> 8)
        ld    h,a
        ld    l,V_LST & 255
        xor   a
        call  vr_e1
vr_1:   ld    (vr_sp + 1),sp
        ld    a,(V_D3)            ; of the one before: that is its second screen
        or    a
        jr    z,vr_3
        ld    a,c
        call  vr_l
        ld    a,c
        ld    de,vr_x
        add   a,e
        ld    e,a
        ld    a,(de)
        ld    c,a
        ld    b,0
        ld    a,h
        add   a,8
        ld    (vr_s2 + 2),a
        ld    sp,hl
        ld    ixl,BLR_DOTS / 8
        call  vr_p
vr_3:   ld    sp,(vr_sp + 1)
; ---- the hulls
        ld    a,(V_CN)
        or    a
        jr    z,vc_9
        ld    ixl,a
        ld    a,(B_EV)
        ld    ixh,a
        ld    iy,vc_e
        ld    hl,V_CL
        ld    bc,0
vc_1:   ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    iyl,a
        ld    (vc_l + 1),hl
        ex    de,hl
        ld    de,0x800
        ld    a,8
        ld    sp,hl
        add   hl,de
        jp    (iy)
vc_l:   ld    hl,0
        ld    (vc_s + 1),sp
        ld    sp,(vr_sp + 1)
        ld    a,(B_EV)            ; an interrupt in that row: it pushed 8 bytes, maybe left of what goes
        cp    ixh
        jr    nz,vc_x
vc_k:   dec   ixl
        jp    nz,vc_1
        jr    vc_9
vc_x:   ld    ixh,a
        push  hl
vc_s:   ld    hl,0                ; its last line
        ld    de,-0x800 + 8
        ld    a,8
vc_y:   dup   8
        dec   hl
        ld    (hl),b
        edup
        add   hl,de
        dec   a
        jr    nz,vc_y
        pop   hl
        jr    vc_k
vc_9:   ld    a,(V_KIND)
        or    a
        jp    nz,vq
        ld    a,(V_ANY)
        or    a
        jr    z,vr_9
        ld    sp,V_PAR
        ld    de,0x800
v_nx:   pop   hl
        pop   bc
        ld    a,128
        ret
v_ne:
vr_sp:  ld    sp,0
vr_9:   xor   a
        ld    (W_ROM),a
        jp    b_rom
        align 32
        assert ($ & 255) <= 256 - 32
        defs  24,0xC5             ; PUSH BC
vc_e:   dec   a
        jp    z,vc_l
        ld    sp,hl
        add   hl,de
        jp    (iy)
vr_l:   add   a,a                 ; A -> its list
        add   a,a
        add   a,a
        add   a,a
        add   a,V_LST >> 8
        ld    h,a
        ld    l,V_LST & 255
        ret
vr_x:   defb  0x40,0x80,0xC0
        assert (vr_x & 255) < 253
vr_e1:  ld    b,BLR_DOTS / 8
vr_2:
        dup   4
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (de),a
        edup
        djnz  vr_2
        ret
; (SP is in a list: no calls; the way back is known)
vr_p:   ld    sp,hl
vr_4:
        dup   4
        pop   hl
        ld    a,h
        xor   c
        ld    h,a
        ld    (hl),b
        edup
        dec   ixl
        jr    nz,vr_4
vr_s1:  ld    a,0
        or    a
        jr    nz,vr_5
        inc   a
        ld    (vr_s1 + 1),a
        ld    ixl,BLR_DOTS / 8
vr_s2:  ld    sp,V_LST
        jr    vr_4
vr_5:   xor   a
        ld    (vr_s1 + 1),a
        jp    vr_3
; ---- the dots: one half of them into one half of the list
        MACRO DOTS lb, lx
        ld    h,D_XS + 1
        ld    l,c
        ld    e,(hl)
        dec   h
        ld    a,(hl)
        ld    d,D_P
        ex    de,hl
        add   a,(hl)
        ld    b,a
        ld    h,D_YS + 1
        ld    l,c
        ld    e,(hl)
        dec   h
        ld    a,(hl)
        ld    d,D_P
        ex    de,hl
        add   a,(hl)
        ld    l,a
        ld    h,T_YH + 1
        ld    e,(hl)
        dec   h
        ld    d,(hl)
        ld    l,b
        ld    h,T_XB
        ld    a,(hl)
        inc   h
        ld    b,(hl)
        add   a,e
        ld    l,a
        ld    a,d
lb:      adc   a,0
        ld    h,a
        push  hl
        ld    a,b
        and   0xF0
        or    (hl)
        ld    (hl),a
        ld    a,h
lx:      xor   0
        ld    h,a
        ld    a,b
        and   0x0F
        or    (hl)
        ld    (hl),a
        inc   c
        ENDM
vq:     ld    c,128 - BLR_DOTS / 2 ; (their tables begin with a gap, each half)
vq_s0:  ld    sp,0
vq_1:   DOTS  vq_b0,vq_x0
        jp    p,vq_1
vq_s1:  ld    sp,0
        ld    c,256 - BLR_DOTS / 2
vq_2:   DOTS  vq_b1,vq_x1
        jp    m,vq_2
        jp    vr_sp
; ---- an interrupt's end (twist.asm's own again)
v_out:  ld    sp,(G_ISP)
        pop   af
        ei
vx_r:   ret
; ---- the list of what goes: from page 73, where picture after picture has its first line (0: nothing), then for every
; row of 8 a span's number; 252: none; 253: one more in the row before; 254: the end
v_list: ld    a,BLR_PAGE + 1
        ld    (S_PAGE),a
        call  map_page
        exx
        ld    hl,V_CL
        ld    c,0
        exx
        ld    hl,(V_WP)
        ld    a,(hl)
        inc   hl
        or    a
        jr    z,vw_9
        exx
        ld    d,T_YH
        ld    e,a
        ld    a,(V_CT)
        ld    b,a
        ld    a,(de)
        or    b
        ld    b,a
        inc   d
        ld    a,(de)
        ld    e,a
        ld    d,b
        exx
        jr    vw_2
vw_3:   exx                       ; a row on
        ld    a,e
        add   a,80
        ld    e,a
        jr    nc,vw_4
        inc   d
vw_4:   exx
vw_2:   ld    a,(hl)
        inc   hl
        cp    252
        jr    nc,vw_5
        ld    d,BLR_SPA >> 8
        ld    e,a
        ld    a,(de)
        exx
        add   a,e
        ld    (hl),a
        inc   hl
        ld    a,d
        adc   a,0
        ld    (hl),a
        inc   hl
        inc   c
        exx
        inc   d
        ld    a,(de)
        add   a,vc_e & 255
        exx
        ld    (hl),a
        inc   hl
        exx
        jr    vw_3
vw_5:   jr    z,vw_3
        cp    254
        jr    z,vw_9
        exx
        ld    a,e
        sub   80
        ld    e,a
        jr    nc,vw_4
        dec   d
        jr    vw_4
vw_9:   ld    (V_WP),hl
        exx
        ld    a,c
        exx
        ld    (V_CN),a
        ld    a,(V_J)             ; 16 bytes of the next morph's dots
        sub   BLR_M
        cp    64
        jr    nc,vw_0
        ld    l,a
        ld    a,(V_O)
        cp    4
        jr    nc,vw_0
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ex    de,hl
        inc   a
        add   a,a
        add   a,a
        add   a,BLR_DOT >> 8
        ld    h,a
        ld    l,0
        add   hl,de
        ld    a,d
        add   a,D_XS
        ld    d,a
        ld    bc,16
        ldir
vw_0:   ld    a,BLR_PAGE
        ld    (S_PAGE),a
        jp    map_page
; ---- BC bytes from HL of page 73 to DE
v_copy: ld    a,BLR_PAGE + 1
        ld    (S_PAGE),a
        push  bc
        call  map_page
        pop   bc
        ldir
        ld    a,BLR_PAGE
        ld    (S_PAGE),a
        jp    map_page
V_NEW:  defb  1
V_N:    defw  0
V_K:    defb  0                   ; V_N mod 3
V_J:    defb  0                   ; where in the object's time
V_O:    defb  0
V_Q:    defb  0                   ; pictures that are ready
V_TT:   defw  BLR_T0
V_SB:   defb  2                   ; the screen that is on
V_LATE: defb  0
V_KIND: defb  0
V_ANY:  defb  0
V_D2:   defb  0
V_D3:   defb  0
V_CN:   defb  0
V_CT:   defb  0
V_PL:   defb  0
V_REC:                            ; the object: two bytes a corner, lines, where they are, its corners now
V_P2:   defb  0
V_LC:   defb  0
V_LN:   defw  0
V_KP:   defw  0
        defs  4,0
V_WP:   defw  BLR_WIP
        align 4
V_DL:   defb  0,0,0
V_CL:   defs  90,0
vr_e:
        assert $ <= 0xBF80
        display "blur.asm: ",/D,$ - V_RAM," of 896 bytes at V_RAM"
        ent
        align 8
v_max:  include "blr_m.inc"
v_logo: defb  BLR_LOG0,BLR_LOG1,BLR_LOG0,BLR_LOG1,BLR_LOG0,BLR_LOG1
        include "blr_t.inc"       ; v_share, BLR_REC, v_ink
        align 256
v_code: incbin "blr_c.bin"        ; the line code's 256 ways in: low, high
v_sq:   incbin "blr_q.bin"        ; n * n / 4: low 512, high 512
v_rec:  incbin "blr_r.bin"
vl_z:   incbin "blr_l.zx"
BLR_KEY: incbin "blr_k.bin"       ; the corners
        assert $ <= 0x10000
        display "blur.asm: ",/D,$ - 0xC000," bytes"
