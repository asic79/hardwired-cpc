; ice.asm - page 77: the vector ice (tools/hwice.py).  A plane flies in and becomes the field; the letters TSL rise out of it, turn,
; faster and faster, sink.  hand.asm comes here when the valley is gone.
; The main program reckons the pictures ahead (icecalc.inc), their changes go into the stream (icerec.inc); the frame's work after the
; music (i_work) plays them when their time has come, draws the plane, puts the caption up.
; The screen: 0xC000.  Lines 0-119 its own rows, from line 120 on (a split) the 2 KB blocks' beginning.
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
ICE_PAGE equ  77
PAL     equ   ASIC_PAL
        IFDEF I_TEST
I_BASE  equ   0
        ELSE
I_BASE  equ   0xC000
        ENDIF
I_RAM   equ   0x9600              ; the raster interrupt, the way into i_work, their variables (a page)
I_CAP   equ   0x6800              ; the caption, unpacked: until it is on the screen
I_OUTL  equ   0x6000              ; the plane's lines: left low, high, right low, high x 2
I_CAPA  equ   I_BASE + 1200 + 4   ; where it goes

        org   0xC000
i_go:   di
        ld    sp,0x9DFE
        ld    a,ICE_PAGE
        ld    (S_PAGE),a
        call  map_page
        ei
        ld    hl,ir_c
        ld    de,I_RAM
        ld    bc,ir_e - ir_c
        ldir
        ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        di
        ld    hl,i_evq
        ld    de,E_BUF + 2
        ld    bc,i_evq_e - i_evq
        ldir
        ld    a,0xC3              ; our own event handler
        ld    (bi_top),a
        ld    hl,i_ev
        ld    (bi_top + 1),hl
        ld    a,119
        ld    (E_BUF + 1),a
        ld    a,0x30
        ld    (bi_sh + 1),a
        ld    a,ICE_PAGE
        ld    (wf_pg),a
        ld    hl,i_fr
        ld    (wf_nc),hl
        ld    hl,i_stub
        ld    (wf_wc),hl
        ld    hl,i_out            ; (the stars' way out lies where the pictures go)
        ld    (w_out + 1),hl
        ei
        ld    hl,0x4000           ; all black already: clear what is used
        ld    de,0x2800
        call  i_zero
        ld    hl,I_PIC
        ld    de,ICE_COLS * ICE_ROWS
        call  i_zero
        ld    hl,I_CHG
        ld    de,0x370
        call  i_zero
        ld    hl,I_BASE
        ld    de,0x4000
        call  i_zero
        ; both ends of the stream
        xor   a
        ld    (i_wa),a
        ld    (i_ra),a
        ld    hl,0x4000
        ld    (i_wp),hl
        ld    (i_rp),hl
        ld    hl,0x0015           ; now the plane may be seen
        ld    (I_K1 + 3),hl
        ld    a,1
        ld    (I_RDY),a
        ld    hl,i_capz
        ld    de,I_CAP
        call  s_unz
        call  i_tabs
        ; the rise, as the recorder below made it (data/ice/rise.bin): a turn's picture takes longer to make than the original
        ; shows it, this gives the turn 80 frames; its last picture is made here too: the turn goes on from it
        ld    a,0xC6
        ld    (S_CFG),a
        call  bank_in
        ld    hl,i_risz
        ld    de,0x4000
        call  s_unz
        ld    a,10
        ld    (I_DONE),a
        ld    hl,0x4000 + ICE_RISN ; (what the recorder writes comes behind them)
        ld    (i_wp),hl
; ---- the pictures, ahead of their time
        ld    b,10
ia_1:   ld    a,b
        ld    (I_JOB),a
        cp    34                  ; from here on the rise's place is written again
        jr    c,ia_3
        cp    41
        jr    nc,ia_2
        ld    a,12                ; the first turn has begun
        jr    ia_w
ia_2:   jr    nz,ia_3
        ld    a,(I_TURN)          ; the last turn, 8 pictures on
        cp    1
        jr    nz,ia_2n
        ld    a,20
ia_w:   ld    c,a
        ld    a,(I_POS)
        cp    c
        jr    nc,ia_3
ia_2n:  halt
        ld    a,(I_JOB)
        ld    b,a
        jr    ia_1
ia_3:   ld    a,(I_JOB)
        cp    11
        jr    nz,ia_4
        ld    a,(i_wa)            ; the turn's stream begins
        ld    (I_LA),a
        ld    hl,(i_wp)
        ld    (I_LP),hl
ia_4:   ld    a,(I_JOB)
        ld    bc,45 << 8          ; B: the turn's step, C: the walls
        sub   41
        jr    nc,ia_5
        ld    a,(I_JOB)
        sub   11
        jr    nc,ia_6
        add   a,12                ; the rise: 1 - 11
        ld    c,a
        jr    ia_7
ia_5:   ld    c,a                 ; the sinking: 10 - 0
        ld    a,10
        sub   c
        ld    c,a
        jr    ia_7
ia_6:   add   a,16
        ld    b,a
        ld    c,11
ia_7:   push  bc
        ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        pop   bc
        push  bc
        ld    a,b
        call  i_turn
        pop   bc
        ld    a,c
        call  i_mark
        call  i_sum
        call  i_scan
        ld    a,(I_JOB)
        cp    10
        jr    nz,ia_8
        ld    hl,0x4000 + ICE_RISN ; (it is in the packed ones)
        ld    (i_wp),hl
ia_8:   ld    hl,I_DONE           ; one more is ready
        inc   (hl)
        ld    a,(I_JOB)
        inc   a
        ld    b,a
        cp    52
        jp    c,ia_1
i_end:  halt                      ; the field is empty: the cubes (cubes.asm)
        ld    hl,(G_T)
        ld    de,-17515
        add   hl,de
        jr    nc,i_end
        ld    hl,0xC000
        push  hl
        ld    a,78
        di
        ld    (S_PAGE),a
        jp    map_page

; HL: DE bytes 0 (a multiple of 8)
i_zero: ld    bc,0
iz_1:   DUP   8
        ld    (hl),c
        inc   hl
        EDUP
        ld    a,e
        sub   8
        ld    e,a
        jr    nc,$ + 3
        dec   d
        or    d
        jr    nz,iz_1
        ret

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
i_fr:   ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    (PAL),hl            ; (lines 0-5 come before the first event)
        ld    (PAL + 2),hl
        ld    (PAL + 4),hl
        ld    (PAL + 6),hl
        ld    a,(B_MODE)          ; and in mode 1: the plane's bytes are pen 5 in the kernel's mode 0
        and   0xFC
        or    1
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        ld    a,(I_PH)
        or    a
        jr    nz,if_1
        inc   a
        ld    (I_PH),a
        ld    hl,848 / 2 + 0x3000 ; the plane's rows
        jr    if_cr
if_1:   ld    hl,(G_T)
        dec   a
        jr    nz,if_2
        ld    de,-ICE_TF          ; does the plane fill the field?
        add   hl,de
        jr    nc,if_3
        ld    hl,(I_QT)           ; and is it drawn?
        ld    de,-ICE_TF - 1
        add   hl,de
        ret   nc
        ld    a,(I_QE)
        or    a
        ret   nz
        ld    a,2
        ld    (I_PH),a
        ld    hl,i_evl
        ld    de,E_BUF + 2
        ld    bc,i_evl_e - i_evl
        ldir
        ld    hl,960 / 2 + 0x3000
        call  if_cr
        jr    if_2                ; (the field's pens at once)
if_cr:  ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),h
        ld    bc,0xBC0D
        out   (c),c
        inc   b
        out   (c),l
        ret
if_3:   ld    de,ICE_TF - (15977 + 50) ; it has left lines 32-55 (they show again from line 232 on)
        add   hl,de
        ret   nc
        ld    a,I_K1 & 255
        ld    (E_BUF + 15),a
        ld    de,(15977 + 50) - (ICE_TF - 7) ; it is in the field alone
        add   hl,de
        ret   nc
        ld    a,118
        ld    (E_BUF + 7),a
        ret
if_2:   ld    hl,i_inks + 8       ; the letters' inks: pens 4 - 15
        ld    de,PAL + 8
        ld    bc,24
        ldir
        ld    a,(I_CLR)           ; until the field is all pen 0: pen 5 is it too
        cp    I_CLRN
        jr    nc,if_4
        ld    hl,(i_inks)
        ld    (PAL + 10),hl
if_4:   ld    a,(I_CPY)           ; the caption's inks: in, out
        cp    78
        ret   c
        ld    hl,(G_T)
        ld    de,-ICE_TO
        add   hl,de
        ld    a,(I_FAD)
        jr    c,if_5
        cp    16
        jr    nc,if_6
        inc   a
        jr    if_6
if_5:   or    a
        jr    z,if_6
        dec   a
if_6:   ld    (I_FAD),a
        srl   a
        ld    l,a
        add   a,a
        add   a,l
        add   a,a                 ; x 6
        ld    l,a
        ld    h,0
        ld    de,i_fade
        add   hl,de
        ld    de,I_K2 + 3
        ld    bc,6
        ldir
        ret

; ---- the frame's work after the music, interrupts on (from i_stub: this page is in)
i_work: ld    hl,I_BUSY
        ld    a,(hl)
        or    a
        ret   nz
        inc   (hl)
        call  iw_0
        xor   a
        ld    (I_BUSY),a
        ret
iw_0:   ld    a,(I_RDY)
        or    a
        ret   z
        ld    a,(I_PH)
        cp    2
        jr    z,iw_1
        ld    hl,(G_T)
        ld    de,-ICE_TQ
        add   hl,de
        ret   nc
        ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        jp    i_plane
iw_1:   ld    a,(I_CLR)
        cp    I_CLRN
        jp    c,i_clr
        ld    a,(I_CPY)
        cp    78
        jp    c,i_cpy
; a picture, if it is time
        ld    hl,(G_T)
        ld    de,(I_NXT)
        or    a
        sbc   hl,de
        ret   c
        ld    a,(I_NEW)           ; pictures shown so far (mod 256), ready so far: during the turns that come again, all are
        ld    hl,I_DONE
        cp    (hl)
        jr    c,iw_2
        ld    hl,I_LATE           ; not ready
        inc   (hl)
        ret
iw_2:   call  i_play
        ld    hl,I_POS
        inc   (hl)
        ld    a,(hl)
        cp    41
        jr    nz,iw_3
        ld    a,(I_TURN)          ; the turn's end: once more?
        dec   a
        jr    z,iw_3
        ld    (I_TURN),a
        ld    (hl),11
        ld    a,(I_LA)
        ld    (i_ra),a
        ld    hl,(I_LP)
        ld    (i_rp),hl
iw_3:   ld    a,(I_POS)
        ld    (I_NEW),a
        ld    hl,(I_DUR)          ; until the next one
        ld    a,(hl)
        inc   a
        ret   z                   ; (255: that was the last)
        dec   a
        jr    nz,iw_5
        inc   hl                  ; 0, so many of one frame each
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    bc,(I_ONES)
        ld    a,b
        or    c
        jr    nz,iw_4
        ld    b,d
        ld    c,e
iw_4:   dec   bc
        ld    (I_ONES),bc
        ld    a,b
        or    c
        ld    a,1
        jr    nz,iw_6
iw_5:   inc   hl
        ld    (I_DUR),hl
iw_6:   ld    hl,(I_NXT)
        ld    e,a
        ld    d,0
        add   hl,de
        ld    (I_NXT),hl
        ret

; the field's bytes to 0: 10 x 120 bytes of each of the 8 lines, two steps a call
I_CLRN  equ   10
i_clr:  ld    b,a
        ld    a,120
        ld    hl,I_BASE
        ld    de,120
        inc   b
        jr    il_2
il_1:   add   hl,de
il_2:   djnz  il_1
        ld    b,8
        xor   a
il_3:   push  hl
        ld    c,15
il_4:   DUP   8
        ld    (hl),a
        inc   hl
        EDUP
        dec   c
        jp    nz,il_4
        pop   hl
        ld    de,0x800
        add   hl,de
        djnz  il_3
        ld    hl,I_CLR
        inc   (hl)
        ld    a,(hl)
        bit   0,a
        jr    nz,i_clr            ; two steps a frame
        ret

; the caption's lines, 13 a frame
i_cpy:  ld    a,0xC0
        ld    (S_CFG),a
        call  bank_in
        ld    b,13
ip_l:   push  bc
        ld    a,(I_CPY)
        ld    l,a                 ; x 71
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,de               ; 9
        add   hl,hl
        add   hl,hl
        add   hl,hl               ; 72
        or    a
        sbc   hl,de
        ld    de,I_CAP
        add   hl,de
        push  hl
        ld    a,(I_CPY)
        ld    c,a
        and   0xF8                ; the char row x 80
        ld    l,a
        ld    h,0
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        ld    de,I_CAPA
        add   hl,de
        ld    a,c
        and   7
        add   a,a
        add   a,a
        add   a,a
        add   a,h
        ld    h,a
        push  hl                  ; the plane's bytes left and right of it
        xor   a
        DUP   4
        dec   hl
        ld    (hl),a
        EDUP
        ld    de,ICE_CAPW + 4
        add   hl,de
        assert ICE_CAPW = 71
        DUP   5
        ld    (hl),a
        inc   hl
        EDUP
        pop   de
        pop   hl
        ld    bc,ICE_CAPW
        ldir
        ld    hl,I_CPY
        inc   (hl)
        pop   bc
        djnz  ip_l
        ret

        include "iceplane.inc"
        include "icecalc.inc"
        include "icerec.inc"
        include "ice_s.inc"
i_qdat: incbin "ice_q.bin"
i_capz: incbin "ice_c.bin"
i_risz: incbin "ice_u.bin"
; the events: 2, kind, 0, 0, 0, the next one's line .. 0: line 255's
i_evq:  defb  2,I_K0 & 255,0,0,0, 30
        defb  2,I_K1 & 255,0,0,0, 231
        defb  2,I_K0 & 255,0,0,0, 255, 0
i_evq_e:
i_evl:  defb  2,I_K0 & 255,0,0,0, 22
        defb  2,I_K2 & 255,0,0,0, 103
        defb  2,I_K0 & 255,0,0,0, 118
        defb  2,I_K3 & 255,0,0,0, 235
        defb  2,I_K4 & 255,0,0,0, 255, 0
i_evl_e:

ir_c:   disp  I_RAM
; a raster event: HL behind its type
i_ev:   ld    a,(hl)
        inc   hl
        inc   hl
        inc   hl
        inc   hl
        push  hl
        push  de
        ld    l,a
        ld    h,I_RAM >> 8
        ld    a,(B_ROM)
        or    (hl)
        ld    (B_MODE),a
        inc   l
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        ld    e,(hl)              ; pen 0 is the border's too, as on the Amiga: the field goes on there
        inc   l
        ld    d,(hl)
        dec   l
        ld    (ASIC_BORDER),de
        ld    b,2                 ; the inks change where no line is shown: 9 NOPs more
        djnz  $
        ld    de,PAL
        DUP   8
        ldi
        EDUP
        ld    a,(hl)
        or    a
        jr    z,ie_x
        ld    b,12                ; pens 4 - 15 the field's
        ld    hl,(I_K3 + 1)
        ex    de,hl
ie_e:   ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        djnz  ie_e
ie_x:   pop   de
        pop   hl
        jp    bi_out
i_stub: xor   a                   ; the music is made: from here on the next frame may interrupt this one, if it takes longer
        ld    (W_MB),a
        ld    a,ICE_PAGE
        call  map_page
        jp    i_work
i_out:  ld    sp,(G_ISP)          ; the frame interrupt's end
        pop   af
        ei
        ret
; mode, pens 0 - 3, all the others too?
I_K0:   defb  0x81
        defw  0,0,0,0
        defb  0
I_K1:   defb  0x81
        defw  0,0,0,0
        defb  0
I_K2:   defb  0x81
        defw  0,0,0,0
        defb  0
I_K3:   defb  0x80
        defw  0x0015,0x0226 & 15 | 0x20 | 0x200,0x0337 & 15 | 0x30 | 0x300,0x0448 & 15 | 0x40 | 0x400
        defb  0
I_K4:   defb  0x80
        defw  0x0015,0x0015,0x0015,0x0015
        defb  1
I_RDY:  defb  0                   ; the memory is ready
I_PH:   defb  0                   ; 0: the start, 1: the plane, 2: the letters
I_BUSY: defb  0
I_CLR:  defb  0
I_CPY:  defb  0
I_FAD:  defb  0
I_JOB:  defb  0
I_DONE: defb  0                   ; so many pictures are ready
I_POS:  defb  0                   ; the next one to show
I_NEW:  defb  0
I_LATE: defb  0
I_TURN: defb  ICE_TURNS
I_LA:   defb  0
I_LP:   defw  0
I_NXT:  defw  ICE_TL
I_DUR:  defw  i_dur
I_ONES: defw  0
I_QP:   defw  i_qdat              ; the plane: its next frame's data, which one that is, the last one's lines
I_QT:   defw  ICE_TQ
I_QN:   defb  0
I_QY:   defb  255,0,255,0
I_QL:   defb  0                   ; the lines that are still to do: from, the end (0: none)
I_QE:   defb  0
I_QIX:  defb  0
        assert $ <= I_RAM + 0x100
        ent
ir_e:
        display "ice.asm: ",/D,$ - 0xC000," bytes"
