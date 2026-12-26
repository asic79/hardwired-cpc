; cubes.asm - page 78: the green glass cubes (tools/hwcubes.py).  Two cubes of jelly bounce on the blue floor, a small one, then a big one.
; The shape is drawn live (cubedraw.inc) into two buffers, always from the buffer's first line on, as fast as it goes (2 - 7 frames each, the
; tool's timeline); its place on the screen changes 50 times a second: a buffer is a ring of 32 rows of 64 bytes, as high as the screen, the
; CRTC's start address and the ASIC's scroll turn it.  The floor's colour is pen 0 and the border, as on the Amiga.
; ice.asm comes here when its field is empty.
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
CUB_PAGE equ  78
PAL     equ   ASIC_PAL
CU_RAM  equ   0xB500              ; the raster interrupt's part: a page
CU_IN   equ   0xB4A0              ; a shape's data
        ifndef CK_DLY
CK_DLY  equ   13
        endif
CU_ST   equ   0x5400              ; all of them, unpacked: bank 4

        org   0xC000
c_go:   ld    sp,0x9DFE
        di
        ld    a,CUB_PAGE
        ld    (S_PAGE),a
        call  map_page
        ei
        ld    hl,cr_c
        ld    de,CU_RAM
        ld    bc,cr_e - cr_c
        ldir
        ld    a,0xC0              ; buffer 1, then buffer 0; the ice's field is on the screen until then: empty, only its caption's
        call  c_cfg               ; black pixels are in it
        call  c_zero
        di                        ; from the next line 255 on this part's picture
        ld    a,CUB_PAGE
        ld    (wf_pg),a
        ld    hl,c_fr
        ld    (wf_nc),hl
        ld    hl,c_wk
        ld    (wf_wc),hl
        ld    hl,c_out
        ld    (w_out + 1),hl
        ei
c_g1:   halt
        ld    a,(CU_PH)
        or    a
        jr    z,c_g1
        halt
        ld    a,0xC3
        call  c_cfg
        call  c_zero
        ld    a,0xC4
        call  c_cfg
        ld    hl,cu_dat
        ld    de,CU_ST
        call  s_unz
        call  c_tabs
; ---- shape after shape
c_1:    ld    a,0xC4
        call  c_cfg
        ld    hl,(CU_PTR)
        ld    de,CU_IN
        ld    bc,48
        ldir
        ld    a,(C_BUF)           ; buffer 0 at 0x4000: 0xC3, buffer 1: 0xC0
        or    a
        ld    a,0xC3
        jr    z,$ + 4
        ld    a,0xC0
        call  c_cfg
        ld    hl,CU_IN + 1
        call  c_shape
        ld    de,-CU_IN
        add   hl,de
        ld    de,(CU_PTR)
        add   hl,de
        ld    (CU_PTR),hl
        ld    a,1
        ld    (CU_RDY),a
        ld    hl,C_BUF
        xor   (hl)
        ld    (hl),a
c_2:    halt                      ; until it is on the screen
        ld    a,(CU_RDY)
        or    a
        jr    nz,c_2
        ld    a,(CU_IN)           ; the next one's time
        ld    e,a
        ld    d,0
        ld    hl,(CU_NXT)
        add   hl,de
        ld    (CU_NXT),hl
        ld    hl,(CU_CNT)
        dec   hl
        ld    (CU_CNT),hl
        ld    a,h
        or    l
        jr    nz,c_1
c_end:  ld    hl,0xC000           ; the light cubes (light.asm): R1 is 32, the buffers empty
        push  hl
        ld    a,79
        di
        ld    (S_PAGE),a
        jp    map_page

c_cfg:  ld    (S_CFG),a
        jp    bank_in
c_zero: ld    hl,0x4000
        ld    bc,0
cz_1:   DUP   16
        ld    (hl),c
        inc   hl
        EDUP
        bit   7,h
        jr    z,cz_1
        ret

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
c_fr:   ld    hl,CU_PH
        ld    a,(hl)
        or    a
        jr    nz,cf_1
        inc   (hl)
        ld    hl,cu_evs           ; the first time: the events, 64 bytes a row, no split
        ld    de,E_BUF + 2
        ld    bc,cu_eve - cu_evs
        ldir
        ld    hl,c_ev
        ld    (bi_top + 1),hl     ; (the ice has put a jump there)
        xor   a
        ld    (E_BUF + 1),a
        ld    (ASIC_SPLT),a
        ld    bc,0xBC01
        out   (c),c
        ld    bc,0xBD20
        out   (c),c
cf_1:   ld    a,(B_MODE)
        and   0xFC
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    (PAL),hl
        ld    a,(CU_RDY)          ; a new shape?
        or    a
        jr    z,cf_2
        ld    hl,(G_T)
        ld    de,(CU_NXT)
        or    a
        sbc   hl,de
        jr    c,cf_2
        ld    a,h                 ; the most a shape came too late
        or    l
        jr    z,cf_l
        ld    a,(CU_LAT)
        cp    l
        jr    nc,cf_l
        ld    a,l
        ld    (CU_LAT),a
cf_l:   xor   a
        ld    (CU_RDY),a
        ld    a,(CU_SHW)
        xor   0x20
        ld    (CU_SHW),a
cf_2:   ld    hl,(G_T)            ; the cube's first line, + 64
        ld    de,-CUB_T0
        add   hl,de
        ld    a,64
        jr    nc,cf_3
        ld    de,-(CUB_TE - CUB_T0)
        push  hl
        add   hl,de
        pop   hl
        jr    c,cf_3
        ld    de,cu_y
        add   hl,de
        ld    a,(hl)
cf_3:   ld    c,a
        push  bc
        ld    hl,(G_T)            ; the big cube's lower part: E = its place, D = its first line on the screen, 0: it has none
        ld    de,-CUB_T2
        add   hl,de
        ld    e,a
        ld    d,0
        jr    nc,cf_6
        push  hl
        ld    bc,-CUB_SN
        add   hl,bc
        pop   hl
        call  nc,cu_get
cf_6:   pop   bc
        ld    a,e
        sub   64                  ; above the screen: its first rows come again at the bottom
        sbc   a,a
        ld    (CU_NEG),a
        ld    a,c
        cp    64 + 40             ; low: what is below the screen comes at the top
        jr    nc,cf_4
        call  c_up
        jr    cf_5
cf_4:   ld    hl,0
        call  c_five
cf_5:   push  bc
        push  de
        ld    a,d                 ; the events: the split's interrupt is 4 lines above
        or    a
        jr    z,$ + 4
        sub   4
        dec   a                   ; (A - 1: "is it before or at the next one's")
        ld    hl,cu_evs
        ld    de,E_BUF + 2
cv_1:   ld    bc,5
        ldir
        cp    (hl)
        jr    nc,cv_2
        inc   a
        ld    (de),a
        inc   de
        push  hl
        ld    hl,cu_ev3
        ld    c,5
        ldir
        pop   hl
        ld    a,0xFF
cv_2:   ldi
        dec   hl
        ld    b,(hl)
        inc   hl
        inc   b
        jr    nz,cv_1
        ldi
        pop   de
        ld    a,d
        or    a
        jr    z,cf_7
        dec   a
        ld    (ASIC_SPLT),a
        ld    a,64
        sub   e
        ld    e,a
        and   7                   ; its scroll
        rlca
        rlca
        rlca
        rlca
        ld    (CU_SC2),a
        ld    a,e                 ; the ring's line that is there
        add   a,d
        call  c_ring
        ld    a,h
        ld    (ASIC_SSA),a
        ld    a,l
        ld    (ASIC_SSA + 1),a
cf_7:   pop   bc
        ld    a,c                 ; low: its last lines come at the top, black there until ck_1.  From line 64 on that can be later
        cp    64 + 64
        jr    c,$ + 7
        ld    a,60
        ld    (E_BUF + 7),a
        ld    a,64                ; the ring's line that is the screen's first
        sub   c
        ld    e,a
        and   7
        rlca
        rlca
        rlca
        rlca
        ld    (ASIC_SSCR),a
        ld    a,e
        call  c_ring
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),h
        ld    bc,0xBC0D
        out   (c),c
        inc   b
        out   (c),l
        ret
c_ring: and   0xF8                ; A = a line of the ring -> HL = the address of its row
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl               ; 32 characters a row
        ld    a,(CU_SHW)
        or    h
        ld    h,a
        ret
c_five: ld    (PAL + 2),hl        ; pens 1 - 5 all HL
        ld    (PAL + 4),hl
        ld    (PAL + 6),hl
        ld    (PAL + 8),hl
        ld    (PAL + 10),hl
        ret

        include "cubedraw.inc"
        include "cub_t.inc"
cu_y:   incbin "cub_y.bin"
cu_dat: incbin "cub_d.zx"
; the events: 2, which, 0, 0, 0, the next one's line .. 0: line 255's
cu_evs: defb  2,ck_0 & 255,0,0,0, 26
        defb  2,ck_1 & 255,0,0,0, 117
        defb  2,ck_2 & 255,0,0,0, 222
        defb  2,ck_4 & 255,0,0,0, 255, 0
cu_eve:
cu_ev3: defb  2,ck_3 & 255,0,0,0

cr_c:   disp  CU_RAM
c_ev:   ld    a,(hl)
        inc   hl
        inc   hl
        inc   hl
        inc   hl
        push  hl
        push  de
        ld    l,a
        ld    h,CU_RAM >> 8
        jp    (hl)
ck_1:   call  c_up                ; the greens over the black
ck_0:   pop   de
        pop   hl
        jp    bi_out
ck_2:   push  ix                  ; the floor and the greens over it in the same line (the original's greens come 12 lines
        push  iy                  ; lower): 35 NOPs, between the right end of the cube and its left one; the floor in the middle of them
        ld    (ck_sp + 1),sp
        ld    b,CK_DLY
        djnz  $
        ld    ix,0x0968
        ld    iy,0x0857
        ld    de,0x0746
        ld    bc,0x0635
        ld    hl,0x0015
        ld    sp,PAL + 12
        push  ix
        push  iy
        push  de
        ld    (PAL),hl
        ld    (ASIC_BORDER),hl
        push  bc
        ld    bc,0x0524
        push  bc
ck_sp:  ld    sp,0
        pop   iy
        pop   ix
        jr    ck_0
ck_3:   ld    b,25                ; the lower part: its scroll, in the border just before it
        djnz  $
        ld    a,(CU_SC2)
        ld    (ASIC_SSCR),a
        jr    ck_0
cu_get: add   hl,hl               ; the table is in another page
        ld    de,CUB_S
        add   hl,de
        ld    a,CUB_SP
        call  map_page
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    a,CUB_PAGE
        jp    map_page
ck_4:   ld    a,(CU_NEG)
        or    a
        jr    z,ck_0
        ld    hl,0x0015
        ld    (PAL + 2),hl
        ld    (PAL + 4),hl
        ld    (PAL + 6),hl
        ld    (PAL + 8),hl
        ld    (PAL + 10),hl
        jr    ck_0
c_up:   ld    hl,0x0512
        ld    (PAL + 2),hl
        ld    hl,0x0623
        ld    (PAL + 4),hl
        ld    hl,0x0734
        ld    (PAL + 6),hl
        ld    hl,0x0845
        ld    (PAL + 8),hl
        ld    hl,0x0956
        ld    (PAL + 10),hl
c_wk:   ret                       ; (nothing to do after the music)
c_out:  ld    sp,(G_ISP)          ; the frame interrupt's end
        pop   af
        ei
        ret
CU_PH:  defb  0                   ; the picture is this part's
CU_SHW: defb  0x10                ; the shown buffer: 0x10 (0x4000) or 0x30
CU_RDY: defb  0                   ; a shape waits
CU_LAT: defb  0                   ; frames the latest shape was late
CU_NEG: defb  0
CU_SC2: defb  0
CU_NXT: defw  CUB_T1              ; when it is to come
CU_PTR: defw  CU_ST
CU_CNT: defw  CUB_N
        assert $ <= CU_RAM + 0x100
        ent
cr_e:
        assert $ <= 0x10000
        display "cubes.asm: ",/D,$ - 0xC000," bytes"
