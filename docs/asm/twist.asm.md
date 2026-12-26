# twist.asm - the twist scroller: a new screen address in every line

A ribbon with letters twists and scrolls upwards at 50 Hz behind a half transparent statue. Nothing is drawn: each of the 200 lines of the field is one of 386 ready lines in RAM, picked by the split screen. See [the write-up](../WRITEUP.md#twist-scroller); converter and model: `tools/hwtwist.py`. The part before is [toilet.asm](toilet.asm.md); [torus.asm](torus.asm.md) follows, and the next parts go on using the frame interrupt made here.

## How it works

**Everything a line shows depends on two numbers**: its angle (45 phases) and the text's row there (one of ten patterns). So all different lines are unpacked into screen RAM once. A line's visible part is 52 bytes, with 14 black ones on each side. The black ends are shared between neighbours, so lines are only 66 bytes apart: 31 fit into a block of 2 KB, eight blocks into each 16 KB screen.

**A line for each scan line.** The Plus has one split line register, one split address and a soft scroll. The loop `fl_3` rewrites all three in every line: split line = this line (it takes effect on the next), address = the wanted line's address, scroll = what makes the CRTC show the right raster of the character row. The raster chooses the 2 KB block. The scroll value is (block - scan line) modulo 8 in bits 4-6: the table gives block * 16, and the unrolled loop subtracts its own number * 16.

**The phase** is the sum of two sines. C and B are places in the same 256-byte sine table. C moves by one or two a line (`st_0` is patched), B by one every second line. A second table divides the sum by 4.

**Tables make the lookup short.** Each pattern has a page: the address's high bytes at 0-44, the low bytes at 64-108, block * 16 at 192-236. After the first lookup `SET 6,L` and `SET 7,L` reach the other two. The text is a list of page numbers, one for two lines. Scrolling the text means starting one byte further in that list.

**The statue** has to be in front, since a line comes whole from one address. It is 16 sprites, magnified 4 x 4. Only every other pixel is set. In every other frame `w_flip` moves all sprites by one of their pixels, into their own gaps. The eye mixes both: half transparent.

**Time.** The field's loop takes the CPU for about two thirds of a frame. Work of varying length (unpacking music, writing captions) runs in the foreground, `w_go`, and may fall behind and catch up. The interrupt only counts how many unpacking steps are due (`W_PN`).

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000, page `TWI_D` | 0x700 (`TWI_CODE`) | this file; then the data; `TOR_ORG` = 0xF000 is `torus.asm` |
| `W_HORG` = 0x9800 | to 0x9AFF | the frame interrupt and its variables |
| `W_FORG` = 0x9B20 | to 0x9D7F | the foreground loop, captions |
| `W_TAB` = 0xA000 | 10 pages | one page for each pattern |
| `W_SIN` = page 0xAA | 256 | the sine; page 0xAB: sum of two sines -> phase 0-44 |
| `W_TXT` = 0xAC00 | `TWI_TABN` - 0xC00 | the text's rows, as page numbers |
| `W_CEL` | 9 x `TWI_W` | a caption's cell |
| `W_ORG` | up to 0xB690 | `w_par` and the field's loop |
| 0xC000, 0x0000 | 248 and 138 lines | the ready lines, from byte 14 on |
| 0x4000 | | captions, the rules; empty rows from 0x4280 on, for `torus.asm` |
| bank 0xC7 (`CBANK`) | | unpacked caption cells |
| bank 0xC6 (`BANK`) | | scratch for unpacking at the start |

Variables: `W_SW` inks to set at the next line 255 (1 = all blue, 2 = the ribbon's); `W_MB` music is being made; `W_FG` the foreground runs; `W_PN` unpacking steps due; `W_CP` the next caption; `W_ROM` 0x0C if the foreground has the ROMs out; `W_TP`, `W_AB`, `W_ST` the numbers for the next field: text pointer, start of the sines, opcode of the second step.

## Data formats

- **`TWI_ATT`**: 5 bytes a sprite: X, Y (words), magnification.
- **`TWI_INK`**: 16 inks. **`TWI_FAD`**: 33 levels of 16 words: ink 0 and border, then the sprites' 15 inks.
- **`TWI_CAP`**, the captions: time (word), number of cells; for each cell: screen address (word), width in bytes with bit 7 = make it white, address of the cell in the bank (word, 0 = clear). End: time 0xFFFF. A cell is 9 lines of that width.
- **`TWI_CEL`, `TWI_L0`, `TWI_L1`, `TWI_STA`, `TWI_TAB`**: packed: cells, lines for 0xC000 and 0x0000 (52 bytes each), the statue (two sprite pixels a byte), the tables.

## Routines

### In the cart page

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| start (0xC000) | - | - | installs the interrupt, unpacks and places all data, starts the field, jumps to `w_go` |
| `wi_z` | HL | A, BC, HL | clears 16 KB |
| `wi_4` | HL, BC = bytes | A, BC, HL | clears BC bytes with `LD (HL)` |
| `wi_l` | HL = packed, A = lines, IY = first place | all | unpacks lines and spreads them, 31 to a block |

### The frame interrupt (`W_HORG`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `w_out` | - | returns from the interrupt | SP from `G_ISP`, POP AF, EI, RET |
| `w_fr` | BC, HL on the stack | - | line 255: music lists, time, inks, sprites, then music making with interrupts on |
| `w_lev` | A = level 0-32 | BC, DE, HL | ink 0, border and the sprites' inks of that level |
| `wf_new` | A = `W_SW` | BC, DE, HL; `W_SW` = 0 | sets all inks |

### Foreground and captions (`W_FORG`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `w_go` | - | - | loop: unpacking steps that are due, then captions; goes to `TOR_ORG` at its time |
| `w_cap` | `G_T`, `W_CP` | carry: none was due; all | writes the caption cells that are due |
| `w_flip` | `G_T` | A, C | X of all 16 sprites, + 4 in odd frames (`twi_f.inc`, unrolled) |

### The field (`W_ORG`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `w_par` | `G_T` | `W_TP`, `W_AB`, `W_ST`; A, BC, DE, HL | the numbers of the field after the next flyback |
| `fld` | from `bi_top`, HL on the stack | ends in `bi_out` | the 200 lines, with interrupts off |

## Inner loop

The part of a line that is the same in all eight unrolled copies. C, B = places in the sines, D = the pattern's page, E = the line:

```
        ld    h,W_SIN             ; the phase: two sines (13)
        ld    l,c
        ld    a,(hl)
        ld    l,b
        add   a,(hl)
        ld    l,a
        inc   h
        ld    l,(hl)
        ld    h,d
        ld    a,e                 ; the next line's address, its raster in that row of characters (31)
        ld    (ASIC_SPLT),a
        inc   e
        ld    a,(hl)
        ld    (ASIC_SSA),a
        set   6,l
        ld    a,(hl)
        ld    (ASIC_SSA + 1),a
        set   7,l
        ld    a,(hl)
        sub   LN * 16
```

| Part | NOPs |
|---|---|
| the pattern's page from the text (even lines: `EXX`, read, `EXX`) or a delay as long (odd lines) | 7 |
| phase: two sines added, then the table behind the sine | 13 |
| split line, address high and low, scroll value, step of C and B | 31 |
| waiting, so that the scroll is written in the border | 6 |
| `LD (ASIC_SSCR),A` | 4 |
| three NOPs, or in the eighth copy the jump back | 3 |
| together | 64 |

The eighth copy has `DEC IXL` in place of two of the waiting NOPs and `JP NZ` in place of the last three. 25 turns of 8 copies give 200 lines.

## Interrupts and timing

- **`fld` replaces the end of the raster interrupt at line 1.** `FL_W1` delays its start so that the writes fall at the right characters. Interrupts are off during the whole field, so everything in it is counted. At the end the split is set to the captions' screen at 0x4000, and the raster event that used to do this is skipped (6 bytes).
- **`w_fr`** starts the music first, at the same line in every frame. It may interrupt itself: as in `toilet.asm` it looks at where SP was. A nested one skips all work and does not count `G_T`.
- A nested interrupt must put back the view of 0x4000 (`R_CUR`, at `wf_8`), or the interrupted code would read ASIC registers for RAM.
- `w_par` works out the numbers for time `G_T` + 2: the field after the next flyback.
- While the setup runs (`W_FG` = 0) the interrupt does the unpacking and the captions itself.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `st_0` and the same place in the seven other copies | `fld` | second `INC C` or NOP, in all eight copies |
| `bi_bo` + 1 | `w_lev` | the border's colour |
| `bi_bo` + 6 | start | `JP fld`; the next part has to restore the old bytes |
| `bi_fr` - 2, `bi_hk` + 1 | start | exit and line 255 routine |
| `wf_pg`, `wf_nc`, `wf_wc`, `w_out` | later parts | the interrupt's cart page, its routine for new inks, its work after the music, its exit |

## Traps

- Every path through a copy must have the same length in time, and all eight copies the same length in bytes: the patch addresses are `st_0` + n * (`st_1` - `st_0`).
- The scroll must be written in the border. Inside the line emulators disagree on when it counts.
- `W_TAB` has to be at 0xA000: the text's rows hold page numbers from 0xA0 on.
- Before calling `up_step` the foreground copies `U_PAGE` and `U_BANK` to `S_PAGE` and `S_CFG`. The interrupt puts back what these two say.
- `w_go` tests `U_PH` with interrupts off: the interrupt adds to `W_PN` too.
- Clearing a screen with `LDIR` would read the ROM; `wi_4` does not.
- The later parts patch four places here. Moving `wf_pg`, `wf_nc` or `wf_wc` is safe only because they are exported by name (`twi_s.inc`).
