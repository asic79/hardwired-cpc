# generates z80count.asm  (see its header)
SEQ = [  # name, setup, body (x8 per iteration), documented us
 ("NOP",            [], ["nop"], 1),
 ("LD L,(IX+0)",    ["ld ix,SCR"], ["ld l,(ix+0)"], 5),
 ("EX (SP),HL",     [], ["ex (sp),hl"], 6),
 ("OUT (C),C",      ["ld bc,0x7F00"], ["out (c),c"], 4),
 ("PUSH BC:POP BC", [], ["push bc","pop bc"], 7),
 ("EXX:LDI:EXX",    ["exx","ld hl,SCR","ld de,SCR+0x100","ld bc,0x7F00","exx"], ["exx","ldi","exx"], 7),
 ("INC (HL)",       ["ld hl,SCR"], ["inc (hl)"], 3),
 ("RES 0,(IX+0)",   ["ld ix,SCR"], ["res 0,(ix+0)"], 7),
 ("ADD HL,HL",      [], ["add hl,hl"], 3),
 ("CALL:RET",       [], ["call justret"], 8),
]
W = 12800   # 200 lines x 64 us
OVH = 4 + 1 + 3 + 2   # ld a,(nn) 4, or a 1, jr z 3 (taken), inc de 2 - per iteration
o = []
w = o.append
w("; Z80 instruction timing by counting.")
w("; For each sequence: from HALT, a raster interrupt at line 50 starts a loop")
w("; [the sequence x 8, INC DE, LD A,(STOP), OR A, JR Z] that runs until the raster")
w("; interrupt at line 250 sets STOP - 200 lines = 12,800 us.  The iteration counts")
w("; are shown as 10 rows of 16 squares (bit 15 left; lit = 1).  Documented CPC")
w("; times (us) and the expected counts:")
for i,(n,s,b,t) in enumerate(SEQ):
    per = 8*sum([t if len(b)==1 else t for _ in [0]])
    it = 8*t + OVH
    w(";   row %d %-16s %d us x 8 + %d = %d us/iteration -> ~%d" % (i, n, t, OVH, it, W//it))
w("""SCR     equ 0x9000
STOP    equ 0xA000
COUNTS  equ 0xA010          ; 10 words
IDX     equ 0xA002
PHASE   equ 0xA003          ; 0 = the next interrupt is line 50 (start), 1 = line 250 (stop)
        org 0x0000
        di
        ld sp,0xC000
        jp start
        ds 0x38-$,0
        jp isr
start:  im 1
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
        ld a,0x88               ; mode 0, upper ROM off (bit 2 clear: the lower ROM - this code - stays in)
        out (c),a
        xor a
        out (c),a
        ld a,0x54               ; pen 0 black
        out (c),a
        ld a,1
        out (c),a
        ld a,0x4B               ; pen 1 white
        out (c),a
        ld a,2
        out (c),a
        ld a,0x44               ; pen 2 dark blue (an unlit square's frame)
        out (c),a
        ld a,0x10
        out (c),a
        ld a,0x54
        out (c),a
        ld hl,0xC000            ; clear the screen
        ld de,0xC001
        ld bc,0x3FFF
        ld (hl),0
        ldir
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
        xor a
        ld (IDX),a
        ld (STOP),a
        ld (PHASE),a            ; the ASIC registers are write-only: track the phase in RAM
        ld a,50
        ld (0x6800),a
        ei
; sync first: an interrupt pending from the boot (the Gate Array's own counter)
; may arrive at any line - wait for a full line-50 / line-250 cycle, so every
; measurement below starts at a real line-50 interrupt
sync1:  halt
        ld a,(PHASE)
        or a
        jr z,sync1              ; until a start interrupt has run (PHASE 1)
sync2:  halt
        ld a,(PHASE)
        or a
        jr nz,sync2             ; until the stop at line 250 (PHASE 0)
; measure the ten sequences, one frame each
        ld a,0
meas:   ld (IDX),a
        halt                    ; line 50: the start (STOP cleared by the ISR)
        ld de,0
        ld a,(IDX)
        add a,a
        ld l,a
        ld h,0
        ld bc,jt
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        push bc
        ret                     ; -> the sequence's loop
done:   ld a,(IDX)              ; DE = the count
        add a,a
        ld l,a
        ld h,0
        ld bc,COUNTS
        add hl,bc
        ld (hl),e
        inc hl
        ld (hl),d
        ld a,(IDX)
        inc a
        cp 10
        jr c,meas
        di
        call show
idle:   jr idle
; the ISR: line 50 -> STOP = 0, next PRI 250; line 250 -> STOP = 1, next 50
isr:    push af
        ld a,(PHASE)
        or a
        jr nz,isr_end
        ld (STOP),a             ; line 50: STOP = 0, the stop at 250 next
        inc a
        ld (PHASE),a
        ld a,250
        ld (0x6800),a
        pop af
        ei
        ret
isr_end:
        ld a,1                  ; line 250: STOP = 1, the start at 50 next
        ld (STOP),a
        xor a
        ld (PHASE),a
        ld a,50
        ld (0x6800),a
        pop af
        ei
        ret""")
for i,(n,s,b,t) in enumerate(SEQ):
    w("s%d:                      ; %s" % (i, n))
    for x in s: w("        " + x)
    w("l%d:" % i)
    for r in range(8):
        for x in b: w("        " + x)
    w("        inc de")
    w("        ld a,(STOP)")
    w("        or a")
    w("        jr z,l%d" % i if False else "        jp z,l%d" % i)
    w("        jp done")
w("""justret: ret
; show: row r (0-9) at screen char row 2r+2, 16 squares of 4 bytes (8 mode-0
; pixels) x 8 lines with a 1-byte gap: lit (pen 1) = bit set, else a frame (pen 2)
show:   ld b,0
sh_r:   push bc
        ld a,b
        add a,a
        ld l,a
        ld h,0
        ld de,COUNTS
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = the count
        ld a,b
        add a,a
        add a,2                 ; char row 2r+2
        ld l,a
        ld h,0
        add hl,hl               ; *80: row * 80
        add hl,hl
        add hl,hl
        add hl,hl
        push hl
        add hl,hl
        add hl,hl
        pop bc
        add hl,bc               ; *16 + *64 = *80
        ld bc,0xC000+4
        add hl,bc               ; HL = the row's first byte
        ld c,16
sh_b:   sla e
        rl d                    ; carry = the next bit (MSB first)
        ld a,0xC0               ; pen 1 both pixels (mode 0: 0xC0)
        jr c,sh_lit
        ld a,0x0C               ; pen 2 both pixels (mode 0: bits 3 and 2)
sh_lit: push hl
        ld b,7                  ; 7 of the 8 lines (a gap below)
sh_ln:  ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
        dec hl
        dec hl
        push de
        ld de,0x0800
        add hl,de
        pop de
        djnz sh_ln
        pop hl
        inc hl
        inc hl
        inc hl
        inc hl
        dec c
        jr nz,sh_b
        pop bc
        inc b
        ld a,b
        cp 10
        jr nz,sh_r
        ret""")
w("jt:     defw " + ",".join("s%d" % i for i in range(len(SEQ))))
w("crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00")
w("knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE")
open("z80count.asm","w").write("\n".join(o)+"\n")
