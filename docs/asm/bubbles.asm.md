# bubbles.asm - the bubbles: 16 sprites, the small balls, a text

120 points swirl towards the viewer. The 16 nearest visible ones are the Plus's hardware sprites and move at 50 Hz. The far ones are balls of 5, 3 or 1 pixels, drawn in mode 1 on two screens, a new picture every second frame. A text appears twice in the middle of the field. This file holds the frame interrupt, the maths, the sprite management, the small balls' main loop and the text. The code that does not fit is in [bub_r.asm](bub_r.asm.md), which runs from the cartridge.

See also: [the part in the write-up](../WRITEUP.md), [the working notes](../DETAILS.md), the converter `tools/hwbubbles.py` (tables, generated code, a model), [elastic.asm](elastic.asm.md) (copies this overlay to RAM), [bobs.asm](bobs.asm.md) (`b_int`, the raster interrupt this part hooks into).

## How it works

**One offset for all points.** Nothing turns. Every point has a fixed x, y, z; each frame one offset (x, y, z), which follows a sine, is added to all of them, modulo 256 table steps. The projection is `x = 160 + dx * 512 / (z + 10)`. The points are sorted by z, so after the offset the nearest one is found by a short search from the last frame's nearest (`u_near`). From there the numbers simply count up, near to far.

**The low bits are the same for all.** The points are rounded to 4 in x and y and to 8 in z. So the low 2 (or 3) bits of a sum come from the offset alone. `OFFSETS` uses them once a frame to choose the *page* of a logarithm table. For a point, only the upper 8 bits are added, and the sum is the index in that page.

**Products by logarithms.** A quotient is a difference of two logarithms (256 steps an octave) and one look into the table `BP_EXP`. `POINT` does this for y, then for x, and leaves as soon as the point is out of the picture.

**Rejecting in eights.** Most points are too far to the side. `EIGHT` takes the z of the eighth, the farthest of a group, gets one bound for |x| from `BP_BND`, and tests all eight x against it. The two-sided test is one addition and one compare: `x + bound < 2 * bound - 1`, unsigned.

**Sprites: two kinds of frame.** `V.PH` alternates.

1. `V.PH` = 1: `u_spr` copies the finished `U_SLOT` to `U_MID` (that is shown next), steps the offset twice and computes `U_SLOT` for two frames later.
2. `V.PH` = 0: `u_mid` puts each sprite of `U_MID` halfway between where it is and where its point is in the new `U_SLOT`.

`u_show` always shows `U_MID`. So every second frame is exact and the other is the middle of its neighbours.

**Few new sprite pictures.** Copying a picture into sprite memory is slow, so a point takes any free sprite that already has a picture of its size. `U_HEAD` holds a linked list of free sprites for each picture. A size has two pictures (numbers that differ in bit 0), and either will do. Points that find none wait in `U_PEND`; afterwards `us_pn` gives them the sprites that are left. Its search begins one size larger than needed and goes on to the smaller ones: there the copy code overwrites all old pixels. If only a still larger picture is free, bit 7 of the queue entry asks `u_pics` to clear the sprite first.

**Small balls.** The main loop (`um_1` ..) starts a picture when the last one is on and `V.PH` is 0. It copies the sprites' offset, steps it to the frame after the present one, erases the old balls of the hidden screen, adds letters, and draws the points from `FAR` (the first that is no sprite) on. Writes do not look at what is there, so the ROMs can stay in. A ball is drawn halfway from its place in the picture before; `u_mv` in bub_r.asm moves it to its own place in the picture's second frame.

**The white rules.** Sprites are in front of the white lines at the top and the bottom. A sprite that crosses one is listed by address. The raster interrupts switch the listed ones on just after the upper rule and off just before the lower one.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `BUB_ORG` = 0xA410 | `BUB_N` = 0x1040 | this overlay. Its first `BUB_K` = 0xD0 bytes wait at `BUB_TMP`, because the elastic spline's interrupt is still there |
| cart page 29 (`BUB_PAGE`) at 0xC000 | 16 KB | bub_r.asm, then the tables (below) |
| `U_WHO` 0x9600 | 120 | by point: its sprite (x 8). From 0x78 on: bub_r.asm's places for screen 1 |
| `U_MID` 0x9700 | 128 | the sprites shown next |
| `U_RLO` 0x9800, `U_RHI` 0x9900 | 2 pages | a line's address without the screen's high bits; lines 8-207 are filled |
| `U_SLOT` 0x9A00 | 16 x 8 | the sprites being made |
| `U_HEAD` 0x9A80 | 16 | by picture: the first free sprite, 0xFF = none |
| `U_PEND` 0x9A90 | 16 x 5 | balls that need a new picture |
| `U_TAB` 0x9AE0 | 32 | addresses of the small balls' code: 8 that draw, 8 that erase |
| `E_BUF` 0x9B00 | 32 | the raster interrupts' events (`u_disp`) |
| `U_LIST` 0x9C00, 0x9D00 | 128 each | the balls on screen 0 (0xC000) and screen 1 (0x0000) |
| `U_DOTS` 0x9C80, 0x9D80 | 128 each | the dots' addresses, 63 at most |
| `UVA` 0xA180 | struct `UV` | all variables; the code writes V, a dot and the name. Below: `FAR` is the byte after `V.I0` |
| `DM_S` 0xB300, `DM_A` 0xB400, `DM_X` 0xB500, `DM_Y` 0xB600, `DM_V` 0xB680 | | bub_r.asm's notes, **over** `u_init` once that has run |
| `G_ISTK`, `G_XSTK` | | stacks of the frame interrupt and of the raster interrupts |

Tables in page 29:

| Symbol | What |
|---|---|
| `BP_Z`, `BP_X`, `BP_Y` | three neighbouring pages: the points' coordinates, sorted by z, repeated from entry 120 on |
| `BP_BND` | by z: how far x may be from the middle |
| `BP_LZ` | log2(z + 10): 8 pages of low bytes (one for each value of the low 3 bits), then 8 of high bytes |
| `BP_LX` | log2 of the distance from the middle: 4 pages low, 4 high; used for y too |
| `BP_EXP` | 2 ^ (i / 256), 2048 entries |
| `BP_SINE` | 512 signed bytes |
| `BP_FADE` | 16 levels x 20 bytes: 7 sprite inks, 3 inks of the small balls |
| `BP_GL`, `BP_WORDS` | letters of 60 bytes (15 lines of 4); two texts of 20 letter numbers |

## Data formats

`U_SLOT`, `U_MID`: 8 bytes a sprite. The first five go to the ASIC as they are.

| Byte | What |
|---|---|
| 0, 1 | x in mode 2 pixels |
| 2, 3 | y, signed (the ball's middle line - 7) |
| 4 | magnification: `MAG` = 9 (x2, y1), 0 = off |
| 5 | its picture |
| 6 | the next free sprite with that picture (low byte), 0xFF = end |
| 7 | its point, 0xFF = none |

`U_PEND`: picture, x low, x high, middle line, point.

`U_LIST`: first line, byte in the row, low byte of the `U_TAB` entry that erases the ball; 0xFF ends the list. At most `BALLS` = 42.

`V.UPQ`, `V.MUPQ`: the sprite's page in the ASIC's memory, the picture (bit 7: clear it first); at most `UPMAX` = 8 a step.

`V.TOPL`, `V.BOTL` and `V.MTOPL`, `V.MBOTL`: `CROSS` = 6 addresses of magnification registers. Unused places hold 0xBFFF.

`u_ev`, the script: from which frame, `V.BAND` (1: no small balls on the text's lines), address of three inks for those lines.

`u_disp`, the events (byte 0 of `E_BUF` is not used by the interrupt, byte 1 is the first split line). Kind 2 carries a number for `u_top`; the last byte of every event is the line of the next interrupt:

| Interrupt at line | Event | What |
|---|---|---|
| 1 | 2, 0 | the field begins: mode, inks, upper sprites on |
| 20 | 1, 207 | split to the text screen from line 207 on |
| 91 | 2, 1 | the inks for the text's lines (`V.TI`) |
| 107 | 2, 2 | the field's inks again |
| 213 | 4, 216 | lower sprites off, the lower rule |
| 255 | 0 | the frame interrupt |

## Routines

### Interrupts and display

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `u_out` | `G_ISP` | - | the end of every interrupt: SP, AF, `ei`, `ret` |
| `u_fr` | from `b_int` at line 255; BC, HL on the stack | all saved | the frame interrupt (see below) |
| `u_show` | `U_MID`, `G_T`; ASIC page and page 29 in | AF, BC, DE, HL | sprites' positions to the ASIC, the rules' lists into `uk_t` and `uk_b`, the inks of this frame |
| `u_pics` | `V.MNUP`, `V.MUPQ` | AF, AF', BC, DE, HL; interrupts on if there is work | copies new pictures into sprite memory, with one copy routine for each size (table at `UC_AT`) |
| `uh_all` | = `BUB_R` + 6 | | the copy of the 16 sprites, in bub_r.asm |
| `uh_k0` | HL = start, B = blocks of 16 | A = 0, B = 0, L moved | clears; with B = 16 a whole sprite. `uh_k`: the same with A as the value |
| `uh_c` | HL = list, DE = code | HL, DE, BC | copies 6 addresses into the operands of 6 `LD (nn),A` |
| `u_top` | from `bi_top`; HL = event | exits by `bi_out`, or by `u_fr` if `V.LATE` | kind 0: the field begins; 1, 2: the text's inks, the field's inks |
| `u_bot` | from `bi_bot`; HL = event | goes on at `bi_bot` + 3 | switches off the sprites that cross the lower rule, waits, then the normal rule code |
| `u_scr` | `V.EV`, `G_T` | AF, BC, DE, HL | the script: when a record's time has come, sets `V.BAND`, `V.TI` |

### Points (macros)

| Macro | In | Out | What it does |
|---|---|---|---|
| `OFFSETS` | three offset words | C = - (z offset / 8); operands patched | splits each offset into table page and addend |
| `STEP` | sine places, offsets | A, DE, HL changed | moves the offset on by one frame: places + 1, + 2, + 1; x and y get a quarter of the sine's value, z all of it |
| `EIGHT` | L = first point, H = the x page, D = x addend | L + 8 | calls the hit routine for each point within the bound, with A = x + B |
| `POINT` | alternate registers: L = number, A' = x | `_y` operand = middle line, A = distance of x from the middle, E bit 7 = left | the projection; jumps out if it is not visible |

The macros are used twice, with the prefix `ux` for the interrupt's sprites and `uw` for the main program's small balls. So neither spoils the other's operands.

### Sprites

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `u_spr` | page 29 in | `U_MID`, `U_SLOT`, `V.I0`, `FAR`, `V.UPQ`, the lists; all registers but IX, IYL | the sprites of two frames later |
| `us_hit` | A = x + B, L = point | - | a point of `EIGHT`: projects it, gives it a sprite or puts it into `U_PEND`; after the 16th goes to `us_e` |
| `us_pt` | L = point, A' = x (the register set of `POINT`) | DE = x; operand of `ux_y` = line | the middle of `us_hit`; bub_r.asm calls it with a `RET` patched in at `ux_s` |
| `us_set` | C = sprite x 8, DE = x, A = middle line | AF, B, HL | writes a slot; decides on, off, or which rule's list. The page and the lists are operands |
| `u_near` | A = where to begin, C = the first z that counts | A = the nearest point, HL | walks down, then up; 120 becomes 0 |
| `u_step` | - | `V.S0` .. `V.OZ` | `STEP` for the sprites' offset |
| `us_sin` | HL = place 0-511 | E = the value, D, HL changed | reads the sine |
| `us_add` | HL, E signed | HL = the sum, A, D | adds |
| `us_pn` | `U_PEND`, the count in `us_pc` | the queue `V.UPQ` | gives the waiting points any free sprite; falls into `us_q` |
| `us_q` | operands of `us_t`, `us_b` | AF, BC, HL | fills the rest of both lists with 0xBFFF |
| `us_r` | HL = first free place, A = low byte of the end | BC, HL | the same for one list |
| `u_mid` | = `BUB_R` + 9 | | the frame between, in bub_r.asm |

### Small balls, text, start and end

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `bub` | from the jump at the overlay's end | does not return | `u_init`, then the main loop `um_1` |
| `um_hit` | A = x + B, L = point | - | a small ball: skips sprites (before `FAR`), projects, clips to lines 10-205 and x 0-315, keeps the text's lines free, goes to `BUB_R` + 3 |
| `u_text` | `V.WT`, `S_SCR` | AF, BC, DE, HL, IX, IYH | adds the letters the hidden screen lacks (one every second frame; lines 94-108), or clears up to four a call |
| `ut_p` | `S_SCR` | HL = that screen's letter count | |
| `ut_b` | `S_SCR` | B = the screen's high byte, IXL = 94 | |
| `um_end` | - | does not return | stops the sprite work (`V.BUSY` = 2), maps page 30, jumps to toilet.asm |
| `u_init` | the overlay is in place | - | variables, line table, sprite memory, then the switch of the interrupts at a safe moment |
| `ui_a` | A = an RMR2 value | B | sets it and notes it in `R_CUR` |

## Inner loop

`EIGHT` tests eight points like this:

```
        rept  8
        ld    a,(hl)
        add   a,d
        add   a,b
        cp    e
        call  c,HITR
        inc   l
        endr
```

| Instruction | NOPs | What |
|---|---|---|
| `ld a,(hl)` | 2 | the point's x, page `BP_X` |
| `add a,d` | 1 | + the frame's offset - 128: the distance from the middle, modulo 256 |
| `add a,b` | 1 | + the bound of this group |
| `cp e` | 1 | E = 2 x bound - 1: carry if the point is within the bound on either side |
| `call c,HITR` | 3 | not taken; 5 if taken |
| `inc l` | 1 | the next point, one step farther away |

That is 9 NOPs for a rejected point. The set-up of a group takes 23 more.

## Interrupts and timing

`u_fr` does things in a fixed order:

1. Find a stack. If the interrupted SP is in page 0x9E or 0x9F, the frame interrupt interrupted itself: go on below that. Otherwise start at `G_ISTK`.
2. `mus_go`, always at the same line, because a late start of the sound DMA is heard. `V.MBUSY` stops a nested frame here if the music is still being made; such a frame is not counted in `G_T` either.
3. If `S_RDY`: show the finished screen.
4. `u_show`, `u_scr`, `u_pics`; only `u_scr` if `u_mid` is at work on `U_MID` or the part is over.
5. Interrupts on: `u_mv` (if no sprite work is going on), `mus_build`, `up_step`, `next_f`.
6. `u_spr` or `u_mid`. If `V.BUSY` says that one is already running, only `V.MISS` is set. The running one then makes the missed step at once.

**A picture that is nearly ready.** The ASIC reads the split's address only in line 7. If a picture is due (`V.PH` = 1) and not ready, `u_fr` sets `V.LATE` and returns after step 4, so that the main program can finish. Then either the main program shows the picture itself and jumps into `u_fr` as if an interrupt had come (`um_l`), or the raster interrupt at line 1 starts the long part in any case (`u_top`). `V.LATE` is only set while the line 1 event is still to come; otherwise nobody would start the long part.

A small balls' picture must fit in two frames. If it does not, it takes four, since it only begins when `V.PH` is 0.

Clearing 8 sprites in `u_init` takes 6800 NOPs and is done right after the frame interrupt, two frames in a row. `u_top` keeps `bi_top`'s timing; `u_bot`'s event is one line (64 NOPs) earlier, and the delay after the six writes is counted for that.

## Self-modifying code

| Operand | Patched by |
|---|---|
| `bi_top`, `bi_bot`, `bi_fr` - 2, `bi_hk` + 1 (bobs.asm) | `u_init`: jumps to `u_top`, `u_bot`, `u_out`, `u_fr` |
| `bi_sh` + 1 | `u_fr` (before `uf_1`) and `um_l`: the screen that is on |
| `uk_t`, `uk_b` | `u_show`: 6 addresses each |
| `uh_j` + 1 | `u_pics`: the copy code for the size |
| `PFX_lx`, `PFX_ly`, `PFX_lz`, `PFX_oy`, `PFX_oz`, `PFX_gz` (PFX = `ux` or `uw`), `us_x`, `um_x` | `OFFSETS` |
| `ux_y`, `ux_s`, `uw_y`, `uw_s` | `POINT`: line and depth of the last point |
| `ux_s`, the opcode | bub_r.asm: `RET` for one call |
| `us_l`, `us_f`, `us_f2`, `us_n`, `us_p`, `us_pc`, `us_k` | `u_spr`: its variables |
| `us_sp` + 1 | SP, so that `us_e` can leave from inside the calls |
| `us_set` + 1, `us_t`, `us_tl`, `us_b`, `us_bl` | bub_r.asm for `U_MID`, then put back |
| `uf_r` + 1 | `u_fr`: 1 = a new picture is shown in this frame |
| `um_i0`, `um_f`, `um_ff`, `um_bd`, `um_sd`, `um_dp`, `um_li`, `up_s`, `up_j` | the main loop: first point, first small one, band, screen, list ends |
| `ut_w`, `ut_7` | `u_text` |

`um_sd`, `um_dp`, `um_li` and `uw_s` are defined as `$ - 1`: name + 1 is the variable, like for an operand.

## Traps

- `DM_S` and its neighbours lie over the end of the overlay. Everything before `u_init` must end below 0xB300. No assert checks this; the asserts only check the overlay's total size.
- bub_r.asm imports addresses from here by a list in `build_hw.sh`. A new shared label must be added there.
- Page 29 must be at 0xC000 for `u_show`, `u_pics`, the point maths and `u_mv`. `u_fr` maps `S_PAGE` again after the music's unpacking.
- The screens at 0x0000 and 0xC000 are under ROMs. This code only writes them.
- `V.I0` and `FAR` are read as one word, so that both belong to the same step.
- `FAR` can be old when the interrupt had no time, and then more points are small balls than usual. The lists' limits (42 balls, 63 dots) are needed for that case.
- A small ball that overlaps another one overwrites its byte.
- `us_j` has no end condition: it relies on a free sprite being there.
- `E_BUF` may only be replaced when the raster interrupt has reached its last event (`ui_6`).
- Sprite memory holds anything at power-on; the copy routines write only a picture's own area, so `u_init` clears it.
- `TXC` in the struct `UV` is declared but not used.
