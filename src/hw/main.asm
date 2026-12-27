; main.asm - Hardwired for the CPC Plus / GX4000 with 128 KB: the kernel, cart
; page 0 of each 512K block (so the CPU always finds it at 0x0000).
; In this page: the soundtrack, the cinematic intro, every 50 Hz frame of it, in
; mode 0 with the Amiga's own 16 colours, the credits (credits.inc) and the
; zooming logos + the wire box (zoom.asm) and the shade bobs (bobs.asm), overlays.
; Build: ./build_hw.sh
;
; RAM   0x0000, 0x4000, 0xC000  three screens    0x8000-0xAFFF music
;       banks 0xC4, 0xC5: the patterns' records, unpacked (unpack.inc);
;       in the intro all four hold its packed pictures
; A frame starts at line 223, below the picture: inks and screen, the music,
; then what the coming pictures need.
        include "plus.inc"

STACK   equ   0xBFF0
V       equ   0x8B00
FRAME   equ   V + 0

L_FRAME equ   223
OVL_INT equ   0x9C03              ; where a later part has its interrupt (bobs.asm)
INTRO_PAGE equ 13                 ; the intro's sound, 7 pages

        org   0x0000
        di
        im    1
        ld    sp,STACK
        jp    start
        ds    0x38 - $, 0
        push  af                  ; the raster interrupt: the credits' events,
        ld    a,(C_ON)            ; or it only wakes a HALT
        or    a
        jp    m,cr_int
        jp    nz,OVL_INT          ; a later part's
        pop   af
        ei
        ret

start:  call  crtc_init
        ld    bc,GA_PORT
        ld    a,GA_MODE1_LOUP - 1 ; mode 0, both ROMs readable: writes reach the RAM
        out   (c),a
        call  asic_unlock
        ld    a,RMR2_P0
        call  rm_set
        ld    hl,0                ; clear the RAM below the stack's end
        ld    bc,STACK - 16
        call  clear
        ld    hl,0xC000
        ld    bc,0x4000
        call  clear
        ld    a,RMR2_P0_ASIC
        call  rm_set
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    hl,ASIC_SPR + 4     ; sprites off
        ld    b,16
        ld    de,8
st_s:   ld    (hl),0
        add   hl,de
        djnz  st_s
        xor   a
        ld    (ASIC_SPLT),a
        ld    (ASIC_SSCR),a
        ld    (ASIC_IVR),a
        ld    (ASIC_DCSR),a
        ld    (ASIC_DMA0 + 2),a
        ld    (ASIC_DMA0 + 6),a
        ld    (ASIC_DMA0 + 10),a
        ld    hl,ASIC_PAL         ; black until the first record
        ld    b,64
st_k:   ld    (hl),0
        inc   hl
        djnz  st_k
        ifndef START_ORD
        ld    e,150               ; 3 seconds of black: a scaler (OSSC) has the picture before the demo starts
st_w1:  ld    bc,2852             ; a frame, 7 NOPs a turn
st_w2:  dec   bc
        ld    a,b
        or    c
        jr    nz,st_w2
        dec   e
        jr    nz,st_w1
        call  show_init
        endif
        call  mus_init
        ld    a,L_FRAME           ; an interrupt from before may be waiting: it
        ld    (ASIC_PRI),a        ; must not start the first frame
        ei
        halt
        di

; ==== a frame
frame:  ld    a,L_FRAME
        ld    (ASIC_PRI),a
        ei
        halt
        di
        call  mus_go              ; first of all: at the same line in every frame (show_head's time varies)
        call  show_head
        call  mus_build
        call  show_runs
        ld    hl,(I_LEFT)         ; after the intro: the next pattern
        ld    a,h
        or    l
        call  z,up_step
        ld    hl,(FRAME)
        inc   hl
        ld    (FRAME),hl
        ifndef NO_CRED
        ld    hl,(I_LEFT)         ; the intro's last: the credits
        ld    a,h
        or    l
        jp    z,cred_start
        endif
        jr    frame

clear:  ld    (hl),0
        inc   hl
        dec   bc
        ld    a,b
        or    c
        jr    nz,clear
        ret

; ---- cart page A (0-95) at 0xC000: the PicoGX's block by a read of bank 0
; at 0x3FFF / FE / FD, then the bank by the upper-ROM port.  Keeps HL, DE.
map_page:
        push  hl
        ld    c,a
        rlca
        rlca
        rlca
        and   3
        cpl
        ld    l,a                 ; 0xFF, 0xFE, 0xFD
        ld    h,0x3F
        ld    a,(hl)
        ld    a,c
        and   31
        or    0x80
        ld    b,UROM_PORT >> 8
        out   (c),a
        pop   hl
        ret

        include "music.inc"
        include "intro.inc"
        include "show.inc"
        include "unpack.inc"
        include "credits.inc"
        include "plus_lib.inc"
order:
        ifdef START_ORD
        incbin "order_t.bin"
        else
        incbin "order.bin"
        endif
        align 256
nib_hi:
x       = 0
        rept  256
        defb  x >> 4
x       = x + 1
        endr
nib_lo:
x       = 0
        rept  256
        defb  x & 15
x       = x + 1
        endr
digi_t:                           ; digi's entry for 0-156 bytes: low, high
x       = 0
        rept  157
        defb  (digi_u + 12 * (156 - x)) & 255
x       = x + 1
        endr
        align 256
x       = 0
        rept  157
        defb  (digi_u + 12 * (156 - x)) >> 8
x       = x + 1
        endr
        assert $ <= IT_PAGE << 8
        ds    (IT_PAGE << 8) - $,0
        incbin "introlev.bin"        ; the intro's tables, on their pages
        assert $ <= 0x3FFC        ; 0x3FFC-0x3FFF switch the block
