; credits.inc - the credits (tools/hwcred.py: the script's format there).
; Lines of text are strips in screen RAM; a raster interrupt before each puts
; it in place with the split screen and the vertical soft scroll, 256 lines at
; 50 Hz.  The interrupt runs over everything else, so whatever takes the ASIC
; page out keeps R_CUR = the RMR2 it wants (unpack.inc's bank_in / bank_out).
        include "cred_n.inc"
        include "zoom_n.inc"
C_ON    equ   V + 32              ; the interrupt: 0 only wakes a HALT
C_FLAG  equ   V + 33              ; set at line 255
C_EV    equ   V + 34              ; the next event
C_PTR   equ   V + 36              ; the script
C_WAIT  equ   V + 38
C_TODO  equ   V + 39              ; this frame's flags
C_COPY  equ   V + 40              ; bank, from, to, rows
C_CLR   equ   V + 46
C_UP    equ   V + 48              ; the second unpacker's variables, 14 bytes
C_TOP   equ   V + 62              ; the soft scroll of line 0
C_PRI   equ   V + 63              ; the first event's interrupt line
C_SP    equ   V + 64
C_NUP   equ   V + 66              ; the unpacker's calls this frame
E_BUF   equ   0x8C00              ; events: split line, address, scroll, next interrupt

CR_DLY  equ   14
L_CRED  equ   255                 ; the frame's line: the same moment as L_FRAME
                                  ; before, as the sync moves down 32 lines
        assert L_FRAME + 32 == L_CRED

; ---- the interrupt, 0x38 jumps here with AF saved.  It comes in the sync of
; the line three above the strip: split line and address before the next line's
; display ends, the scroll in the border at the end of the line after that:
; konCePCja counts it from the line that follows, AceDL at once, and that line
; can be the last one of the strip above.
cr_int: push  bc
        push  hl
        ld    bc,GA_PORT + RMR2_P0_ASIC
        out   (c),c
        ld    hl,(C_EV)
        ld    a,(hl)
        inc   hl
        or    a
        jr    z,ci_fr
        ld    (ASIC_SPLT),a
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSA),a
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSA + 1),a
        ld    b,CR_DLY
        djnz  $
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSCR),a
        ld    a,(hl)
        inc   hl
        ld    (ASIC_PRI),a
        ld    (C_EV),hl
ci_out: ld    bc,GA_PORT
        ld    a,(R_CUR)
        out   (c),a
        pop   hl
        pop   bc
        pop   af
        ei
        ret
ci_fr:  inc   a
        ld    (C_FLAG),a
        jr    ci_out

; ---- the intro is over: the picture goes black, and the screen becomes 256
; lines high.  One frame of 35 rows, and then the sync at row 34 instead of 30
; keep it 312 lines from sync to sync.
cred_start:
        ld    a,L_FRAME
        ld    (ASIC_PRI),a
        ei
        halt
        di
        call  mus_go
        ld    hl,ASIC_PAL
        ld    b,34
cs_1:   ld    (hl),0
        inc   hl
        djnz  cs_1
        ld    de,0x0422           ; R4 = 34: this frame
        call  crtc
        ld    de,0x0C10           ; the blank page
        call  crtc
        ld    bc,GA_PORT + GA_MODE1_LOUP
        out   (c),c
        ld    a,16                ; the next one's line 16: set now, as the music
        ld    (ASIC_PRI),a        ; may take longer than that (it stays pending)
        call  mus_build
        call  up_step
        ei
        halt
        di
        ld    de,0x0426
        call  crtc
        ld    de,0x0722
        call  crtc
        ld    de,0x0620
        call  crtc
        xor   a
        ld    (C_FLAG),a
        ld    (C_WAIT),a
        ld    (C_TOP),a
        ld    (E_BUF),a
        ld    hl,E_BUF
        ld    (C_EV),hl
        ld    hl,0xC000
        ld    (C_PTR),hl
        ld    a,L_CRED
        ld    (C_PRI),a
        ld    (ASIC_PRI),a
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        ld    (C_ON),a
        call  next_f

; ==== a frame of the credits
cframe: ei
cf_1:   halt
        ld    a,(C_FLAG)
        or    a
        jr    z,cf_1
        xor   a
        ld    (C_FLAG),a
        call  mus_go
        call  cr_step
        call  mus_build
        call  up_step
        call  cr_work
        call  next_f
        jr    cframe

next_f: ld    hl,(FRAME)
        inc   hl
        ld    (FRAME),hl
        ret
crtc:   ld    b,0xBC              ; register D = E
        out   (c),d
        inc   b
        out   (c),e
        ret

; ---- the script: this frame's display, inks, job; the rest is for cr_work
cr_step:
        xor   a
        ld    (ASIC_SPLT),a
        ld    (C_TODO),a
        ld    hl,C_WAIT
        cp    (hl)
        jr    z,cr_1
        dec   (hl)
        jp    cr_go
cr_1:   ld    a,CR_PAGE
        call  map_page
        ld    hl,(C_PTR)
        ld    a,(hl)
        cp    0xFF
        jr    z,cr_end
        inc   hl
        or    a
        jr    nz,cr_2
        ld    a,(hl)
        inc   hl
        dec   a
        ld    (C_WAIT),a
        ld    (C_PTR),hl
        jp    cr_go
cr_end: ld    de,0x042A           ; the end: a frame of 43 rows, 32 lines more, as the
        call  crtc                ; next part's sync is 32 lines higher
        ld    a,ZM_PAGE           ; and its code (zoom.asm) from the cart
        call  map_page
        ld    hl,0xC000
        ld    de,0x9000
        ld    bc,0x400            ; (the rest by itself: no time in this frame)
        ldir
        ld    sp,STACK
        jp    0x9000
cr_2:   ld    (C_TODO),a
        rrca
        call  c,cr_disp
        ld    a,(C_TODO)
        and   8
        jr    z,cr_3
        ld    de,ASIC_PAL + 2
        ld    bc,6
        ldir
cr_3:   ld    a,(C_TODO)
        and   4
        jr    z,cr_4
        call  up_swap
        call  up_start
        call  up_swap
cr_4:   ld    a,(C_TODO)
        and   2
        jr    z,cr_5
        ld    de,C_COPY
        ld    bc,6
        ldir
cr_5:   ld    a,(C_TODO)
        and   0x20
        jr    z,cr_6
        ld    a,(hl)
        inc   hl
        ld    (C_CLR),a
cr_6:   ld    a,(C_TODO)
        and   0x10
        jr    z,cr_7
        ld    a,(hl)
        inc   hl
        ld    (C_NUP),a
cr_7:   ld    (C_PTR),hl
cr_go:  ld    a,(C_TOP)           ; the picture's top, the events from the first
        ld    (ASIC_SSCR),a
        ld    hl,E_BUF
        ld    (C_EV),hl
        ld    a,(C_PRI)
        ld    (ASIC_PRI),a
        ret

cr_disp:                          ; HL = slot, row, events ... -> E_BUF
        ld    a,(hl)
        inc   hl
        add   a,a
        ld    e,a
        ld    d,0
        ld    ix,cr_ma
        add   ix,de
        ld    e,(ix + 0)          ; + 40 characters for every 8 rows
        ld    d,(ix + 1)
        ld    a,(hl)
        inc   hl
        push  hl
        ld    c,a
        ex    de,hl
        ld    de,40
cd_1:   sub   8
        jr    c,cd_2
        add   hl,de
        jr    cd_1
cd_2:   ex    de,hl
        ld    a,c
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,a
        ld    (C_TOP),a
        ld    a,e
        ld    e,d
        ld    d,12
        call  crtc
        ld    d,13
        ld    e,a
        call  crtc
        pop   hl
        ld    b,(hl)
        inc   hl
        ld    de,E_BUF
        ld    a,b
        or    a
        ld    a,L_CRED
        jr    z,cd_4
        ld    a,(hl)              ; the first interrupt, three lines above
        sub   3
cd_4:   ld    (C_PRI),a
        inc   b
        jr    cd_6
cd_5:   ld    c,(hl)              ; the line
        inc   hl
        ld    a,c
        dec   a
        ld    (de),a
        inc   e
        ld    a,(hl)
        and   15
        add   a,a
        push  bc
        ld    c,a
        ld    b,0
        ld    ix,cr_ma
        add   ix,bc
        pop   bc
        ld    a,(ix + 1)
        ld    (de),a
        inc   e
        ld    a,(ix + 0)
        ld    (de),a
        inc   e
        ld    a,(hl)              ; the scroll: first row - line, 0-7, << 4
        inc   hl
        and   0xF0
        ld    ixl,a
        ld    a,c
        add   a,a
        add   a,a
        add   a,a
        add   a,a
        neg
        add   a,ixl
        and   0x70
        ld    (de),a
        inc   e
        ld    a,b                 ; the next one's interrupt
        dec   a
        ld    a,L_CRED
        jr    z,cd_7
        ld    a,(hl)
        sub   3
cd_7:   ld    (de),a
        inc   e
cd_6:   djnz  cd_5
        xor   a                   ; line 255
        ld    (de),a
        ret

; ---- what may take its time: the RAM cleared, a strip's half copied, unpacking
cr_work:
        ld    a,(C_TODO)
        and   0x20
        call  nz,cr_clr
        ld    a,(C_TODO)
        and   2
        call  nz,cr_copy
        ld    a,(C_TODO)
        and   0x10
        ret   z
        call  up_swap
        ld    a,(C_NUP)           ; (as many as the tool counts for this frame)
cw_1:   push  af
        call  up_step
        pop   af
        dec   a
        jr    nz,cw_1
up_swap:                          ; the two unpackers' variables; keeps HL
        push  hl
        ld    hl,C_UP
        ld    de,U_PH
        ld    b,14
us_1:   ld    c,(hl)
        ld    a,(de)
        ld    (hl),a
        ld    a,c
        ld    (de),a
        inc   hl
        inc   de
        djnz  us_1
        pop   hl
        ret

cr_clr: di                        ; 4K at C_CLR, with the stack: no interrupt in here
        ld    a,RMR2_P0
        call  rm_set
        ld    (C_SP),sp
        ld    a,(C_CLR)
        add   a,16
        ld    h,a
        ld    l,0
        ld    sp,hl
        ld    h,l
        ld    b,l
cc_1:   push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        djnz  cc_1
        ld    sp,(C_SP)
        ld    a,RMR2_P0_ASIC
        call  rm_set
        ei
        ret

cr_copy:
        ld    a,(C_COPY)
        call  bank_in
        ld    hl,(C_COPY + 1)
        ld    de,(C_COPY + 3)
        ld    a,(C_COPY + 5)
cy_1:   ld    bc,CR_W + 0x4000    ; (B out of the LDIs' reach)
        rept  CR_W
        ldi
        endr
        ex    af,af'
        ld    a,e                 ; the next line
        sub   CR_W
        ld    e,a
        ld    a,d
        sbc   a,0
        add   a,8
        ld    d,a
        and   0x38
        jr    nz,cy_2
        ld    a,d                 ; the next row
        sub   0x40
        ld    d,a
        ld    a,e
        add   a,80
        ld    e,a
        jr    nc,cy_2
        inc   d
cy_2:   ex    af,af'
        dec   a
        jp    nz,cy_1
        jp    bank_out
cr_ma:  CR_MA
