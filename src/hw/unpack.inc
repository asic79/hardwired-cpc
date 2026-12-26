; unpack.inc - tools/zxpack.py's LZ format unpacked a little every frame, from
; a cart page into one of the extra RAM banks (the machine's second 64K).
; up_start: a job; up_step: at least U_RATE bytes of it (it stops between two
; tokens, which tools/hwmusic.py keeps short); up_all: all of it at once.
; The ASIC page must be in; it is again on return.  The bank shows at 0x4000.
U_PH    equ   V + 16              ; 0 idle, 1 a literal next, 2 after one, 3 after a copy
U_PAGE  equ   V + 17              ; the packed data: cart page, HL
U_BANK  equ   V + 18              ; the bank: 0xC4-0xC7 (in a job bits 3-5: where in it, in 2K)
U_RATE  equ   V + 19              ; bytes a frame
U_HL    equ   V + 20
U_DE    equ   V + 22
U_IX    equ   V + 24              ; the last offset, negated
U_BITS  equ   V + 26
U_LIM   equ   V + 28
R_CUR   equ   V + 30              ; the RMR2 the program wants now

up_start:                         ; HL = page, address, bank, rate -> HL past them
        ld    a,(hl)
        inc   hl
        ld    (U_PAGE),a
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (U_HL),de
        call  up_bnk
        ld    (U_BANK),a
        ld    (U_DE),de
        ld    a,(hl)
        inc   hl
        ld    (U_RATE),a
        ld    a,0x80
        ld    (U_BITS),a
        ld    a,1
        ld    (U_PH),a
        ret

up_bnk: ld    a,(hl)              ; a bank, bits 3-5: where in it, in 2K -> A = the bank, DE = the address
        inc   hl
        ld    e,a
        and   0x38
        ld    d,a
        xor   e
        ld    e,0
        set   6,d
        ret

up_all: call  up_step
        ld    a,(U_PH)
        or    a
        jr    nz,up_all
        ret

up_step:
        ld    a,(U_RATE)
        ld    c,a
        ld    b,0
up_n:   ld    a,(U_PH)            ; BC bytes at least
        or    a
        ret   z
        push  bc
        ld    a,(U_PAGE)
        call  map_page
        ld    a,(U_BANK)
        call  bank_in
        pop   bc
        ld    hl,(U_DE)
        ld    d,h
        ld    e,l
        add   hl,bc
        ld    (U_LIM),hl
        ld    hl,(U_HL)
        ld    ix,(U_IX)
        ld    a,(U_PH)
        dec   a
        jr    z,up_l0
        dec   a
        ld    a,(U_BITS)
        jr    z,up_al
        jr    up_am
up_l0:  ld    a,(U_BITS)
up_lit: call  up_gam
        ldir
        ld    c,2
        push  hl
        ld    hl,(U_LIM)
        scf
        sbc   hl,de
        pop   hl
        jr    c,up_out
up_al:  call  up_bit
        jr    c,up_new
        call  up_gam
up_cpy: push  hl
        push  ix
        pop   hl
        add   hl,de
        ldir
        ld    hl,(U_LIM)
        scf
        sbc   hl,de
        pop   hl
        ld    c,3
        jr    c,up_out
up_am:  call  up_bit
        jr    nc,up_lit
up_new: call  up_gam              ; msb + 1, 256 = the end
        dec   b
        jr    z,up_end
        dec   c
        ld    b,a
        ld    a,c
        cpl
        ld    ixh,a
        ld    a,(hl)
        inc   hl
        cpl
        ld    ixl,a
        ld    a,b
        call  up_gam
        inc   bc
        jr    up_cpy
up_end: ld    c,b                 ; idle
up_out: ld    (U_BITS),a
        ld    a,c
        ld    (U_PH),a
        ld    (U_HL),hl
        ld    (U_DE),de
        ld    (U_IX),ix
        ; fall through
bank_out:                         ; the standard RAM, the ASIC page in
        ld    a,0xC0
        call  cfg_set
        ld    a,RMR2_P0_ASIC
        ld    (R_CUR),a           ; (first, for the credits' interrupt)
        jp    rm_set
bank_in:                          ; A = 0xC4-0xC7: that bank at 0x4000
        call  cfg_set
        ld    a,RMR2_P0
        ld    (R_CUR),a
        jp    rm_set

up_bit: add   a,a
        ret   nz
        ld    a,(hl)
        inc   hl
        rla
        ret
up_gam: ld    bc,1
up_g1:  add   a,a
        jr    nz,up_g2
        ld    a,(hl)
        inc   hl
        rla
up_g2:  ret   c
        add   a,a
        jr    nz,up_g3
        ld    a,(hl)
        inc   hl
        rla
up_g3:  rl    c
        rl    b
        jr    up_g1
