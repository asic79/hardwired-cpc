; hardware-sprite test.  An original 16x16
; test pattern: a pen-1 hollow square, a pen-2 diagonal, one pen-3 pixel at
; (x 2, y 13).  Four sprites: 0 at (100,50) x1/y1, 1 at (200,50) x2/y2,
; 2 at (100,120) x4/y1, 3 at (300,120) x1/y4.  Paper black, border blue.
        org 0x0000
        di
        ld sp,0xC000
        ld hl,crtc
        ld e,0
crl:    ld bc,0xBC00
        out (c),e
        ld a,(hl)
        inc b
        out (c),a
        inc hl
        inc e
        ld a,e
        cp 14
        jr nz,crl
        ld bc,0x7F00
        ld a,0x89
        out (c),a
        xor a
        out (c),a
        ld a,0x54               ; pen 0 black
        out (c),a
        ld a,0x10
        out (c),a
        ld a,0x44               ; border dark blue
        out (c),a
        ld hl,0xC000            ; paper: pen 0
        ld bc,0x3FC0
clr:    ld (hl),0
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,clr
        ld bc,0xBC00            ; unlock, page the ASIC in
        ld hl,knock
        ld e,17
unl:    ld a,(hl)
        out (c),a
        inc hl
        dec e
        jr nz,unl
        ld bc,0x7F00
        ld a,0xB8
        out (c),a
        ld ix,0x4000            ; build the pattern in sprites 0-3
        ld b,4
spr:    push bc
        push ix
        pop hl
        ld c,0                  ; y
py:     ld e,0                  ; x
px:     xor a
        ld a,c                  ; border?
        or a
        jr z,p1
        cp 15
        jr z,p1
        ld a,e
        or a
        jr z,p1
        cp 15
        jr z,p1
        ld a,e
        cp c
        jr z,p2
        ld a,e
        cp 2
        jr nz,p0
        ld a,c
        cp 13
        jr nz,p0
        ld a,3
        jr pw
p0:     xor a
        jr pw
p1:     ld a,1
        jr pw
p2:     ld a,2
pw:     ld (hl),a
        inc hl
        inc e
        ld a,e
        cp 16
        jr nz,px
        inc c
        ld a,c
        cp 16
        jr nz,py
        ld de,0x100
        add ix,de
        pop bc
        djnz spr
        ld hl,attrs             ; sprite attributes (X lo/hi, Y lo/hi, mag)
        ld de,0x6000
        ld b,4
at:     push bc
        ld bc,5
        ldir
        ld a,e
        add a,3                 ; 8 bytes per sprite
        ld e,a
        pop bc
        djnz at
        ld hl,spal              ; sprite palette colours 1-3
        ld de,0x6422
        ld bc,6
        ldir
        ld a,0x00
        ld (0x6800),a
stop:   jr stop
attrs:  defb 100,0, 50,0, 0x05
        defb 200,0, 50,0, 0x0A
        defb 100,0, 120,0, 0x0D
        defb 44,1, 120,0, 0x07   ; X 300
spal:   defb 0xF0,0x00, 0x00,0x0F, 0xFF,0x0F   ; red, green, white
crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00
knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE
