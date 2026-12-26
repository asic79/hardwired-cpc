; hand.asm - in valley.asm's page: the hand with the sponge (tools/hwhand.py).  dots.asm comes to h_go when the cube is gone.
; Its picture stays on the 16 sprites, 50 Hz; what is under it goes from the valley: a table of times, looked through all the time.
H_TAB   equ   0xA000              ; 54 x 80 cells: when (255: it is gone); first the sprites' pictures, a few at a time
H_WAY   equ   0x8C00              ; 512 steps: x; then y
H_VAR   equ   0x9500

h_go:   ld    sp,0x9DFE
        ei
        ld    hl,hi_var
        ld    de,H_VAR
        ld    bc,hi_e - hi_var
        ldir
        ld    hl,h_way
        ld    de,H_WAY
        call  s_unz
        ld    hl,h_p0             ; the topmost first: it comes from below
        ld    de,0x4000
        ld    bc,3 * 256
        call  h_pic
        di
        ld    a,VAL_PAGE
        ld    (wf_pg),a
        ld    hl,h_sw
        ld    (wf_nc),hl
        ei
        ld    hl,h_p1
        ld    de,0x4300
        ld    bc,4 * 256
        call  h_pic
        ld    hl,h_p2
        ld    de,0x4700
        ld    bc,4 * 256
        call  h_pic
        ld    hl,h_p3
        ld    de,0x4B00
        ld    bc,3 * 256
        call  h_pic
        ld    hl,h_p4
        ld    de,0x4E00
        ld    bc,2 * 256
        call  h_pic
        ld    hl,h_gone
        ld    de,H_TAB
        call  s_unz
        ld    a,0xC0              ; the standard RAM at 0x4000 from now on, also after the frame's work
        ld    (S_CFG),a
        call  bank_in
; ---- the cells whose time has come, again and again
h_loop: ld    hl,(G_T)
        ld    de,-HND_TE          ; the hand has gone: all of them
        add   hl,de
        ld    a,254
        jr    c,hl_2
        ld    de,HND_TE - HND_G0
        add   hl,de
        jr    nc,h_loop
        srl   h
        rr    l
        ld    a,l
hl_2:   ld    c,a                 ; C: up to this one
        ld    ix,h_rows
        ld    hl,H_TAB
        ld    b,54
hl_3:   ld    iyh,5
        ld    e,(ix+0)            ; DE: its first line's bytes
        inc   ix
        ld    d,(ix+0)
        inc   ix
        ld    a,l                 ; IYL: its first cell
        ld    iyl,a
        ld    a,c
hl_4:
        DUP   15
        cp    (hl)
        jr    nc,hl_hit
        inc   l
        EDUP
        cp    (hl)
        jr    nc,hl_hit
        inc   hl
        dec   iyh
        jp    nz,hl_4
        djnz  hl_3
        ld    a,c
        cp    254
        jr    nz,h_loop
h_end:  ld    hl,0xC000           ; ice.asm
        push  hl
        ld    a,77
        di
        ld    (S_PAGE),a
        jp    map_page
hl_hit: ld    (hl),255            ; two bytes, one above the other; then these 16 again
        push  hl
        ld    a,l
        sub   iyl
        add   a,e
        ld    l,a
        ld    a,d
        adc   a,0
        ld    h,a
        xor   d                   ; (a row may go on at its 2 KB block's beginning)
        and   8
        jr    z,hh_1
        ld    a,h
        sub   8
        ld    h,a
hh_1:   ld    (hl),0
        ld    a,h
        add   a,8
        ld    h,a
        ld    (hl),0
        pop   hl
        ld    a,l
        and   0xF0
        ld    l,a
        ld    a,c
        jp    hl_4

; some sprites' pictures: packed at HL -> the sprites from DE on, BC bytes
h_pic:  push  de
        push  bc
        ld    de,H_TAB
        call  s_unz
        pop   bc
        pop   de
        push  bc
        ld    hl,H_TAB
hp_1:   DUP   16
        ldi
        EDUP
        jp    pe,hp_1
        pop   bc
        ld    hl,H_NUM            ; so many sprites are there
        ld    a,(hl)
        add   a,b
        ld    (hl),a
        ret

; ---- every frame at line 255, the ASIC at 0x4000
h_sw:   ld    hl,0                ; above the valley: all black
        ld    (ASIC_PAL),hl
        ld    (ASIC_PAL + 2),hl
        ld    (ASIC_PAL + 4),hl
        ld    (ASIC_PAL + 6),hl
        ld    (ASIC_BORDER),hl
        ld    a,(H_ONCE)
        or    a
        jr    nz,hs_1
        inc   a
        ld    (H_ONCE),a
        ld    hl,h_inks
        ld    de,ASIC_SPRPAL
        ld    bc,28
        ldir
hs_1:   ld    hl,(G_T)            ; the way, up to this frame
        ld    de,(H_T)
        or    a
        sbc   hl,de
        jr    c,hs_3
        jr    z,hs_3
        inc   de
        ld    (H_T),de
        ld    hl,(H_P)
        inc   hl
        ld    (H_P),hl
        ld    a,(hl)
        inc   h
        inc   h
        ld    c,(hl)
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        ld    hl,(H_X)
        add   hl,de
        ld    (H_X),hl
        ld    a,c
        ld    e,a
        rla
        sbc   a,a
        ld    d,a
        ld    hl,(H_Y)
        add   hl,de
        ld    (H_Y),hl
        jr    hs_1
hs_3:   ld    hl,(G_T)            ; is it here
        ld    de,-HND_T0
        add   hl,de
        jr    nc,hs_off
        ld    a,h
        cp    HND_TE - HND_T0 >> 8
        jr    nc,hs_off
        ld    a,(H_NUM)
        or    a
        ret   z
        ld    b,a
        ld    hl,(H_X)
        add   hl,hl
        ld    (H_X2),hl
        ld    ix,h_spr
        ld    iy,ASIC_SPR
hs_4:   ld    hl,(H_X2)
        ld    e,(ix+0)
        ld    d,(ix+1)
        add   hl,de
        ld    (iy+0),l
        ld    (iy+1),h
        ld    hl,(H_Y)
        ld    e,(ix+2)
        ld    d,(ix+3)
        add   hl,de
        ld    (iy+2),l
        ld    (iy+3),h
        ld    a,(ix+4)
        ld    (iy+4),a
        ld    de,5
        add   ix,de
        ld    e,8
        add   iy,de
        djnz  hs_4
        ret
hs_off: ld    hl,ASIC_SPR + 4
        ld    b,16
        ld    de,8
        xor   a
hs_5:   ld    (hl),a
        add   hl,de
        djnz  hs_5
        ret

h_spr:
        include "hnd_s.inc"
h_rows:
        include "hnd_r.inc"
h_inks: incbin "hnd_i.bin"
hi_var: disp  H_VAR
H_T:    defw  HND_T0              ; the place now: frame, its step, x, y
H_P:    defw  H_WAY
H_X:    defw  HND_X
H_Y:    defw  HND_Y
H_X2:   defw  0
H_NUM:  defb  0
H_ONCE: defb  0
        ent
hi_e:
h_dat:  incbin "hnd_d.bin"
        include "hnd_n.inc"
