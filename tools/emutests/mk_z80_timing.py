# generates z80t2.asm  (see the header it writes)
SEQ = [  # name, setup, body (one repetition), documented us per repetition
 ("NOP",            [], ["nop"], 1),
 ("LD L,(IX+0)",    ["ld ix,SCR"], ["ld l,(ix+0)"], 5),
 ("EX (SP),HL",     [], ["ex (sp),hl"], 6),
 ("OUT (C),C",      [], ["out (c),c"], 4),
 ("PUSH BC:POP BC", [], ["push bc","pop bc"], 7),
 ("EXX:LDI:EXX",    ["exx","ld hl,SCR","ld de,SCR+0x100","ld bc,0x7F00","exx"], ["exx","ldi","exx"], 7),
 ("INC (HL)",       ["ld hl,SCR"], ["inc (hl)"], 3),
 ("RES 0,(IX+0)",   ["ld ix,SCR"], ["res 0,(ix+0)"], 7),
 ("ADD HL,HL",      [], ["add hl,hl"], 3),
 ("CALL:RET",       [], ["call justret"], 8),
]
K = 6
out = []
w = out.append
w("; Z80 instruction timing.")
w("; Ten bands, 20 lines apart.  Each: a raster interrupt (CPU HALTed - a fixed")
w("; response), then for ~17 lines pen 0 toggles RED / GREEN; each half period =")
w("; OUT (4 us) + the sequence x %d; one period ends with DEC D (1) + JP NZ (3)." % K)
w("; The ruler: pen 0 / grey (pen 1) in alternate characters (1 us each).")
w("; Documented CPC periods (us):")
for i,(n,s,b,t) in enumerate(SEQ):
    w(";   band %d %-16s %d us x %d -> period %d us" % (i, n, t, K, 2*(4+K*t)+4))
w("""SCR     equ 0x9000
band    equ 0xA000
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
        ld a,0x89
        out (c),a
        xor a
        out (c),a
        ld a,0x54
        out (c),a
        ld a,1
        out (c),a
        ld a,0x40
        out (c),a
        ld a,0x10
        out (c),a
        ld a,0x54
        out (c),a
        xor a
        out (c),a
        ld hl,0xC000
        ld bc,0x1000
rul:    ld (hl),0x00
        inc hl
        ld (hl),0x00
        inc hl
        ld (hl),0xF0
        inc hl
        ld (hl),0xF0
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,rul
        ld bc,0xBC00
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
        ld (band),a
        ld a,(lines)
        ld (0x6800),a
        ei
idle:   halt
        jr idle
isr:    ld a,(band)
        add a,a
        ld l,a
        ld h,0
        ld de,jt
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld bc,0x7F00
        ld e,0x4C               ; red
        ld a,0x56               ; green
        jp (hl)
done:   ld a,0x54               ; black until the next band
        out (c),a
        ld a,(band)
        inc a
        cp 10
        jr c,dn1
        xor a
dn1:    ld (band),a
        ld e,a
        ld d,0
        ld hl,lines
        add hl,de
        ld a,(hl)
        ld (0x6800),a
        ei
        ret""")
for i,(n,s,b,t) in enumerate(SEQ):
    per = 2*(4+K*t)+4
    m = max(1, (17*64)//per)
    w("b%d:                     ; %s: period %d us, %d periods" % (i, n, per, m))
    for x in s: w("        " + x)
    w("        ld d,%d" % m)
    w("l%d:     out (c),e" % i)
    for r in range(K):
        for x in b: w("        " + x)
    w("        out (c),a")
    for r in range(K):
        for x in b: w("        " + x)
    w("        dec d")
    w("        jp nz,l%d" % i)
    w("        jp done")
w("justret: ret")
w("jt:     defw " + ",".join("b%d" % i for i in range(len(SEQ))))
w("lines:  defb " + ",".join(str(2 + 20*i) for i in range(len(SEQ))))
w("crtc:   defb 63,40,46,0x8E,38,0,25,30,0,7,0,0,0x30,0x00")
w("knock:  defb 0xFF,0x00,0xFF,0x77,0xB3,0x51,0xA8,0xD4,0x62,0x39,0x9C,0x46,0x2B,0x15,0x8A,0xCD,0xEE")
open("z80t2.asm","w").write("\n".join(out)+"\n")
