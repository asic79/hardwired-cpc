# cube.asm - the cube that sprays the logo

A lit, hollow cube turns in the lower half of the field. Every frame a dot leaves its front face, a hole appears for every fifth of them, and the dot flies in 32 frames to its pixel of the logo in the upper half. This file draws the cube (25 Hz), the dots (50 Hz) and prepares all tables.

See also: [the part in the write-up](../WRITEUP.md), [the working notes](../DETAILS.md), the converter `tools/hwcube.py` (corners, bands, the generated line code `cub_l.inc`, a model), [torus.asm](torus.asm.md) (jumps here), [twist.asm](twist.asm.md) (its frame interrupt goes on), [blur.asm](blur.asm.md) (the next part).

## How it works

**Two areas.** The strip (lines 8-103) has the logo and the dots. It exists once and is drawn by the frame interrupt. The cube (from line 104 on) has three screens; the main program works up to two pictures ahead. A split screen puts one below the other.

**The turn.** 45 poses, one every second frame. The projected corners, the edges and the visible faces are data. Multiplications are needed only once: before the part begins, `slopes` works out the steps of all edges and `hol_1` the places of all holes.

**One pass across all faces.** Between two neighbouring corner heights (a *band*) the same edges cross every line, in the same order. The converter lists for each band its 2, 3 or 4 borders and the colours between them. The line code fills from border to border: whole bytes of one colour, then one byte of two colours from a pattern table. So each byte is written once and nothing is cleared separately. Beyond the last border the line goes on in blue as far as the old picture on that screen reached. `blue` does whole lines that only the old picture had.

**Holes by AND.** A hole shows the inside of the wall behind it. All holes are in the face that has pen 3 (both bits set). An AND with a prepared mask leaves pen 1, 2 or 0. The list of a pose has an address and a mask for each hole, and `holes` pops them two by two. The first n entries of the list are the holes that exist so far.

**Dots: a ring of 32 x 32 places.** When a dot starts, `launch` works out all its places: address and mask, 4 bytes each. Then each frame only removes every flying dot at its place k and sets it at k + 1. The dots' slots follow each other by age, so the walk through the ring has a constant step of 124 bytes, and 31 unrolled steps are entered at a computed point.

**Below the strip a dot is a sprite.** Drawing over the cube would damage it. So `launch` gives each dot one of the 16 sprites for 16 frames, and writes x and y for each of these frames to two tables. In the ring such a place has the mask 0, which changes nothing.

**Interrupts while SP reads the holes.** An interrupt pushes two words over the list. These are always the last two words popped, and they are still in two of the registers HL, BC, DE. `c_out` works out from the position in the list (modulo 6) which two, and pushes them back.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000, cart page `CUB_PAGE` = 70 | 16 KB | this file; the beginning, `dots`, `launch`, `c_sw`, `c_spr` run here; the data from `cd` on |
| 0xC000 + 54, 0xC000 + 1078, 0x0000 + 54 | | the cube's three screens (0, 1, 2) |
| 0x0000 + 1024 | | the strip (`STRIP` = CRTC address 0x0200) |
| `C_LOW` 0x9B30 .. 0x9D7F | | what the interrupts need in RAM: `c_dot`, `c_ink`, `c_out`, the variables |
| `C_ORG` 0xA000 .. 0xA9FC | | the drawing code: `c_go` .. `holes`, the line code of `cub_l.inc` |
| `SPR_SP` 0xA9FD, `SPR_N` 0xA9FF | 2, 1 | SP while sprites are set; how many sprites have their pixel |
| `VTX` 0x9500 | 22, then the bands | the picture's record |
| `SPX` 0xBC00, `SPY` 0xBD00 | 256 each | 16 frames x 16 sprites: x in mode 1 pixels, y (`SPR_NO` = 250: not seen) |
| `BLANK` = CRTC address 0x1140 | | empty rows, for lines 200-207 |

Only while the holes are worked out (the drawing code is copied over them afterwards):

| Page | What |
|---|---|
| `CSQ` 0xA0-0xA3 | i * i / 4 for i = 0-511: two pages low, two high |
| `CLN` 0xA4, 0xA5 | the address of the box's line: low, high |
| `CUT` 0xA6-0xA9 | for each u: x at v = 0, what v adds to x, the same for y |

Bank 0xC7:

| Page | What |
|---|---|
| `RING` 0x40-0x4F | the ring of dots |
| `CP_C7` (0x50) on, entries 0-127 | one page for each pair of colours: the byte with the border at x |
| `CP_EDG` (0x50) on, entries 128-215 | one page for each edge: its x in every line |
| `CP_LLO` (0x59-0x5E), entries 128-215 | the lines' addresses, two pages for each of the three screens |
| `CP_XB` (0x5E), entries 0-127 | - (x / 4) |
| `CP_KEEP` (0x5F) | the mask of the pixels from x on in its byte |
| `CP_REC` (0x60, 0x61) | 65536 / n |
| `CP_SLO` (0x62, 0x63) | the strip's 96 lines: address low, high |
| `CP_SX` (0x64, 0x65) | x / 4; the pixel's mask |
| from 0x66 on | lists of holes, 3 pages a pose |
| `SLOPES` 0x7E00-0x7FFF, then `SLOPE2` page 0x96 | the edges' steps, pose after pose |

The converter gives out places for hole lists in this order: 21 in bank 0xC6 (from 0x4000 on), 8 in bank 0xC7, 4 in the main RAM from 0xAA00 on.

## Data formats

**A pose** (at `CD_POSE_O`; a line of the cube has the number 128 + y):

| Bytes | What |
|---|---|
| 0-15 | 8 corners: x, line |
| 16, 17 (`V_Y`) | first line, line after the last |
| 18, 19 | the same for the picture that is on that screen (three pictures ago) |
| 20 (`V_BANK`), 21 (`V_PAGE`) | where the list of holes is; page 0 = no holes |
| 22 | length of the bands' part, with its end mark |
| .. (`V_BND`) | the bands, then 255 |
| .. | how many edges; for each: upper corner x 2, lower corner x 2 |

**A band:** 2 x corner + 1 (its line ends the band), number of borders, first byte to write, 24 - the last one; then for each border [the colour byte before it, not for the first], the edge's page, the pattern's page.

**Parameters of a pose with holes** (19 bytes, at `CD_PAR_O`, through IY): x of the face's corner, change along u, along v, along both; the same for y; the limits u0, u1, v0, v1 of the back wall as seen; the widths beside it; bank, page of the list; what to add to a line address's high byte for the screen (0, 4, 0x40).

**A list of holes:** pairs of 6 bytes: address 1, mask 1, mask 2, address 2; a single last hole has 3 bytes.

**The ring:** 32 slots of 128 bytes; a place is address low, high, mask, unused.

**Others in `cd`:** `CD_PENS_O` (byte left, byte right for each pair), `CD_SPOT_O` (u, v of 255 holes), `CD_FADE_O` (51 levels of 3 inks), `CD_LOGO_O` (40 lines of 20 bytes, 1 bit a pixel), `CD_DOT_O` (x, line where each dot starts).

## Routines

### The beginning (runs once, in the page)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| (start) at 0xC000 | torus.asm jumps here | goes to `c_go` | waits for frame 8797, takes over the hooks, clears screens, makes all tables |
| `hol_1` | IY = a pose's parameters | - | loop: one pose's list of holes |
| `slopes` | `CD_POSE_O`, `CP_REC` | all but IY | the step of every edge that is not level: (x2 - x1) / lines, 8.8 |
| `ci_l` | HL = first line's address, D = page | D + 2, HL, A, E | 88 line addresses to the entries from 128 on |
| `ci_ln` | HL | HL = one line down, A | rows are 80 bytes |
| `keep` | E = x | A = the mask of the pixels left of x & 3; B | |
| `ci_z` | HL = start | HL, AF, BC | clears 16 KB |
| `wall` | C = u, B = v, IY | A = 4 x pen of the wall behind; D, E, H, L | back wall if inside its limits, otherwise a side wall by comparing two products |
| `mu` | A, C | A = A * C / 256, rounded; DE, HL | by quarter squares |
| `sides` | IY | the pages `CUT` | the part of the hole's place that depends on u only, for 63 values (loop `sd_1`) |
| `place` | C = u, B = v | B = x, A = y | the rest: one signed product for each axis |

### In the frame interrupt

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `c_sw` | from `wf_nc`, line 255, ASIC page in | AF, BC, DE, HL | the first time: events and hooks. Then `c_spr`, the strip's address, the next picture if it is due, the cube's inks for the fade |
| `c_spr` | `G_T`, `SPR_N`, `C_GO` | AF, BC, DE, HL | first 16 frames: one sprite's pixel each. Then this frame's 16 places from `SPX`, `SPY`. After `CUB_F_OUT`: all off |
| `c_dot` | from `wf_wc`, after the music | - | maps this page, goes to `dots` |
| `dots` | `G_T`, `C_GO` | all registers; the bank is out, both ROMs in | moves the flying dots, starts a new one |
| `do_j` | DE = an address in `do_s`, HL = place in the ring, BC = 118 | AF, DE, HL | jumps into the 31 unrolled steps |
| `target` | `C_LP`, `C_LX`, `C_LM`, `C_LB` | B = x, C = line in the strip; AF, DE, HL | the logo's next set pixel |
| `launch` | D, E = start (x, line), B, C = end, HL = 128 bytes in the ring | both register sets, IX | a dot's 32 places and its sprite's |
| `sp_at` | `G_T`, `C_SLOT` | DE = the sprite's place in `SPY` for the next frame, B = 16 | |
| `sp_no` | DE, B from `sp_at` | A, B, DE | no sprite in the B frames that are left |
| `c_ink` | from `bi_bo` + 6 at the end of a kind 2 event; the event pointer is on the stack | goes to `bi_out` | line 1: the next inks are the cube's; line 105: split to empty rows at 199, the next inks are white |
| `c_out` | `G_ISP`; the end of every interrupt | - | returns, and mends the list of holes if SP was in one |

### The drawing (at `C_ORG`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `c_go` | `C_Q`, `C_T` | - | the main loop: one picture; at the end jumps to blur.asm |
| `edges` | IX -> number of edges, their corners; `C_SL` | IX behind them, `C_SL` moved on | fills one page an edge: x of every line |
| `paint` | IX = bands, E = first line | all but IY | the bands, one after the other (`band`), by the code for 2, 3 or 4 borders |
| `L2_set`, `L3_set`, `L4_set` | HL = the band behind its number of borders, A = its last line + 1, E = line | come back to `band` | generated: patch a band's numbers into the line code, then run it |
| `blue` | E = first line, A = line after the last | AF, D, E, HL | clears 25 bytes in each |
| `holes` | A = how many, `V_PAGE` | all but IY | cuts them |

## Inner loop

**A line** (generated, for n borders). E = the line + 128, HL = where to write, IXL = low byte of the line's address. For each border: x from the edge's page; the distance to its byte from `CP_XB`; from that the operand of a `jr` into 24 x `ld (hl),a / inc l` (3 NOPs a byte); then the border's byte from the pattern's page. If the border falls into the byte that was written last, the code instead puts the new colour in only from x on (`CP_KEEP`). A line never crosses a page, so `inc l` is enough.

**The holes**, a pair at a time, eight pairs unrolled:

```
ho_7:   dup   8
        pop   hl
        pop   bc
        ld    a,(hl)
        and   c
        ld    (hl),a
        pop   de
        ld    a,(de)
        and   b
        ld    (de),a
        edup
```

| Lines | NOPs | What |
|---|---|---|
| `pop hl`, `pop bc` | 6 | the first address, both masks |
| `ld a,(hl)`, `and c`, `ld (hl),a` | 5 | the first hole |
| `pop de` | 3 | the second address |
| `ld a,(de)`, `and b`, `ld (de),a` | 5 | the second hole |

19 NOPs a pair, 9 bytes of code. `ho_j` enters the block so that the first round does the pairs modulo 8. HL, BC and DE keep what was popped: `c_out` needs that.

**An edge** costs 7 NOPs a line: `ld a,h`, `ld (bc),a`, `inc c`, `add hl,de`, entered so that the right number of lines is left.

## Interrupts and timing

- A frame's interrupt takes about 8800 NOPs (music 5000, dots 3400, sprites 400), a picture 20,600, up to 23,400 where there are most holes and no dot flies (docs/DETAILS.md). Two frames have 39,936, so nothing else fits.
- `C_Q` counts the finished pictures (at most 2). `c_sw` shows the next when `G_T` reaches `C_TT`, then adds 2 to `C_TT`. `C_LATE` counts those that came late.
- The sprites are set at the end of the picture from tables that `launch` wrote a frame earlier. A dot's first place is therefore never shown, and must be below the strip. After 16 frames its sprite belongs to a younger dot; if it is still below the strip then, it is not seen until it reaches it.
- `c_spr` moves SP into `SPX` and `SPY`; interrupts are off there (`w_fr` enables them later).
- Raster lines: 1 (inks), 10 (split at 103 to the cube), 105 (its inks, split at 199 to empty rows), 201 (split at 207 to the captions), 214, 255.

## Self-modifying code

| Operand | Patched by |
|---|---|
| `wf_pg`, `wf_nc`, `wf_wc`, `w_out` + 1 (twist.asm) | the beginning: this page, `c_sw`, `c_dot`, `c_out` |
| `bi_bo` + 6 (a jump to `c_ink`), `bi_md` + 1 = 0x81 (mode 1; bobs.asm) | `c_sw`, the first time |
| `E_BUF` + 10, + 11 | `c_sw`: the shown screen's address |
| `L2_t`, `L3_t`, `L4_t`, `bl_l` | `c_go`: the page of the screen's line addresses |
| all numbers of a band in the line code, `b_sc` | `L2_set` .., `b_no`, `paint` |
| `e_n`, `e_pg`, `e_x`, `e_jp` | `edges` |
| `bl_e`; `ho_j`, `ho_sp` | `blue`; `holes` |
| `co_pc`, `co_sp`, `co_s2` | `c_out` |

## Traps

- **ROM states.** While drawing, `W_ROM` is 0x0C (both ROMs out), as the screens at 0x0000 and 0xC000 and the bank are read. `bank_in` is in the lower ROM: for a list in bank 0xC6 the ROMs come in first, then the bank changes. The data `cd` is in the upper ROM, so the pose's record is copied to `VTX` before.
- `c_out` takes any SP below 0x8000 or in 0xAA00-0xB6FF for a list of holes. No stack may be there. A change to the `pop` order in `holes` must be made in `c_out` too.
- `holes` loads DE and BC with the two words *before* the list, so that an interrupt before the first `pop` is mended as well.
- The page numbers are shared by halves: patterns in entries 0-127, edges and lines in 128-215. Lines are therefore always y + 128.
- `slopes` and `edges` must agree on which edges are skipped (level ones) and on the jump from 0x7FFF to page `SLOPE2`.
- The dots have no saved background: taking one away clears its pixel.
- Sprites hide what is behind them in the background's colour too, so `c_spr` sets their magnification to 0 at the end. After `CUB_F_OUT` nothing may be written to `SPX`, `SPY`: the next part's code is there.
- Asserts: the interrupts' part below 0x9D80, the drawing code below `SPR_SP`, the file within its page, `CUB_SL0` < 0x200 (the first pose's steps are in the bank).
