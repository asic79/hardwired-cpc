; bobs.asm - the shade bobs and their text (tools/hwbobs.py: the tables, the
; displays, the script).  An overlay: the box's script (hwzoom.py) copies it to
; BOB_OVL, its end jumps there; the kernel's addresses as in zoom.asm.
;
; Lines 0-3 and 217 on are mode 1 (the white rules, the text), 4-216 mode 0,
; the blue of their border too: b_int changes mode and inks there, and slides
; the picture down with the split screen.  0xC000 is read under the upper ROM:
; B_ROM = 8 takes that out, also for the interrupt.
        include "kern.inc"
        include "zoom_n.inc"
        include "bobs_n.inc"
E_BUF   equ   0x9B00              ; this display's 32 bytes
LOWP     equ   0x4000              ; rows 25-31
PAL     equ   ASIC_PAL

        org   BOB_OVL
        jp    bob
        jp    b_int
bd_r:   ld    hl,B_N              ; (the discs' code comes back here: tools/hwbobs.py)
        dec   (hl)
        jp    nz,bd_1
        jp    bd_e
        assert $ == BOB_OVL + 16
        incbin "bobs_c.bin"
B_PTR:  defw  BT_SCR
B_EV:   defw  E_BUF + 2
B_FLAG: defb  0
B_ROM:  defb  0
B_MODE: defb  0x81
B_F:    defw  0x14,0x14,0x14,0x14 ; the field's inks 0-3
B_N:    defb  0                   ; discs to go in this frame
B_Q:    defb  1                   ; in this group
B_G:    defs  4                   ; the group's start; the round's record:
B_GF:   defs  4                   ; a group's step
B_K:    defs  4                   ; a disc's
B_A0:   defs  5                   ; added to a group's start, its discs: these in turns
B_A1:   defs  5
B_V:    defs  4                   ; where the four are

; ---- the box is over.  This frame: what the next picture needs, the field any
; colour as long as it is blue
bob:    pop   hl
        ld    hl,PAL              ; inks 0-3: the text's
        ld    de,b_txt
        ex    de,hl
        ld    bc,8
        ldir
        ex    de,hl
        ld    b,12
bo_1:   ld    (hl),0x14
        inc   hl
        ld    (hl),0
        inc   hl
        djnz  bo_1
        ld    de,0x061C           ; 28 rows for now: the others are not clear yet
        call  crtc
        ld    de,0x0C00 + (BOB_HID >> 10)
        call  crtc
        ld    de,0x0D00
        call  crtc
        ld    hl,b_first
        ld    de,E_BUF
        ld    bc,32
        ldir
        call  b_top
        ld    a,1                 ; from here on b_int, in the next lines already
        ld    (ASIC_PRI),a
        ld    (C_ON),a
        ld    a,RMR2_P0
        ld    (R_CUR),a
        call  rm_set
        ei
        ld    hl,BOB_HID          ; the hidden screen's first lines, its rule
        call  b_head
        ld    hl,b_r27            ; the rule's row
        call  b_clr
        ld    hl,LOWP + 160 + 0x800
        call  b_rule
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        call  rm_set
        call  mus_build
        call  up_step
        call  next_f
        call  b_wait              ; the tables: a frame of their own
        ld    a,BT_PAGE
        call  map_page
        ld    hl,BT_TAB
        ld    de,B_INC
        ld    bc,0x500
        ldir
        call  mus_build
        call  up_step
        call  next_f
        call  b_wait
        ld    a,BT_PAGE
        call  map_page
        ld    hl,BT_TAB + 0x500
        ld    de,B_INC + 0x500
        ld    bc,0x600
        ldir
        call  mus_build
        call  up_step
        ld    a,RMR2_P0           ; and the other screen's rule
        ld    (R_CUR),a
        call  rm_set
        ld    hl,BOB_HID ^ 0xC000
        call  b_head
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        call  rm_set
        call  next_f
        call  b_wait
        call  mus_build
        call  up_step
        ld    a,RMR2_P0
        ld    (R_CUR),a
        call  rm_set
        ld    hl,b_r31            ; the text's four
        call  b_clr
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        call  rm_set
        ld    de,0x0620
        call  crtc
        ld    hl,(B_PTR)          ; (the script's first three records are empty)
        inc   hl
        inc   hl
        inc   hl
        ld    (B_PTR),hl
        call  next_f

bframe: call  b_wait
        call  b_step
        call  mus_build
        call  up_step
        call  b_work
        call  next_f
        jr    bframe

b_wait: halt
        ld    a,(B_FLAG)
        or    a
        jr    z,b_wait
        xor   a
        ld    (B_FLAG),a
        jp    mus_go

b_head: ld    b,3                 ; HL = screen: lines 0-2 black, 3 white
bh_1:   push  bc
        push  hl
        xor   a
        call  b_line
        pop   hl
        ld    bc,0x800
        add   hl,bc
        pop   bc
        djnz  bh_1
b_rule: ld    a,0xFF
b_line: ld    b,80
bh_2:   ld    (hl),a
        inc   hl
        djnz  bh_2
        ret

; ---- the script: the display, the round, now; the rest is b_work's
b_step: ld    a,BT_PAGE
        call  map_page
        ld    hl,(B_PTR)
        ld    a,(hl)
        cp    0xFF
        jr    nz,bs_1
        ld    a,SPL_PAGE          ; the end: the next part takes over
        call  map_page
        ld    hl,0xC000
        ld    de,SPL_ORG
        ld    bc,SPL_N
        ldir
        jp    SPL_ORG + SPL_GO
bs_1:   inc   hl
        ld    (B_REC),a
        bit   5,a
        jr    z,bs_2
        ld    a,(hl)
        inc   hl
        push  hl
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    de,BT_DISP
        add   hl,de
        ld    de,E_BUF
        ld    bc,32
        ldir
        call  b_top
        pop   hl
bs_2:   ld    a,(B_REC)
        rlca
        jr    nc,bs_3
        ld    de,B_G
        ld    bc,22
        ldir
        ld    de,B_F
        ld    bc,8
        ldir
        ld    de,PAL + 8
        ld    bc,24
        ldir
        ld    a,1
        ld    (B_Q),a
bs_3:   ld    (B_PTR),hl
        ret
b_top:  ld    a,(E_BUF)           ; the screen, the first split line
        ld    e,a
        ld    d,12
        call  crtc
        ld    a,(E_BUF + 1)
        ld    (ASIC_SPLT),a
        ret
B_REC:  defb  0
b_txt:  defw  0,0x0777,0x0AAA,0x0FFF
b_first:
        defb  BOB_HID >> 10,199,2,0,0,0,0,214,4,216,0x10,80,0,255,0,0,0,0,0,1
        ds    12,0
        macro ROWS_END r, n       ; b_clr's list for row r and the n - 1 above it
        defb  8
x       = LOWP + (r - 25) * 80 + 80
        rept  8
        defw  x
        defb  5 * n
x       = x + 0x800
        endr
        endm
b_r27:  ROWS_END 27, 1
b_r31:  ROWS_END 31, 4

b_work: ld    a,BT_PAGE
        call  map_page
        ld    a,RMR2_P0
        ld    (R_CUR),a
        call  rm_set
        ld    hl,(B_PTR)
        ld    a,(B_REC)
        bit   4,a
        call  nz,b_text
        ld    a,(B_REC)
        bit   6,a
        call  nz,b_clr
        ld    (B_PTR),hl
        ld    a,(B_REC)
        and   15
        call  nz,b_discs
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a
        jp    rm_set

b_text: ld    a,(hl)              ; how many
        inc   hl
bt_1:   push  af
        ld    b,(hl)              ; line, x, bytes
        inc   hl
        ld    a,(hl)
        inc   hl
        ld    (bt_x + 1),a
        ld    a,(hl)
        inc   hl
        ld    c,8
bt_2:   push  bc
        push  af
        ex    de,hl
        ld    l,b
        ld    h,B_LLO >> 8
        ld    c,(hl)
        inc   h
        ld    h,(hl)
        ld    l,c
bt_x:   ld    bc,0                ; (C = x)
        ld    b,0
        add   hl,bc
        or    a
        jp    m,bt_4
        ex    de,hl
        ld    c,a
        ldir
bt_3:   pop   af
        pop   bc
        inc   b
        dec   c
        jr    nz,bt_2
        pop   af
        dec   a
        jr    nz,bt_1
        ret
bt_4:   and   0x7F
        ld    b,a
bt_5:   ld    (hl),0
        inc   hl
        djnz  bt_5
        ex    de,hl
        jr    bt_3

; cleared from the end down, 16 bytes at a time (not with the stack: 0x0000 and
; 0xC000 are under ROMs, so an interrupt would not find its way back)
b_clr:  ld    a,(hl)
        inc   hl
bc_1:   ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        ex    de,hl
        ex    af,af'
        xor   a
bc_2:   dec   hl
        rept  15
        ld    (hl),a
        dec   l
        endr
        ld    (hl),a
        djnz  bc_2
        ex    af,af'
        ex    de,hl
        dec   a
        jr    nz,bc_1
        ret

; ---- A discs
b_discs:
        ld    (B_N),a
        ld    a,8
        call  b_rom
        exx
        ld    bc,(B_V)
        ld    de,(B_V + 2)
        exx
bd_1:   ld    hl,B_Q
        dec   (hl)
        jp    z,bd_g
bd_2:   exx
        ld    a,c
bd_k0:  add   a,0
        ld    c,a
        ld    a,b
bd_k1:  add   a,0
        ld    b,a
        ld    a,e
bd_k2:  add   a,0
        ld    e,a
        ld    a,d
bd_k3:  add   a,0
        ld    d,a
        ld    h,B_YT >> 8
        ld    l,b
        ld    a,(hl)
        ld    l,c
        add   a,(hl)
        add   a,18 - 13
        ex    af,af'
        dec   h
        ld    l,d
        ld    a,(hl)
        ld    l,e
        add   a,(hl)              ; x, 9 bits
        exx
        ld    c,a
        rra
        srl   a
        ld    e,a                 ; its byte
        ld    a,c
        and   3
        ld    c,a                 ; the shape
        ex    af,af'
        ld    l,a                 ; the line
        ld    h,B_COL >> 8        ; over a page's end?
        ld    a,(hl)
        sub   e
        dec   a
        cp    8
        jr    c,bd_s
        cp    240
        jr    c,bd_3
        cp    248
        jr    nc,bd_3
bd_s:   ld    a,c
        rrca
        and   1
        add   a,4
        ld    c,a
bd_3:   ld    a,l
        cp    170
        jp    nc,bd_low
        ld    a,c
        add   a,a
        add   a,B_SHT & 255
        ld    (bd_4 + 2),a
        ld    h,B_LLO >> 8
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        add   a,e
        ld    l,a
        jr    nc,bd_4
        inc   h
bd_4:   ld    bc,(B_SHT)          ; (a "4" further: ED 4B)
        push  bc
        ret                       ; the disc; it comes back to
bd_e:   exx
        ld    (B_V),bc
        ld    (B_V + 2),de
        exx
        xor   a
; ---- the upper ROM in (A = 0) or out (8; spl.asm: 0x0C, both).  Never with the
; interrupts off: one that comes 20 NOPs late sets the scroll a line too late.
; If b_int has changed the mode meanwhile: once more
b_rom:  ld    (B_ROM),a
        ld    b,GA_PORT >> 8
br_1:   ld    a,(B_MODE)
        and   0xF3
        ld    c,a
        ld    a,(B_ROM)
        or    c
        ld    c,a
        out   (c),c
        ld    a,(B_MODE)
        xor   c
        and   3
        jr    nz,br_1
        ret

bd_g:   ld    de,B_G              ; the next group: its start, the discs' first place
        ld    hl,B_GF
        ld    b,4
bg_1:   ld    a,(de)
        add   a,(hl)
        ld    (de),a
        inc   hl
        inc   de
        djnz  bg_1
        ld    a,(B_K)
        ld    (bd_k0 + 1),a
        ld    a,(B_K + 1)
        ld    (bd_k1 + 1),a
        ld    a,(B_K + 2)
        ld    (bd_k2 + 1),a
        ld    a,(B_K + 3)
        ld    (bd_k3 + 1),a
        ld    hl,(B_G)            ; + what this group adds
        ld    de,(B_G + 2)
        ld    a,(B_A0)
        add   a,l
        ld    (B_V),a
        ld    a,(B_A0 + 1)
        add   a,h
        ld    (B_V + 1),a
        ld    a,(B_A0 + 2)
        add   a,e
        ld    (B_V + 2),a
        ld    a,(B_A0 + 3)
        add   a,d
        ld    (B_V + 3),a
        ld    a,(B_A0 + 4)
        ld    (B_Q),a
        ld    hl,B_A0             ; the other's turn next
        ld    de,B_A1
        ld    b,5
bg_2:   ld    c,(hl)
        ld    a,(de)
        ld    (hl),a
        ld    a,c
        ld    (de),a
        inc   hl
        inc   de
        djnz  bg_2
        exx
        ld    bc,(B_V)
        ld    de,(B_V + 2)
        exx
        jp    bd_2

; ---- a disc over line 199: in two or three parts, each ended by a RET put in
; its code before the step to the line that is somewhere else.  L = line,
; E = byte, C = shape
bd_low: ld    a,l
        ld    (bl_y + 1),a
        ld    a,e
        ld    (bl_x + 1),a
        ld    a,c                 ; its rows' table: 128 bytes a shape
        rrca
        ld    h,a
        and   0x80
        ld    l,a
        ld    a,h
        and   0x7F
        add   a,B_ROWS >> 8
        ld    h,a
        ld    (bl_t + 1),hl
        ld    a,(bl_y + 1)
        ld    c,a
        ld    a,200
        sub   c                   ; how many rows are above line 200
        ld    b,0                 ; from row B
bl_1:   cp    31                  ; to row A
        jr    nc,bl_last
        ld    c,a
        push  bc
        call  bl_row              ; row A's code - 10: the step to it
        ld    hl,-10
        add   hl,de
        ld    (hl),0xC9
        pop   bc
        push  bc
        push  hl
        ld    a,b
        call  bl_go
        pop   hl
        ld    (hl),0x01
        pop   bc
        ld    b,c
        ld    a,c
        add   a,8
        jr    bl_1
bl_last:
        ld    a,b
bl_go:  ld    c,a                 ; rows from A on
        call  bl_row
        inc   hl
        push  de                  ; the code
        ld    a,(hl)              ; the first byte
        inc   hl
        ld    d,(hl)              ; the table
bl_x:   add   a,0
        ld    e,a
bl_y:   ld    a,0
        add   a,c
        ld    l,a
        ld    h,B_LLO >> 8
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        add   a,e
        ld    l,a
        ret   nc
        inc   h
        ret
bl_row: ld    l,a                 ; row A: DE = its code, HL at that word's end
        ld    h,0
        add   hl,hl
        add   hl,hl
bl_t:   ld    de,0
        add   hl,de
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ret

; ==== the raster interrupt, three lines above the event's: AF is saved.  As in
; credits.inc: the split before the next line's display ends; at the end of the
; line after that the scroll, and what a rule's line hides: ink 3, the border.
b_int:  push  bc
        push  hl
        ld    bc,GA_PORT + RMR2_P0_ASIC
        out   (c),c
        ld    hl,(B_EV)
        ld    a,(hl)
        inc   hl
        or    a
        jr    z,bi_fr
        ld    c,a
        cp    2
        jr    z,bi_top
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SPLT),a
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSA),a
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSA + 1),a
        bit   2,c
        jp    nz,bi_bot
        ld    b,12
        djnz  $
        ld    a,(hl)
        inc   hl
        ld    (ASIC_SSCR),a
bi_out: ld    a,(hl)
        inc   hl
        ld    (ASIC_PRI),a
        ld    (B_EV),hl
        ld    bc,GA_PORT
        ld    a,(R_CUR)
        out   (c),a
        pop   hl
        pop   bc
        pop   af
        ei
        ret
bi_fr:  ld    a,(E_BUF + 1)       ; line 255 (b_step may change it yet)
        ld    (ASIC_SPLT),a
bi_sh:  ld    a,LOWP >> 10        ; (spl.asm changes this, the mode, the way out)
        ld    (ASIC_SSA),a
        xor   a
        ld    (ASIC_SSA + 1),a
        ld    (ASIC_SSCR),a
        inc   a
        ld    (B_FLAG),a
        ld    (ASIC_PRI),a
        ld    hl,E_BUF + 2
        ld    (B_EV),hl
bi_hk:  jp    bi_q
bi_q:   ld    bc,GA_PORT
        ld    a,(R_CUR)
        out   (c),a
        pop   hl
        pop   bc
        pop   af
        ei
        ret

bi_top: inc   hl                  ; the field starts after this line, the rule
        inc   hl
        inc   hl
        inc   hl
        push  hl
        ld    b,TOP_DLY
        djnz  $
        ld    a,(B_ROM)
bi_md:  or    0x80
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
bi_bo:  ld    hl,0x0014           ; (twist.asm fades it)
        ld    (ASIC_BORDER),hl
        pop   hl
        jr    bi_out

bi_bot: ld    a,(hl)
        inc   hl
        push  hl
        push  af
        ld    b,BOT_DLY
        djnz  $
        ld    a,(B_ROM)
        or    0x81
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        ld    c,a
        out   (c),c
        pop   bc
        ld    hl,0x0FFF
        ld    (PAL + 6),hl
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    a,b
        ld    (ASIC_SSCR),a
        ld    b,2                 ; the rule's line has begun: the rest
        djnz  $
        ld    (PAL),hl
bi_t1:  ld    hl,0x0777
        ld    (PAL + 2),hl
bi_t2:  ld    hl,0x0AAA
        ld    (PAL + 4),hl
        pop   hl
        jp    bi_out
; counted from line 217's ink 0, seen on konCePCja at character 20: the mode is
; set at character 7 / 35 (it counts from the sync at 46), ink 3 at 47, the border at 55
TOP_DLY equ   1
BOT_DLY equ   1

; ---- the picture 4 characters to the right (DE = 0x432A, B = 8) or back to the left (0x3B2E, B = 7); once, in a
; black field, interrupts off, before the frame's sync (line 272), or a frame is lost.  R2 alone would make one line 60 or 68 characters from sync to sync: an OSSC loses the
; picture then (seen on hardware).  So the line that is longer or shorter is made with R0 behind its sync, and R2
; is changed in the next: from sync to sync it is 64 always.  The frame's sync tells where in a line we are
hs_mv:  push  bc
        ld    b,0xF5
hm_1:   in    a,(c)
        rra
        jr    c,hm_1
hm_2:   in    a,(c)
        rra
        jr    nc,hm_2             ; within 8 characters
        pop   bc
        djnz  $
        ld    bc,0xBC00
        out   (c),c
        inc   b
        out   (c),d               ; character 50-58 / 46-54: behind the sync's start, before the line's end
        ld    b,5
        djnz  $
        ld    b,0xBD
        ld    a,63                ; the next line
        out   (c),a
        ld    bc,0xBC02
        out   (c),c
        inc   b
        out   (c),e
        ret

        assert $ <= 0xBC00        ; (the stars' RAM code and others)
        assert $ <= BOB_OVL + BOB_N
        display "bobs.asm: ",/D,$ - BOB_OVL," of ",/D,BOB_N," bytes"
