; show.inc - the picture stream of tools/hwshow.py (its format there): one
; record a frame.  show_init once (the first pictures, before the music);
; then every frame show_head below the picture (inks, screen, sprites: seen
; in the next picture) and show_runs after the music (the bytes that change:
; hidden screens, and small ones on the visible screen ahead of the beam).
; Screens 0xC000, 0x4000, 0x0000 - the last under the kernel's ROM, where
; writes reach the RAM.  Runs whose ASIC page is in reach sprite RAM.
; The packed pictures go through the second 64K (show_more).
        include "show_n.inc"
S_LEFT  equ   V + 3               ; frames to go
S_PTR   equ   V + 5
S_PAGE  equ   V + 7               ; the cart page
S_NEXT  equ   V + 8               ; the page table: next
S_FLAG  equ   V + 10
S_MODE  equ   V + 11              ; the Gate Array's mode byte

show_init:
        ld    a,GA_MODE1_LOUP - 1
        ld    (S_MODE),a
        ld    hl,TEXT_X           ; the alert's sprites: placed, off
        ld    ix,ASIC_SPR
        ld    b,TEXT_N
si_1:   ld    (ix + 0),l
        ld    (ix + 1),h
        ld    (ix + 2),TEXT_Y
        ld    (ix + 3),0
        ld    de,32
        add   hl,de
        ld    e,8
        add   ix,de
        djnz  si_1
        ld    hl,show_pages
        ld    (S_NEXT),hl
        call  sr_page
        ld    hl,SHOW_PRE + SHOW_N
        ld    (S_LEFT),hl
        ld    b,SHOW_PRE
si_2:   push  bc
        call  show_head
        call  show_runs
        pop   bc
        djnz  si_2
        ret

show_head:
        ld    hl,(S_LEFT)
        ld    a,h
        or    l
        ld    (S_FLAG),a          ; 0 at the end: no runs either
        ret   z
        dec   hl
        ld    (S_LEFT),hl
        ld    a,(S_PAGE)
        call  map_page
        ld    hl,(S_PTR)
        ld    a,(hl)
        inc   hl
        ld    (S_FLAG),a
        rrca
        jr    nc,sh_1
        ld    de,ASIC_PAL         ; 16 inks, border, 15 sprite inks
        ld    bc,64
        ldir
sh_1:   rrca
        jr    nc,sh_2
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        ld    d,(hl)
        inc   hl
        out   (c),d
sh_2:   rrca
        jr    nc,sh_3
        ld    a,(hl)
        inc   hl
        ld    ix,ASIC_SPR + 4
        ld    de,8
        ld    b,TEXT_N
sh_s:   ld    (ix + 0),a
        add   ix,de
        djnz  sh_s
sh_3:   ld    a,(S_FLAG)
        and   0x20
        jr    z,sh_4
        ld    a,(hl)
        inc   hl
        ld    (S_MODE),a
        ld    bc,GA_PORT
        out   (c),a
sh_4:   ld    (S_PTR),hl
        ret

show_runs:
        ld    a,(S_FLAG)
        and   0xD8
        ret   z
        ld    a,(S_PAGE)
        call  map_page
        ld    hl,(S_PTR)
        ld    a,(S_FLAG)
        and   8
        call  nz,runs
        ld    a,(S_FLAG)
        and   0x10
        jr    z,sr_1
        ld    a,RMR2_P0           ; RAM at 0x4000
        call  rm_set
        call  runs
        ld    a,RMR2_P0_ASIC
        call  rm_set
sr_1:   ld    a,(S_FLAG)
        and   0x40
        call  nz,show_more
        ld    (S_PTR),hl
        ld    a,(S_FLAG)
        rlca
        ret   nc
sr_page:
        ld    hl,(S_NEXT)
        ld    a,(hl)
        inc   hl
        ld    (S_NEXT),hl
        ld    (S_PAGE),a
        ld    hl,0xC000
        ld    (S_PTR),hl
        ret
show_pages:
        SHOW_PAGES

; ---- the record's last field: lists drawn from a bank, jobs for the unpacker,
; its share of this frame
show_more:
        ld    c,(hl)
        inc   hl
        bit   0,c
        jr    z,sx_2
        push  bc
        ld    b,(hl)              ; how many lists
        inc   hl
        ld    a,(hl)              ; the bank at 0x4000, or 0xC1: bank 7 at 0xC000,
        inc   hl                  ; for the screen at 0x4000
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        ex    de,hl
        call  cfg_set
        ld    a,RMR2_P0
        call  rm_set
        ld    a,(S_MODE)
        bit   7,h
        jr    z,sx_1
        or    8                   ; the upper ROM off
        call  cfg_set
sx_1:   push  bc
        call  runs
        pop   bc
        djnz  sx_1
        ld    a,(S_MODE)
        call  cfg_set
        call  bank_out
        pop   hl
        pop   bc
sx_2:   bit   1,c
        call  nz,up_start
        bit   3,c                 ; the music's first pattern, over the last
        jr    z,sx_3              ; pictures
        push  hl
        ld    hl,order
        call  up_start
        pop   hl
sx_3:   bit   4,c
        jr    z,sx_4
        push  hl
        push  bc
        ld    hl,order + 5
        call  mn_1
        pop   bc
        pop   hl
sx_4:   bit   2,c
        ret   z
        ld    a,(hl)
        inc   hl
        push  hl
        or    a
        jr    z,sx_a
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    b,h
        ld    c,l
        call  up_n
        pop   hl
        ret
sx_a:   call  up_all
        pop   hl
        ret

; ---- runs at HL: into the chains so that they end on a page boundary
; (37 NOPs + 5 a byte; 42 + 4 a byte for one value repeated)
        align 256
runs:   ld    a,(hl)
        inc   hl
        or    a
        ret   z
        ld    c,a
        ld    a,(hl)              ; its distance from the last one's end, + 1
        inc   hl
        sub   1
        jr    c,run_a
        add   a,e
        ld    e,a
        jr    nc,run_1
        inc   d
run_1:  ld    a,c
        add   a,a
        jr    c,run_f
        neg
        ld    ixl,a
        ld    ixh,runs >> 8
        jp    (ix)
run_a:  ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        jr    run_1
run_f:  neg                       ; (the 0x80 is gone)
        ld    ixl,a
        ld    ixh,(runs >> 8) + 1
        ld    a,(hl)
        inc   hl
        jp    (ix)
        assert $ <= runs + 96
        ds    runs + 96 - $,0
        rept  80
        ldi
        endr
        jp    runs
        ds    runs + 256 + 96 - $,0
        rept  80
        ld    (de),a
        inc   de
        endr
        jp    runs
