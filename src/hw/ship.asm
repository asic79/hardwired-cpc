; ship.asm - page 63 (packed data: its end, pages 65, 66, 67, 81): the title SPACE and the pictures the ship flies through: hangar, planet, castle, machine; then the
; doors' picture (tools/hwship.py).  Lines 0-199 of a picture are in two buffers (0xC000, 0x4000) and clean in bank 7; the ship is drawn live into them
; (cubedraw.inc, LIGHT + SHIP, from the RAM under the kernel's ROM).  Lines 200-255 are there too, in two places in turn, shown by the split screen.
; The next picture is unpacked into bank 6 a little a frame while this one is on (s_bg: a third stream of s_dec's; the kernel's up_step is the music's).
; The interrupt shows and fades by itself what sh_scr says; the program has to have everything there in time.
; light.asm comes here when its cubes are gone: all is black, the buffers empty.
        define LIGHT
        define SHIP
        include "kern.inc"
        include "bobs_s.inc"
        include "spl_s.inc"
        include "spl_v.inc"
        include "glz_v.inc"
        include "twi_s.inc"
        include "ship_n.inc"
        include "ship_s.inc"
S_CFG   equ   S_DRAW
S_PAGE  equ   S_V + 31
SHP_PAGE equ  63
PAL     equ   ASIC_PAL
SH_UP   equ   0x14C0              ; the upper palette as it is now, there too
SH_NP   equ   0x1460              ; the next frame's palettes (upper, lower, the sprites'), in the RAM under the kernel's ROM
SH_PP   equ   0x9FFE              ; not 0: they are to be shown
D_RAM   equ   0xA000              ; the doors' code
D_SAV   equ   0xB200              ; (the ship's tables, as all of this: free before and after its flights)
D_TMP   equ   0xB100              ; (the edges; buffer 1's second piece begins at 0xA200 and ends before it)
SH_RAM  equ   0xB500              ; what has to be in RAM (the light cubes' was there)
MAG     equ   9                   ; x2, y1: an Amiga pixel
OUT_PG  equ   0x0C                ; W_ROM: both ROMs out
SH_LP   equ   0xBF60              ; the lower palette as it is now (- 0xBF7F)
SH_NXT  equ   0x9FF0              ; when the shape that waits is to come
SH_ST   equ   0x9FF2              ; the man's next picture: when it is to come
SH_AP   equ   0x9FF4
SH_W    equ   0x9FF6              ; frames from this shape, picture to the next
SH_DR   equ   0x9FFD              ; the doors: 1 the next shape shown is theirs, 2 they are on
SH_RDY  equ   0x9FF8              ; a shape waits
SH_LAT  equ   0x9FF9              ; frames the latest shape was late
SH_SR   equ   0x9FFA              ; a picture of the man waits
SH_MD   equ   0x9FFC              ; the mode: the kernel's interrupt sets mode 1 every frame
SH_SS   equ   0x9FFB              ; the sprites that are on: 0-7 or 8-15

        org   0xC000
m_go:   ld    sp,0x9DFE
        di
        ld    a,SHP_PAGE
        ld    (S_PAGE),a
        call  map_page
        ld    a,0xFF              ; (light.asm's byte there; s_fr's first time)
        ld    (SH_PH),a
        ld    a,SHP_PAGE          ; from the next line 255 on this part's picture: s_fr puts the RAM's part there
        ld    (wf_pg),a
        ld    hl,s_fr
        ld    (wf_nc),hl
        ld    hl,s_wk
        ld    (wf_wc),hl
        ei
mg_1:   halt
        ld    a,(SH_PH)
        or    a
        jr    nz,mg_1
; ---- the title, mode 1, into 0xC000
        ld    hl,sj_title
        call  m_job
        call  m_wai
        ld    a,0xC6
        call  s_cfg
        ld    hl,0x4000
        ld    de,(SHT_Y >> 3) * 80 + ((SHT_Y & 7) << 11) + SHT_X + 0xC000
        ld    b,SHT_H
mt_1:   push  bc
        push  de
        ld    bc,SHT_W
        ldir
        pop   de
        ld    a,d
        add   a,8
        ld    d,a
        jr    nc,mt_2
        ld    a,e
        add   a,80
        ld    e,a
        ld    a,d
        adc   a,0xC0
        ld    d,a
mt_2:   pop   bc
        djnz  mt_1
; ---- the hangar: into bank 7, buffer 1; the drawing code
        ld    hl,sh_c1
        ld    de,SH_C1
        ld    bc,sh_c2 - sh_c1
        ldir
        ld    hl,sh_c2
        ld    de,SH_C2
        ld    bc,sh_c3 - sh_c2
        ldir
        ld    hl,sh_c3
        ld    de,SH_T
        ld    bc,sh_ce - sh_c3
        ldir
        call  m_tab
        ld    de,0                ; the lower part, the upper one
        ld    hl,sj_hangar_d
        call  m_low
        ld    hl,sj_hangar_u
        call  m_cln
        ld    a,1                 ; the ship as it stands: into buffer 1
        ld    (C_BUF),a
        call  m_rec
        call  m_drw
        ld    hl,sj_planet_d
        call  m_job
        ld    hl,SHT_BLACK + 1
        call  m_til
        call  m_c0                ; the title is gone: buffer 0
        ld    de,0x0230           ; the planet's lower part
        call  m_lwt
        ld    hl,sj_planet_u
        call  m_job
; ---- the man: a picture into the hidden 8 sprites, when it is time the other ones are off and these on
        ld    hl,SHM_L
        ld    (SH_SB + 15),hl
        ld    hl,SHM_T
        ld    (SH_ST),hl
        ld    b,SHM_N
mm_1:   push  bc
        call  m_man
        ld    a,1
        ld    (SH_SR),a
mm_2:   halt
        ld    a,(SH_SR)
        or    a
        jr    nz,mm_2
        ld    a,(SH_W)
        ld    e,a
        ld    d,0
        ld    hl,(SH_ST)
        add   hl,de
        ld    (SH_ST),hl
        pop   bc
        djnz  mm_1
        ld    hl,SHB_L
        ld    (SH_SB + 15),hl
; ---- the ship leaves
        xor   a
        ld    (C_BUF),a
        ld    hl,SHF_HANGAR
        ld    b,SHN_HANGAR
        call  m_run
        call  m_wai               ; the planet, into buffer 0: hidden now
        ld    hl,0xC000
        call  m_top
        call  m_tin
        ld    hl,SHT_PLANET + 1
        call  m_til
; ---- the castle: its lower part in the first place, the rest clean in bank 7 and in buffer 1
        ld    de,0
        ld    hl,sj_castle_d
        call  m_low
        ld    hl,sj_castle_u
        call  m_cln
        call  m_tab
        ld    hl,sj_machine_d
        call  m_job
        ld    hl,SHT_PLANET_O + 9
        call  m_til
        call  m_c0                ; the planet is gone: buffer 0
        ld    de,0x0230
        call  m_lwt
        ld    hl,sj_machine_u
        call  m_job
        xor   a
        ld    (C_BUF),a
        ld    hl,SHF_CASTLE
        ld    b,SHN_CASTLE
        call  m_run
        call  m_wai               ; the machine, into buffer 0: hidden now
        ld    hl,0xC000
        call  m_top
        ld    hl,sj_doors_d
        call  m_job
        call  m_sav               ; the doors' edges into the sprites, through bank 7: the castle there is over
        ld    hl,sh_ded
        call  m_unp
        call  m_edg
        call  m_res
        ld    hl,SHT_MACHINE + 1
        call  m_til
        call  m_c17               ; it is on: from there into buffer 1 and bank 7
        call  m_tab
        ld    de,0
        call  m_lwt
        ld    a,1
        ld    (C_BUF),a
        ld    hl,SHF_MACHINE
        ld    b,SHB_MACHINE       ; as long as the ship is big
        call  m_run
        ld    hl,0x4000           ; the doors' code for buffer 0 into bank 6, a piece after the other (m_nxt)
        ld    (SH_SC + 4),hl
        ld    (SH_SC + 12),hl
        ld    hl,D_RTE
        ld    (SH_SC + 15),hl
        ld    a,(sh_da1)
        ld    (SH_SC + 14),a
        ld    hl,sh_da1 + 3
        ld    (SH_SC + 10),hl
        call  m_nxt
        ld    hl,(SH_NXT)
        ld    b,SHN_MACHINE - SHB_MACHINE
        call  m_run
md_0:   halt
        call  m_nxt
        ld    hl,(SH_SC + 10)
        ld    a,(SH_SC)
        or    h
        or    l
        jr    nz,md_0
        call  m_sav
        ld    hl,sh_dpc           ; the doors, straight into buffer 0: hidden now (no ship comes any more)
        call  m_unp
        push  hl
        ld    hl,d_cod            ; the ship's tables are free
        ld    de,D_RAM
        ld    bc,d_cde - d_cod
        ldir
        ld    hl,p_cod
        ld    de,D_TMP
        ld    bc,p_cde - p_cod
        ldir
        pop   hl
        call  m_unp               ; the phrases, and what is written with them: buffer 1's code, the rest of buffer 0's
        call  m_phr
        call  m_phr
        call  m_phr
        ld    hl,0x7000           ; (in bank 5) buffer 1's second piece to where the phrases were
        ld    de,0xA200
        ld    bc,0x0F00
        ldir
        ld    hl,D_EDG - 1
        call  m_til
; ---- the doors open: their edges are the sprites, what is behind them is ready-made code (tools/hwdoors.py), a step every 2 frames
        ld    a,2
        ld    (SH_DR),a           ; the edges: they hide the middle
        halt
        halt
        call  m_beg
        ld    hl,D_OPEN + 2
        ld    (SH_NXT),hl
        ld    a,1
md_1:   push  af
        srl   a                   ; odd: buffer 1
        ld    hl,n_p0
        jr    nc,$ + 5
        ld    hl,n_p1
        call  n_go                ; (sets SH_RDY)
md_2:   ld    a,(SH_RDY)
        or    a
        jr    nz,md_2
        ld    hl,(SH_NXT)
        inc   hl
        inc   hl
        ld    (SH_NXT),hl
        pop   af
        inc   a
        cp    D_STP + 1
        jr    nz,md_1
m_end:  call  m_res
        ld    hl,sj_logo          ; the logo into bank 6, then the next part: all is white
        call  m_job
        call  m_wai
        ld    hl,SHT_END
        call  m_til
        ld    hl,LOG_ORG
        push  hl
        ld    a,LOG_PAGE
        di
        ld    (S_PAGE),a
        jp    map_page
        include "logo_j.inc"

m_beg:  ld    hl,0xC000 + D_L     ; the middle, behind the sprites, becomes light; then buffer 1 and its lower part get what buffer 0 has
        ld    c,25
        call  db_1
        ld    hl,D_L
        ld    c,7
        call  db_1
m_bg2:  ld    a,0xC0
        call  s_cfg
        call  s_cpy
        jp    d_low
db_1:   push  hl
        ld    b,8
db_2:   push  hl
        ld    a,D_LBY
        DUP   D_R - D_L
        ld    (hl),a
        inc   l
        EDUP
        pop   hl
        ld    a,h
        add   a,8
        ld    h,a
        djnz  db_2
        pop   hl
        ld    de,80
        add   hl,de
        dec   c
        jr    nz,db_1
        ret

; the next piece of what is unpacked meanwhile, if the one before is done: (SH_SC + 10): page, address .., 0
m_nxt:  ld    a,(SH_SC)
        or    a
        ret   nz
        ld    hl,(SH_SC + 10)
        ld    a,h
        or    l
        ret   z
        ld    a,(hl)
        inc   hl
        or    a
        jr    nz,mx_1
        ld    h,a
        ld    l,a
        ld    (SH_SC + 10),hl
        ret
mx_1:   ld    de,SH_SC + 1
        ld    (de),a
        inc   de
        ldi
        ldi
        ld    (SH_SC + 10),hl
        ld    hl,0
        ld    (SH_SC + 6),hl
        ld    a,0x80
        ld    (SH_SC + 8),a
        ld    a,1
        ld    (SH_SC),a
        ret
; HL: as m_unp, but phrases
m_phr:  ld    a,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        push  de
        call  s_cfg
        pop   de
        pop   hl
mq_1:   ld    a,(hl)
        inc   hl
        or    a
        ret   z
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        push  hl
        push  bc
        pop   ix
        call  p_go
        pop   hl
        jr    mq_1
; page A, IX: phrases (tools/hwdoors.py) -> DE
p_cod:  disp  D_TMP
p_c:    DUP   24
        ldi
        EDUP
        jp    p_1
        assert $ == D_TMP + 51
        push  de                  ; the end
        ld    a,SHP_PAGE
        ld    (S_PAGE),a
        call  map_page
        pop   de
        ret
p_go:   push  de
        ld    (S_PAGE),a
        call  map_page
        pop   de
p_1:    ld    a,(ix+0)
        inc   ix
        ld    l,a
        ld    h,0xA2
        ld    a,(hl)
        ld    (p_j + 1),a
        inc   h
        ld    a,(hl)
        inc   h
        ld    h,(hl)
        ld    l,a
p_j:    jp    p_c
        ent
p_cde:

; m_unp borrows the ship's stream: put aside, back again (the big logo's ship goes on with it)
m_sav:  ld    hl,SH_SA
        ld    de,D_SAV
        jr    $ + 8
m_res:  ld    hl,D_SAV
        ld    de,SH_SA
        ld    bc,17
        ldir
        ret
; HL: bank, address, pieces (page, address) .., 0: unpacked there at once -> HL behind it
m_unp:  ld    iy,SH_SA            ; (the ship's: it is over)
        ld    a,(hl)
        inc   hl
        ld    (iy+14),a
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (iy+4),e
        ld    (iy+5),d
mu_1:   ld    a,(hl)
        inc   hl
        or    a
        ret   z
        ld    (iy+1),a
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        ld    (iy+2),e
        ld    (iy+3),d
        push  hl
        xor   a
        ld    (iy+6),a
        ld    (iy+7),a
        ld    (iy+15),a
        ld    (iy+16),a
        ld    (iy+8),0x80
        ld    (iy+12),255
        ld    (iy+13),255
        ld    (iy+0),1
        ld    a,(iy+14)
        call  s_cfg
        call  sd_1
        ld    iy,SH_SA
        pop   hl
        jr    mu_1

; the edges' sprites: off, into their places
m_edg:        ld    c,0
        call  m_asi
        ex    de,hl
        ld    b,8
        xor   a
me_1:   ld    c,b
        ld    b,2                 ; sprites B and B + 8
me_2:   push  hl
        push  af
        ld    a,4
        add   a,l
        ld    l,a
        pop   af
        ld    (hl),0              ; off first
        dec   l
        ld    (hl),0
        dec   l
        ld    (hl),a
        pop   hl
        set   6,l
        djnz  me_2
        ld    b,c
        res   6,l
        push  af
        ld    a,l
        add   a,8
        ld    l,a
        pop   af
        add   a,32
        djnz  me_1
        xor   a
me_3:   ld    c,a                 ; 16 pictures, through a buffer
        push  bc
        ld    a,0xC7
        call  s_cfg
        pop   bc
        push  bc
        ld    a,c
        or    0x40
        ld    h,a
        ld    l,0
        ld    de,D_TMP
        ld    bc,256
        ldir
        call  m_asi
        pop   bc
        ld    a,c
        or    ASIC_SPRRAM >> 8
        ld    d,a
        ld    e,0
        ld    hl,D_TMP
        push  bc
        ld    bc,256
        ldir
        pop   bc
        ld    a,c
        inc   a
        cp    16
        jr    nz,me_3
        ret

; ---- shapes: B of them, the first one at time HL
m_run:  ld    (SH_NXT),hl
mr_1:   push  bc
        call  m_nxt
        call  m_rec
        call  m_drw
        ld    a,1
        ld    (SH_RDY),a
mr_2:   halt                      ; until it is on the screen
        ld    a,(SH_RDY)
        or    a
        jr    nz,mr_2
        ld    a,(SH_W)            ; the next one's time
        ld    e,a
        ld    d,0
        ld    hl,(SH_NXT)
        add   hl,de
        ld    (SH_NXT),hl
        pop   bc
        djnz  mr_1
        ret

; ---- pictures.  Job HL: unpacked into bank 6; m_wai: until it is there
m_job:  xor   a                   ; the job is over (or none)
        ld    (SH_SC),a
        ld    de,SH_SC + 1
        ldi                       ; page, address
        ldi
        ldi
        inc   hl
        ld    a,(hl)              ; so many bytes a frame
        ld    (SH_SC + 15),a
        xor   a
        ld    (SH_SC + 16),a
        ld    (SH_SC + 9),a
        ld    hl,0x4000
        ld    (SH_SC + 4),hl
        ld    (SH_SC + 12),hl
        ld    h,l
        ld    (SH_SC + 6),hl
        ld    a,0x80
        ld    (SH_SC + 8),a
        ld    a,0xC6
        ld    (SH_SC + 14),a
        ld    a,1
        ld    (SH_SC),a
        ret
m_wai:  halt
        ld    a,(SH_SC)
        or    a
        jr    nz,m_wai
        ret
; every frame after the music's work, the interrupts on; what it interrupts may be in s_dec itself
s_bg:   ld    a,(SH_SC)
        or    a
        ret   z
        ld    a,(S_PAGE)
        push  af
        ld    hl,(sd_lim + 1)
        push  hl
        ld    iy,SH_SC
        ld    a,(SH_SC + 14)
        call  s_cfg
        call  sd_1                ; as far as this frame allows
        ld    hl,(SH_SC + 12)
        ld    bc,(SH_SC + 15)
        add   hl,bc
        ld    (SH_SC + 12),hl
        pop   hl
        ld    (sd_lim + 1),hl
        pop   af
        ld    (S_PAGE),a
        jp    bank_out

m_low:  push  de                  ; job HL: a lower part, into the place that begins at DE
        call  m_job
        pop   de
m_lwt:  push  de                  ; (the job is on)
        call  m_wai
        pop   hl
        ld    a,7
        jr    mo_1
m_top:  ld    a,25                ; bank 6: columns; into the picture that begins at HL
mo_1:   ld    ixl,a
        ld    a,0xC6
        call  s_cfg
        ld    de,0x4000
        ld    c,80
mo_2:   push  hl
        call  m_col
        pop   hl
        inc   hl
        dec   c
        jr    nz,mo_2
        ret
m_col:  ld    b,ixl               ; a column: IXL rows of 8 lines from DE on, into HL
mo_3:   DUP   8
        ld    a,(de)
        inc   de
        ld    (hl),a
        ld    a,h
        add   a,8
        ld    h,a
        EDUP
        ld    a,l
        add   a,80
        ld    l,a
        ld    a,h
        adc   a,0xC0
        ld    h,a
        djnz  mo_3
        ret

; ---- job HL: a clean picture into bank 7 (a column at a time through the free set of tables), from there into buffer 1
m_cln:  call  m_job
        call  m_wai
        ld    ixl,25
        ld    de,0x4000
        ld    h,d
        ld    l,e
        ld    c,80
mc_1:   push  bc
        push  hl
        ld    a,0xC6
        call  s_cfg
        ld    a,(C_SN)
        ld    h,a
        ld    l,0
        push  hl
        ex    de,hl
        ld    bc,200
        ldir
        pop   de
        ex    (sp),hl
        push  hl
        ld    a,0xC7
        call  s_cfg
        call  m_col
        pop   hl
        inc   hl
        pop   de
        pop   bc
        dec   c
        jr    nz,mc_1
        ld    a,0xC1
        call  s_cfg
        jp    s_cpy
m_c0:   ld    a,0xC7              ; bank 7 -> buffer 0
        jr    m_c1
m_c17:  ld    a,0xC0              ; buffer 0 -> buffer 1 -> bank 7
        call  s_cfg
        call  s_cpy
        ld    a,0xC1
m_c1:   call  s_cfg
        ld    hl,0x4000
        ld    de,0xC000
        ld    b,h
        ld    c,l
        ldir
        ret

; ---- the man's next picture (hwship.py: man) into the 8 sprites that are off
m_man:  ld    iy,SH_SB
        call  s_dec
        ld    l,(iy+12)
        ld    h,(iy+13)
        ld    a,(hl)
        inc   hl
        ld    (SH_W),a
        ld    a,(hl)
        inc   hl
        ld    ixl,a
        ld    ixh,8
        ld    a,(SH_SS)
        xor   8
        ld    c,a
mn_1:   ld    a,ixl
        or    a
        jr    z,mn_3
        dec   ixl
        push  bc
        ld    a,(C_SN)
        ld    d,a
        ld    e,0
        ld    bc,131
        ldir
        pop   bc
        push  hl
        call  m_asi
        ld    a,(C_SN)
        ld    h,a
        ld    l,0
        ld    b,3
mn_2:   ld    a,(hl)
        ld    (de),a
        inc   l
        inc   e
        djnz  mn_2
        xor   a
        ld    (de),a
        ld    a,c
        or    ASIC_SPRRAM >> 8
        ld    d,a
        ld    e,b
        ld    b,128
mn_4:   ld    a,(hl)
        rrca
        rrca
        rrca
        rrca
        ld    (de),a
        inc   e
        ld    a,(hl)
        ld    (de),a
        inc   e
        inc   l
        djnz  mn_4
        pop   hl
        jr    mn_5
mn_3:   call  m_asi               ; not used: below the screen
        inc   e
        inc   e
        inc   e
        ld    a,1
        ld    (de),a
mn_5:   call  m_ram
        inc   c
        dec   ixh
        jr    nz,mn_1
        ld    (iy+12),l
        ld    (iy+13),h
        ret
m_asi:  xor   a                   ; the ASIC at 0x4000; DE: sprite C's place.  No bank may be registered: the frame's
        ld    (S_CFG),a           ; interrupt would put the ASIC away, what comes then would go into the bank
        call  bank_out
        ld    a,c
        add   a,a
        add   a,a
        add   a,a
        ld    e,a
        ld    d,ASIC_SPR >> 8
        ret
m_ram:  ld    a,0xC5
        jp    s_cfg
m_tin:  ld    c,0                 ; the small ship before the planet: 4 sprites
        call  m_asi
        ld    hl,sh_tin
        ld    de,ASIC_SPRRAM
        ld    bc,1024
        ldir
        jr    m_ram

; ---- every frame at line 255, the ASIC at 0x4000, interrupts off
s_fr:   ld    a,(SH_PH)
        inc   a
        jr    nz,sf_1
        ld    de,0x3B2E           ; R2 = 46 again.  First: the frame's sync is 17 lines from here, the copy takes 30
        ld    b,7
        call  hs_mv
        ld    hl,sh_cod           ; the first time
        ld    de,SH_RAM
        ld    bc,sh_cde - sh_cod
        ldir                      ; (SH_PH is 0 now)
        ld    hl,s_wout            ; the raster interrupts leave there too: not before it is in RAM
        ld    (w_out + 1),hl
        ld    hl,sh_evs
        ld    de,E_BUF + 1
        ld    bc,sh_eve - sh_evs
        ldir
        ld    hl,s_ev
        ld    (bi_top + 1),hl
        ld    bc,0xBC01
        out   (c),c
        ld    bc,0xBD00 + 40
        out   (c),c
        ld    b,16
        ld    hl,ASIC_SPR + 4
        ld    de,8
sf_0:   ld    (hl),0
        add   hl,de
        djnz  sf_0
        ld    hl,0
        ld    (ASIC_BORDER),hl
        ld    (PAL),hl
        ld    (SH_RDY),hl
        ld    (SH_SR),hl
        ld    (SH_MD),hl          ; (SH_DR too)
        ld    (SH_SC),hl
        xor   a
        ld    (SH_PP),a
sf_1:   call  sf_mod
        ld    a,(SH_PP)
        or    a
        call  nz,sf_shp
        call  sf_up
        ld    hl,(SH_LO)          ; the lower part
        ld    (ASIC_SSA),hl
        ld    a,(SH_RDY)          ; a new shape?
        or    a
        jr    z,sf_4
        ld    hl,(G_T)
        ld    de,(SH_NXT)
        or    a
        sbc   hl,de
        jr    c,sf_4
        ld    a,h                 ; the most a shape came too late
        or    l
        jr    z,sf_3
        ld    a,(SH_LAT)
        cp    l
        jr    nc,sf_3
        ld    a,l
        ld    (SH_LAT),a
sf_3:   xor   a
        ld    (SH_RDY),a
        ld    a,(SH_SHW)
        xor   0x20
        call  sf_crt
        ld    hl,SH_DR
        ld    a,(hl)
        or    a
        jr    z,sf_4
        ld    (hl),2              ; the doors: the lower part changes with it
        ld    hl,(SH_LO)
        ld    a,h
        xor   0x18
        ld    h,a
        ld    a,l
        xor   1
        ld    l,a
        ld    (SH_LO),hl
        ld    (ASIC_SSA),hl
sf_4:   ld    a,(SH_SR)           ; the man's next picture?
        or    a
        jr    z,sf_7
        ld    hl,(G_T)
        ld    de,(SH_ST)
        or    a
        sbc   hl,de
        jr    c,sf_7
        xor   a
        ld    (SH_SR),a
        ld    a,(SH_SS)
        xor   8
        ld    (SH_SS),a
        ld    c,a
        ld    hl,ASIC_SPR + 4
        ld    de,8
        xor   a
sf_5:   ld    b,a                 ; sprite A: on if it is one of the set's
        xor   c
        and   8
        ld    (hl),MAG
        jr    z,$ + 4
        ld    (hl),0
        add   hl,de
        ld    a,b
        inc   a
        cp    16
        jr    nz,sf_5
sf_7:   ld    hl,(G_T)            ; the small ship
        ld    de,-TIN_T
        add   hl,de
        ld    a,h
        or    a
        ld    a,l
        jr    nz,sf_9
        cp    TIN_N + 1
        jr    nc,sf_9
        ld    c,a
        rrca
        ld    b,a                 ; the fire: another sprite every two frames
        rrca
        rrca
        add   a,b
        and   3
        ld    b,a
        ld    a,c
        cp    TIN_N
        jr    nz,$ + 4
        ld    b,4                 ; it is gone: none
        ld    h,0                 ; x: 83 / 64 half pixels a frame
        ld    d,h
        ld    e,l
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,de
        add   hl,de
        ex    de,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,de
        add   hl,hl
        add   hl,hl
        ld    e,h
        ld    d,0
        ld    hl,TIN_X
        add   hl,de
        ex    de,hl
        ld    hl,ASIC_SPR
        xor   a
sf_8:   ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        ld    (hl),TIN_Y
        inc   l
        ld    (hl),0
        inc   l
        cp    b
        ld    (hl),MAG
        jr    z,$ + 4
        ld    (hl),0
        inc   l
        inc   l
        inc   l
        inc   l
        inc   a
        cp    4
        jr    nz,sf_8
; the script (hwship.py: script)
sf_9:   ld    a,(SH_DR)
        cp    2
        call  z,sf_edg
sf_s:   ld    hl,(SH_SP)
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        inc   hl
        push  hl
        ld    hl,(G_T)
        ld    bc,1
        add   hl,bc
        or    a
        sbc   hl,de               ; its time is over, the next frame, later
        ex    (sp),hl
        pop   de
        jr    c,sf_e
        ld    a,d
        or    e
        jr    nz,sf_t
        ld    a,(hl)              ; the next frame's palettes are made now
        dec   a
        jr    nz,sf_e
sf_t:   ld    a,(hl)
        inc   hl
        ld    c,(hl)
        inc   hl
        ld    b,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    (SH_SP),hl
        dec   a
        jr    nz,sf_a
        call  sf_pal
        jr    sf_s
sf_a:   cp    2
        jp    z,sf_lgt
     ld    a,b                 ; the screen
        and   1
        ld    hl,0
        jr    z,$ + 5
        ld    hl,0x1801           ; (0x0230 / 2, the high byte first)
        ld    (SH_LO),hl
        ld    (ASIC_SSA),hl
        ld    a,b
        rlca
        and   1
        ld    d,a                 ; the mode
        ld    (SH_MD),a
        push  bc
        call  sf_mod
        pop   bc
        ld    a,d                 ; the split screen: not in the title
        dec   a
        and   199
        ld    (E_BUF + 1),a
        ld    (ASIC_SPLT),a
        ld    a,e                 ; two palettes: from line E on
        sub   1
        ld    (E_BUF + 7),a       ; (none: 255)
        ld    a,2
        jr    nc,$ + 3
        xor   a
        ld    (E_BUF + 8),a
        ld    a,c
        call  sf_crt
        jr    sf_s
sf_e:   ret
sf_up:  ld    a,(E_BUF + 8)       ; the upper palette again
        or    a
        ret   z
        call  sf_rmo
        ld    hl,SH_UP + 2
        ld    de,PAL + 2
        ld    bc,30
        ldir
        jr    sf_rmi
sf_shp: xor   a                   ; the palettes that were made in the last frame
        ld    (SH_PP),a
        call  sf_rmo
        ld    hl,SH_NP
        ld    de,SH_UP
        ld    bc,32
        ldir
        ld    de,SH_LP
        ld    c,32
        ldir
        ld    de,ASIC_SPRPAL
        ld    c,30
        ldir
        ld    hl,SH_UP
        ld    de,PAL
        ld    c,32
        ldir
sf_rmi: ld    a,(B_MODE)          ; the lower ROM in
        jr    $ + 7
sf_rmo: ld    a,(B_MODE)          ; out: what is read at SH_NP, SH_UP is RAM
        or    4
        ld    b,GA_PORT >> 8
        out   (c),a
        ret
sf_lgt: ld    a,c                 ; the light: all three the same
        rlca
        rlca
        rlca
        rlca
        or    c
        ld    l,a
        ld    h,c
        ld    (PAL + 2 * D_LIGHT),hl
        ld    (SH_UP + 2 * D_LIGHT),hl
        jp    sf_s
sf_edg: ld    hl,(G_T)            ; the doors' edges
        ld    de,-D_OPEN
        add   hl,de
        ld    a,h
        or    a
        ld    a,l
        jr    z,sg_1
        xor   a                   ; (not yet)
        bit   7,h
        jr    nz,sg_1
        ld    a,D_LAST
sg_1:   cp    D_LAST
        jr    c,$ + 4
        ld    a,D_LAST
        ld    c,a
        ld    l,a
        ld    h,0
        add   hl,hl
        ex    de,hl
        push  de
        ld    hl,2 * 148
        or    a
        sbc   hl,de
        ex    de,hl
        ld    hl,ASIC_SPR
        call  sg_2
        pop   de
        push  hl
        ld    hl,2 * 140
        add   hl,de
        ex    de,hl
        pop   hl
sg_2:   ld    b,8
sg_3:   ld    (hl),e
        inc   l
        ld    (hl),d
        inc   l
        inc   l
        inc   l
        ld    (hl),14             ; x4, y2
        inc   l
        inc   l
        inc   l
        inc   l
        djnz  sg_3
        ret
sf_mod: ld    a,(B_MODE)
        and   0xFC
        ld    b,a
        ld    a,(SH_MD)
        or    b
        ld    (B_MODE),a
        ld    b,GA_PORT >> 8
        out   (c),a
        ret
sf_crt: ld    (SH_SHW),a
        ld    bc,0xBC0C
        out   (c),c
        inc   b
        out   (c),a
        ld    bc,0xBC0D
        out   (c),c
        ld    bc,0xBD00
        out   (c),c
        ret
; palettes C (upper, lower, the sprites') in level B, E = 0: min (colour, B), 1: max (0, colour - B)
sf_pal: ld    a,c                 ; x 96
        add   a,a
        add   a,c
        ld    l,a
        ld    h,0
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        add   hl,hl
        ld    a,e
        ld    de,sh_pal
        add   hl,de
        ld    c,b
        ld    ixh,a
        ld    de,SH_NP
        ld    b,94
        ld    a,1
        ld    (SH_PP),a
sp_1:   ld    a,ixh
        or    a
        jr    nz,sp_4
sp_2:   ld    a,(hl)              ; B bytes, two parts of a colour each
        and   15
        cp    c
        jr    c,$ + 3
        ld    a,c
        ld    ixl,a
        ld    a,(hl)
        inc   hl
        rrca
        rrca
        rrca
        rrca
        and   15
        cp    c
        jr    c,$ + 3
        ld    a,c
        rlca
        rlca
        rlca
        rlca
        or    ixl
        ld    (de),a
        inc   de
        djnz  sp_2
        ret
sp_4:   ld    a,(hl)
        and   15
        sub   c
        jr    nc,$ + 3
        xor   a
        ld    ixl,a
        ld    a,(hl)
        inc   hl
        rrca
        rrca
        rrca
        rrca
        and   15
        sub   c
        jr    nc,$ + 3
        xor   a
        rlca
        rlca
        rlca
        rlca
        or    ixl
        ld    (de),a
        inc   de
        djnz  sp_4
        ret

        include "ship_m.inc"
        include "cubedraw.inc"
        include "ship_t.inc"
sh_tin: incbin "ship_y.bin"
; the events: split line; 2, two palettes, 0, 0, 0, the next one's line .. 0: line 255's
sh_evs: defb  0, 2,0,0,0,0,255, 0,1,0,0,0,255, 0
sh_eve:

; ---- the doors, in the RAM
d_cod:  disp  D_RAM
d_low:  call  s_off               ; buffer 0's lower part -> buffer 1's
        ld    hl,0
        ld    a,8
db_3:   ld    de,0x0230
        push  hl
        add   hl,de
        ex    de,hl
        pop   hl
        ld    bc,0x0230
        push  hl
        ldir
        pop   hl
        ld    bc,0x0800
        add   hl,bc
        dec   a
        jr    nz,db_3
        jp    s_on
n_go:   ld    ixl,a               ; a step: A: q (tools/hwdoors.py), HL: the buffer's code
        ld    de,N_PR
        ld    bc,n_p1 - n_p0
        ldir
        ld    a,(N_PR)
        call  s_cfg
        ld    a,(N_PR)
        cp    0xC1                ; buffer 1's code is in bank 7 at 0xC000
        call  z,s_off
        ld    hl,(N_PR + 9)
        call  n_pat
        ld    hl,(N_PR + 3)
        call  n_jp
        ld    a,(N_PR + 2)
        ld    b,a
        ld    a,ixl
        cp    b
        jr    nc,ng_1
        ld    hl,(N_PR + 5)       ; the right half goes on in the second piece
        call  n_jp
        ld    a,(N_PR)
        ld    hl,N_PR + 1
        cp    (hl)
        ld    a,(hl)
        call  nz,s_cfg
        ld    hl,(N_PR + 11)
        call  n_pat
        ld    a,1                 ; as good as ready: what is left are the outermost columns on the right; the frame may begin meanwhile
        ld    (SH_RDY),a
        ld    hl,(N_PR + 7)
        jr    ng_2
ng_1:   ld    hl,(N_PR + 11)
        call  n_pat
        ld    hl,(N_PR + 5)
        call  n_jp
        ld    a,1
        ld    (SH_RDY),a
        jp    s_on
ng_2:   call  n_jp
        jp    s_on
n_jp:   ld    bc,80
        jp    (hl)
n_pat:  ld    a,ixl               ; the half ends where its column has left the screen
        add   a,a
        ld    e,a
        ld    d,0
        add   hl,de
        ld    e,(hl)
        inc   hl
        ld    d,(hl)
        ld    a,0xC9
        ld    (de),a
        ret
        include "door_t.inc"      ; bank, the second piece's, from which q on it is not needed; the left half, the right one, its second piece; the tables of ends
N_PR:   ds    13
        display "ship.asm: the doors' RAM ",/D,$ - D_RAM
        assert $ <= 0xA200
        ent
d_cde:

sh_cod: disp  SH_RAM
s_ev:   ld    a,(hl)
        inc   hl
        inc   hl
        inc   hl
        inc   hl
        or    a
        jp    z,bi_out
        push  hl
        push  de
        ld    hl,SH_LP + 2
        ld    de,PAL + 2
        ld    bc,30
        ldir
        pop   de
        pop   hl
        jp    bi_out
s_wout:  ld    sp,(G_ISP)          ; the frame interrupt's end
        pop   af
        ei
s_ret:  ret
s_wk:   ld    a,SHP_PAGE
        call  map_page
        jp    s_bg
s_cfg:  ld    (S_CFG),a
        jp    bank_in
s_off:  ld    a,OUT_PG
        ld    (W_ROM),a
        jp    b_rom
s_shp:  call  s_off
        call  c_shape
        jr    s_on
s_cpy:  call  s_off               ; 0xC000 -> 0x4000
        ld    hl,0xC000
        ld    de,0x4000
        ld    b,d
        ld    c,e
        ldir
s_on:   xor   a
        ld    (W_ROM),a
        jp    b_rom
; the next record of stream IY is unpacked: at least its longest behind (iy+12); its bank shows at 0x4000 (as light.asm's l_dec)
s_dec:  ld    a,(iy+14)
        call  s_cfg
        ld    a,(iy+9)            ; records left in this piece
        or    a
        jr    nz,sd_1
        push  iy
        pop   hl
        ld    e,(iy+10)           ; the next: page, address, how many
        ld    d,(iy+11)
        ld    (hl),1
        inc   hl
        ld    b,3
sd_0:   ld    a,(de)
        inc   de
        ld    (hl),a
        inc   hl
        djnz  sd_0
        ld    a,(de)
        inc   de
        ld    (iy+9),a
        ld    (iy+10),e
        ld    (iy+11),d
        ld    (iy+4),b
        ld    (iy+12),b
        ld    a,0x60
        ld    (iy+5),a
        ld    (iy+13),a
        ld    (iy+8),0x80
sd_1:   dec   (iy+9)
        ld    a,(iy+0)            ; all unpacked?
        or    a
        ret   z
        ld    l,(iy+12)           ; so far
        ld    h,(iy+13)
        ld    c,(iy+15)
        ld    b,(iy+16)
        add   hl,bc
        ld    (sd_lim + 1),hl
        ld    e,(iy+4)
        ld    d,(iy+5)
        scf
        sbc   hl,de
        ret   c
        ld    a,(iy+1)
        ld    (S_PAGE),a
        call  map_page
        ld    l,(iy+6)
        ld    h,(iy+7)
        push  hl
        pop   ix
        ld    l,(iy+2)
        ld    h,(iy+3)
        ld    a,(iy+0)            ; as up_step (unpack.inc): 1 a literal next, 2 after one, 3 after a copy
        cp    2
        ld    a,(iy+8)
        jr    z,sd_al
        jr    nc,sd_am
sd_lit: call  up_gam
        ldir
        call  sd_ful
        ld    c,2
        jr    nc,sd_out
sd_al:  call  up_bit
        jr    c,sd_new
        call  up_gam
sd_cpy: push  hl
        push  ix
        pop   hl
        add   hl,de
        ldir
        pop   hl
        call  sd_ful
        ld    c,3
        jr    nc,sd_out
sd_am:  call  up_bit
        jr    nc,sd_lit
sd_new: call  up_gam              ; msb + 1, 256 = the end
        dec   b
        jr    z,sd_end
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
        jr    sd_cpy
sd_end: ld    c,b                 ; 0: idle
sd_out: ld    (iy+8),a
        ld    (iy+0),c
        ld    (iy+2),l
        ld    (iy+3),h
        ld    (iy+4),e
        ld    (iy+5),d
        push  ix
        pop   hl
        ld    (iy+6),l
        ld    (iy+7),h
sd_pg:  ld    a,SHP_PAGE
        ld    (S_PAGE),a
        jp    map_page
sd_ful: ex    de,hl               ; -> no carry: DE has got to where it should
        push  de
sd_lim: ld    de,0
        or    a
        sbc   hl,de
        add   hl,de
        pop   de
        ex    de,hl
        ret
; a stream: its state, its data, where it writes, the last offset, bits, records left, the next piece, the next record, bank, the longest record
SH_SA:  defb  0,0
        defw  0,0,0
        defb  0x80,0
        defw  sh_cha,0
        defb  0xC4
        defw  SHA_L
SH_SB:  defb  0,0
        defw  0,0,0
        defb  0x80,0
        defw  sh_chb,0
        defb  0xC5
        defw  SHB_L
SH_PH:  defb  0
SH_SHW: defb  0x30                ; the shown picture: CRTC register 12
SH_LO:  defw  0                   ; the lower part: its address / 2, the high byte first
SH_SP:  defw  sh_scr
SH_SC:  ds    17                  ; the next picture's stream (as SH_SA)
        display "ship.asm: RAM ",/D,$ - SH_RAM," bytes of 400"
        assert $ <= 0xB690
        assert SH_PH >= 0xB640       ; (light.asm's part is still at work when this is set)
        ent
sh_cde:
        assert $ <= SHIP_D
        display "ship.asm: ",/D,$ - 0xC000," bytes, ",/D,SHIP_D - $," free"
        ds    SHIP_D - $,0
        incbin "ship_d.bin"
        assert $ <= 0x10000
