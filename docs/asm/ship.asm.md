# ship.asm - the title SPACE, the ship in front of five pictures, the doors

The title SPACE is followed by five still pictures in mode 0: hangar, planet, castle, machine and doors. A polygon ship flies in front of the hangar, the castle and the machine; a small ship made of sprites crosses the planet; a man made of sprites is in the hangar. At the end two door panels slide apart and show plain light, which leads to the big logo. This file is cart page 63: the main program, the frame's interrupt part, the unpacker that later parts keep using, and the program that runs the ready-made code of the doors.

- The part in the write-up: [Space journey](../WRITEUP.md#space-journey), notes in [DETAILS](../DETAILS.md)
- Converters: `tools/hwship.py` (pictures, shapes, script), `tools/hwdoors.py` (the doors' code)
- Siblings: [ship_m.inc](ship_m.inc.md) (drawing one shape), [ship_s.inc](ship_s.inc.md) (addresses), [cubedraw.inc](cubedraw.inc.md) (the polygon drawing), [ship_t.asm](ship_t.asm.md) (test build), [logo.asm](logo.asm.md) (the next part)

## How it works

**Two programs.** The main program (`m_go` to `m_end`) prepares things: it unpacks, copies and draws into hidden memory. The interrupt part (`s_fr`, once a frame at line 255) shows them. They talk through a few bytes at 0x9FF0-0x9FFE. The main program finishes a shape, stores the frame number at which it is due in `SH_NXT` and sets `SH_RDY`; `s_fr` compares `SH_NXT` with the frame counter `G_T`, switches the buffer when the time has come and clears `SH_RDY`. Fades, picture changes and the light come from a script (`sh_scr`) that `s_fr` works through alone, so the main program must have the pictures in place in time.

**A picture in two parts.** Lines 0-199 are 25 rows of 80 bytes. They exist three times: in the buffers at 0xC000 and 0x4000, and clean (without a ship) in RAM bank 7. Lines 200-255 are shown by the ASIC's split screen from the RAM under the kernel's ROM, where there are two places, 0x0000 and 0x0230. One place is on the screen while the next picture's lower part goes into the other.

**The ship.** [cubedraw.inc](cubedraw.inc.md) draws only the difference between the new shape and the last shape in the same buffer. Where the ship has left, it copies bytes from the clean picture in bank 7. For that the drawing needs a buffer at 0x4000 and bank 7 at 0xC000 at the same time: RAM configuration 0xC3 for buffer 0, 0xC1 for buffer 1, with both ROMs off. The drawing code itself lies in the RAM under the lower ROM.

**Unpacking in the background.** The next picture is unpacked into bank 6 while the present one is on. `s_bg` does a little of it every frame, after the music's work. It uses the same unpacker as the shapes (`sd_1`), which works on a 17-byte stream record at `IY`. There are three records: `SH_SA` (coordinates), `SH_SB` (edges, bands, the man) and `SH_SC` (the background job). The unpacker stops between two tokens as soon as the output has reached a limit, and goes on from there at the next call.

**The doors.** Buffer 0 always holds the panels moved by an even number of mode 0 pixels (2q), buffer 1 by an odd number (2q + 1). Two pixels are one byte, so from step to step each buffer moves by exactly one byte, and the bytes to write are always the same ones: those that differ from their neighbour. `tools/hwdoors.py` turns them into Z80 code, one piece for each byte column, from the middle outwards. The column pieces compute their screen address from a constant and `IXL` = q, so the same code serves every step. A half ends where its column has left the screen: `n_pat` writes a `ret` over the first column that is not needed. q only grows, so these `ret`s never have to be undone. The edges of the panels are 16 sprites that move one Amiga pixel every frame and hide what happens between two steps.

### The order of things

| Picture | Upper part | Lower part | Shown by |
|---|---|---|---|
| title | buffer 0, mode 1, no split | - | CRTC register 12 = 0x30 |
| hangar | bank 7 and buffer 1 (`m_cln`), later buffer 0 (`m_c0`) | 0x0000 | 0x10 |
| planet | buffer 0 only (`m_top`) | 0x0230 | 0x30 |
| castle | bank 7 and buffer 1, later buffer 0 | 0x0000 | 0x10 |
| machine | buffer 0 (`m_top`), then buffer 1 and bank 7 (`m_c17`) | 0x0230 | 0x30 |
| doors | buffer 0 (`m_unp` with configuration 0xC3), then buffer 1 (`m_bg2`) | 0x0000, copied to 0x0230 | 0x30 |

During a flight the shown buffer changes with every shape.

## Memory

| Address | What |
|---|---|
| 0x0000-0x3FFF, first 0x460 bytes of every 0x800 | lines 200-255: two places of 7 rows (writes reach the RAM through the ROM) |
| `SH_C1` 0x0460, `SH_C2` 0x0C60, `SH_T` 0x1500 | the drawing code and its tables, copied from `sh_c1`, `sh_c2`, `sh_c3` |
| `SH_NP` 0x1460 | 94 bytes: the next frame's palettes: upper, lower, sprites |
| `SH_UP` 0x14C0 | 32 bytes: the upper palette as it is now |
| 0x4000 | buffer 1 (0xC000 is buffer 0); a bank; or the ASIC's registers |
| bank 4, 5 from 0x6000 | the unpacked history and records of `SH_SA`, `SH_SB` |
| bank 6 | the next picture, unpacked, in columns; at the end the first piece of buffer 0's door code |
| bank 7 | the clean picture; for a moment the edges' sprites; at the end the first piece of buffer 1's door code |
| bank 5: 0x6000, 0x7000 | at the end: the second piece of buffer 0's door code; buffer 1's before it is copied to 0xA200 |
| 0xA000-0xB4FF (`C_TAB`) | three sets of edge tables while a ship flies (see [ship_s.inc](ship_s.inc.md)) |
| `D_RAM` 0xA000 | the doors' program (at most 0x200 bytes) |
| 0xA200 | first the phrase dictionary, then the second piece of buffer 1's door code (it ends before 0xB100) |
| `D_TMP` 0xB100 | a sprite's 256 bytes on the way to the ASIC; then the phrase unpacker |
| `D_SAV` 0xB200 | `SH_SA` put aside while `m_unp` borrows it |
| `SH_RAM` 0xB500 | the interrupt's exit, the unpacker, stream records, `SH_PH`, `SH_SHW`, `SH_LO`, `SH_SP` |
| `SH_LP` 0xBF60 | 32 bytes: the lower palette as it is now |
| below 0x9DFE | the main program's stack |
| 0xE000 (`SHIP_D`) | in the cart page: packed data; more in pages 65, 66, 67, 81, the doors' code in the unused ends of other pages |

Shared bytes:

| Symbol | Meaning |
|---|---|
| `SH_NXT` 0x9FF0 | frame at which the waiting shape is due |
| `SH_ST` 0x9FF2 | frame at which the man's next picture is due |
| `SH_AP` 0x9FF4 | where the bands' first pairs are (used by `m_rec`) |
| `SH_W` 0x9FF6 | frames from this shape or picture to the next |
| `SH_RDY` 0x9FF8 | not 0: a shape waits |
| `SH_LAT` 0x9FF9 | the most frames a shape came late |
| `SH_SR` 0x9FFA | not 0: a picture of the man waits |
| `SH_SS` 0x9FFB | the sprites that are on: 0 (0-7) or 8 (8-15) |
| `SH_MD` 0x9FFC | the screen mode |
| `SH_DR` 0x9FFD | not 0: the doors are at work; 2: move the edges |
| `SH_PP` 0x9FFE | not 0: the palettes at `SH_NP` are to be shown |

## Data formats

**Stream record** (`SH_SA`, `SH_SB`, `SH_SC`; 17 bytes, addressed through `IY`)

| Offset | What |
|---|---|
| 0 | 0: all unpacked, 1: a literal is next, 2: after a literal, 3: after a copy |
| 1, 2-3 | packed data: cart page, address |
| 4-5 | where the next unpacked byte goes |
| 6-7 | the last copy's offset, negated |
| 8 | the bit buffer |
| 9 | records left in this piece |
| 10-11 | the list of pieces: page, address, number of records, 4 bytes each. In `SH_SC` for the doors: page, address .., 0 |
| 12-13 | the next record; in `SH_SC` the point the job has been allowed to reach |
| 14 | the RAM bank (0xC4-0xC7) that is written, seen at 0x4000 |
| 15-16 | the longest record; in `SH_SC` the bytes a frame |

**Picture job** (`sj_hangar_u`, ..): page, address, 0xC6, bytes a frame. The code skips the bank byte and always uses bank 6. Pictures are stored in columns: 80 columns of 200 bytes (upper part) or 56 bytes (lower part).

**List for `m_unp`**: bank, address, then pieces (page, address), then 0. For `m_phr` the pieces are phrase numbers instead of LZ data.

**Shape records**: see [ship_m.inc](ship_m.inc.md).

**The man** (records in `SH_SB`): frames until the next picture; number of sprites; for each: x (2 bytes), y, 128 bytes with two pens each.

**Script** (`sh_scr`): frame (2 bytes), command, a, b, c.

| Command | a | b | c |
|---|---|---|---|
| 1: palettes | which (96 bytes each at `sh_pal`: upper, lower, 15 sprite inks, 2 unused) | level 0-15 | 0: min(colour, level); 1: max(0, colour - level) |
| 2: picture | CRTC register 12 | lower part 0 or 1; + 128: mode 1 | line from which the second palette is used; 0: none |
| 3: light | level of ink `D_LIGHT` | - | - |

A frame of 0xFFFF ends the script.

**Events** (`sh_evs`, copied to `E_BUF` + 1; read by `b_int` in bobs.asm): the split line, then six bytes an event: type, a flag for `s_ev`, three unused bytes, the next event's line. The first event (line 1) does nothing. The second is switched between type 2 and type 0 (none) by the script; its line is `E_BUF` + 7.

**Door record** (`n_p0`, `n_p1` in `door_t.inc`, 13 bytes): bank of the first piece; bank of the second piece; the q from which the second piece is not needed; address of the left half; of the right half; of the right half's second piece; the table of ends for the left half; for the right half. A table of ends has one word for each q: where the `ret` goes.

**Phrases**: at 0xA200 three tables of 256 bytes: the entry into the chain of `ldi`, the phrase's address low, its address high; then the phrases. The packed stream is one byte a phrase. Number 255 is the end; its entry is 51, behind the chain.

## Routines

### Main program

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `m_go` | jumped to by light.asm, all black | - | Sets the stack and the page, puts `s_fr` and `s_wk` into the frame interrupt (`wf_nc`, `wf_wc`, `wf_pg`), waits until `SH_PH` is 0, then runs the whole part |
| `m_end` | the last door step is on | - | Restores `SH_SA`, unpacks the logo into bank 6, waits for `SHT_END`, jumps to `LOG_ORG` in page `LOG_PAGE` |
| `m_beg` | - | all | Puts light into byte columns `D_L` to `D_R` - 1 of buffer 0 and of the lower part, then falls into `m_bg2` |
| `m_bg2` | - | all | Copies buffer 0 to buffer 1 and (`d_low`) the first lower part to the second |
| `db_1` | HL address, C rows | HL, C, A, B, DE | Fills the light columns in C rows of 8 lines |
| `m_nxt` | `SH_SC` | AF, HL, DE, BC | If the background job is idle and its list has another piece, starts it; the output address goes on |
| `m_phr` | HL list | HL behind it | Unpacks a list of phrase pieces at once |
| `p_go` | A page, IX packed, DE output | DE | In RAM at `D_TMP`: maps the page, unpacks phrases until number 255, maps page 63 again |
| `m_sav`, `m_res` | - | HL, DE, BC | `SH_SA` to `D_SAV`; back |
| `m_unp` | HL list | HL behind it; `SH_SA` lost | Unpacks a list of LZ pieces at once |
| `m_edg` | the edges' pictures in bank 7 | all | Switches all 16 sprites off, gives them their y positions, copies 16 x 256 bytes through `D_TMP` |
| `m_run` | HL frame of the first shape, B shapes | all | For each shape: `m_nxt`, `m_rec`, `m_drw`, then waits until it is on the screen |
| `m_job` | HL job | AF, DE, HL | Starts a background job into bank 6. Byte 0 is written last, because the interrupt may come in between |
| `m_wai` | - | AF | Waits until the background job is over |
| `s_bg` | - | AF, BC, DE, HL, IX, IY | One frame's share of the background job. Saves `S_PAGE` and `sd_lim`, since the main program may be in the unpacker too |
| `m_low` | HL job, DE 0 or 0x0230 | all | Unpacks a lower part and copies it into place DE |
| `m_lwt` | DE place | all | The same when the job already runs |
| `m_top` | HL buffer | all | Copies the 25 rows in bank 6 to HL |
| `m_col` | DE column, HL screen, IXL rows | DE behind it | One column of bytes, 8 lines a row |
| `m_cln` | HL job | all | Unpacks an upper part, copies it into bank 7 column by column through the page `C_SN`, then into buffer 1 |
| `m_c0` | - | BC, DE, HL, AF | Bank 7 to buffer 0 |
| `m_c17` | - | BC, DE, HL, AF | Buffer 0 to buffer 1 to bank 7 |
| `m_man` | - | all | The man's next picture into the 8 sprites that are off, one a turn of `mn_1`; unused ones get y >= 256 |
| `m_asi` | C sprite | DE = its register block | Puts the ASIC's registers at 0x4000 and clears `S_CFG` |
| `m_ram` | - | AF, BC | Bank 5 back at 0x4000 |
| `m_tin` | - | AF, BC, DE, HL | The small ship's four sprite pictures into sprites 0-3 |

`m_til`, `m_drw`, `m_tab` and `m_rec` are in [ship_m.inc](ship_m.inc.md).

### Interrupt part (page 63, ASIC at 0x4000, interrupts off)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `s_fr` | called every frame through `wf_nc` | all | First time: CRTC register 2 back to 46 (`hs_mv`), RAM code, events, 40 characters a row, sprites off, black. Then every frame: mode, palettes, lower part, buffer change, man, small ship, door edges, script |
| `sf_up` | - | AF, BC, DE, HL | Inks 1-15 of the upper palette again, if a second palette is in use |
| `sf_shp` | `SH_PP` not 0 | AF, BC, DE, HL | Shows the palettes made in the last frame |
| `sf_rmi`, `sf_rmo` | - | A, B | Lower ROM in; out, so that 0x1460-0x14FF can be read |
| `sf_edg` | `G_T` | AF, BC, DE, HL | Door edges: x = 296 - 2n for sprites 0-7, 280 + 2n for 8-15, n = frames since `D_OPEN`, 0 to `D_LAST` |
| `sg_2` | HL sprite registers, DE x | HL + 64 | Eight sprites at x, magnified x4, y2 |
| `sf_mod` | `SH_MD` | A, B | Writes the screen mode to the Gate Array and `B_MODE` |
| `sf_crt` | A CRTC register 12 | BC | Shows that buffer; register 13 = 0 |
| `sf_pal` | C palettes, B level, E rule | all | Makes 94 bytes at `SH_NP` for the next frame and sets `SH_PP` |

### In RAM from `D_RAM` (doors)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `d_low` | - | all | Copies the lower part at 0 to 0x0230, ROMs off |
| `n_go` | A = q, HL = `n_p0` or `n_p1` | all; `SH_RDY` = 1 | One step of the doors |
| `n_jp` | HL code | - | BC = 80, then jumps to the ready-made code |
| `n_pat` | HL table of ends, IXL = q | AF, DE, HL | Writes the `ret` that ends the half at this q |

### In RAM from `SH_RAM`

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `s_ev` | HL behind the event's type | HL + 4 | Raster event: with the flag set, inks 1-15 of the lower palette; leaves by `bi_out` |
| `s_wout` | - | - | The frame interrupt's end: stack back, `pop af`, `ei`, `ret` |
| `s_ret` | - | - | A plain `ret` (used as an empty hook by later parts) |
| `s_wk` | called through `wf_wc` | - | Maps page 63 and runs `s_bg` |
| `s_cfg` | A RAM configuration | AF, BC | Notes it in `S_CFG` and sets it |
| `s_off`, `s_on` | - | AF, BC | Both ROMs out; in again (`W_ROM` tells the interrupt) |
| `s_shp` | - | all | `c_shape` with the ROMs out |
| `s_cpy` | - | AF, BC, DE, HL | 16 KB from 0xC000 to 0x4000 with the ROMs out |
| `s_dec` | IY stream | the record at (iy+12) | Opens the next piece if this one has no records left, then `sd_1` |
| `sd_1` | IY stream | - | Unpacks until the output is at least the longest record behind the next record |
| `sd_ful` | DE output | no carry: at the limit | Compares with the operand of `sd_lim`; keeps HL and DE |

## Inner loop

The phrase unpacker, at `D_TMP`. A chain of 24 `ldi` stands at `p_c`; a phrase of n bytes enters it 24 - n instructions from its end.

```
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
```

The number read through `IX` indexes three pages. The first gives the low byte of the jump, so `p_c` must be at the start of a page. The other two give the phrase's address in HL. `DE` is the output throughout. This costs 27 NOPs, the `jp p_1` at the chain's end 3 more, and every byte 5 (`ldi`). `docs/DETAILS.md` gives 16 NOPs a byte on average.

A column of door code, as made by `column` in `tools/hwdoors.py`: `ld a,low` / `sub ixl` (left half; `add a,ixl` in the right one) / `ld l,a` / `ld h,high`, 7 NOPs. Then for each byte `ld (hl),d`, `ld (hl),e`, `ld (hl),a` or `ld (hl),b` (2 NOPs; B is 0, because BC = 80) or `ld (hl),n` (3 NOPs). One `set` or `res` on H (2 NOPs) goes to another of the 8 lines, `add hl,bc` (3 NOPs) to the next row. The lines of a row are visited in an order that changes few bits of H. Only the low address byte takes q into account: the base is chosen so that no carry can happen.

## Interrupts and timing

- The main program can be interrupted anywhere. twist.asm's `w_fr` starts the music, calls `s_fr` (interrupts off), builds the music's next lists, then calls `s_wk` with interrupts on. After that it restores page, bank and ROMs from `S_PAGE`, `S_CFG` and `W_ROM`. The main program sets these before it changes the hardware.
- Interrupt mode 2 is on since spl.asm; with the lower ROM out, 0x0038 is picture data.
- `s_fr`'s first call does `hs_mv` before the copies: the frame's sync is 17 lines away, the copy takes 30.
- A fade level is computed one frame ahead: the script's command 1 runs a frame before its time, `sf_shp` shows the result.
- The split line is 199, so line 200 is the first of the lower part; in the title it is 0.
- Doors: a step every 2 frames, `D_STP` (74) steps. `docs/DETAILS.md`: a step takes at most 25,600 NOPs, and 26,000 to 27,000 are free. `n_go` sets `SH_RDY` before the last piece, the outermost columns on the right, is written: the frame may begin meanwhile.
- `md_2` waits without `halt`, so no time is lost when a step ends just behind a frame's interrupt.

## Self-modifying code

| Place | Patched by | With |
|---|---|---|
| `wf_pg`, `wf_nc`, `wf_wc`, `w_out` + 1 (twist.asm) | `m_go`, `s_fr` | this part's page, frame routine, background routine, exit |
| `bi_top` + 1 (bobs.asm) | `s_fr` | `s_ev` |
| `sd_lim` + 1 | `sd_1`, `s_bg` | where the unpacking stops |
| `sd_pg` + 1 | logo.asm, end.asm | the page to come back to |
| `p_j` + 1 | `p_1` | the entry into the chain |
| the doors' code | `n_pat` | a `ret` where the half ends |

## Traps

- While the ASIC is at 0x4000 in the main program, `S_CFG` must be 0. Otherwise the frame's interrupt puts the bank back there, and what is meant for the ASIC goes into RAM. `m_asi` does this.
- The kernel's `up_start` / `up_step` belong to the music. A background job needs its own stream, as `SH_SC` here.
- The music's pieces fill banks 4 and 5 from 0x4000 on, up to 0x5FE6 for a while. The histories therefore start at 0x6000.
- `w_out` + 1 and `bi_top` + 1 may be changed only when the RAM code is there: the raster interrupts leave through them too.
- `SH_RAM` is overwritten while light.asm's part there is still in use. `SH_PH` lies behind that part (assert `SH_PH` >= 0xB640).
- Reads at 0xC000 and below 0x4000 see the ROMs. Copies out of the buffers need `s_off`.
- Asserts: the doors' RAM code ends below 0xA200, the RAM part below 0xB690, the program below `SHIP_D`; the end entry of the phrase chain is at + 51.
- logo.asm and end.asm use the RAM code here (`s_cfg`, `s_shp`, `s_dec`, `s_ret`, the stream records). `build_hw.sh` takes their addresses from this file's symbols.
