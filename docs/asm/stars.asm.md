# stars.asm - three star fields, and the valley rising

Three scenes in one file, cart page 74 (`STA_PAGE`). A: 50 stars move sideways between the white rules, 50 pictures a second. B: the camera turns and moves back, the stars turn out to be in a box, 25 a second, full height. C: after a white flash 177 other stars fly past, 25 a second, darkened from below by raster interrupts, while the chequered valley rises from the bottom.

See also: [the part in the write-up](../WRITEUP.md#stars), the converter and model `tools/hwstars.py`, `tools/hwvalley.py` for the valley, C's star loop in [stars3.inc](stars3.inc.md), and the next part, [valley.asm](valley.asm.md).

## How it works

**Two screens, wiped from lists.** One screen is shown, the other drawn on (`X_S`). Every plotted star's address is PUSHed on a list that belongs to its screen. Before the next picture on that screen the list is POPped and a 0 is written to each address.

**A** (`xa_pic`). A star is x in 1/64 pixels, a step and a line. It comes in again after `STA_P` = 45 frames. Per frame: one addition, two lookups, one OR.

**B, calculated during A.** A picture of A leaves time over. The main loop spends it in `xc_work`, which does one star, or one picture's tables, per call. All `STA_B` = 73 pictures of B are ready in RAM bank 0xC6 when B begins: 50 x (address, bits) each. The trick for the rotation: every star's x is one of 45 places, its y and its z one of 32 levels each. A turned coordinate is therefore the sum of three table entries, and the tables are filled by repeated addition (`xb_tab`). Perspective is a reciprocal looked up by distance and two 8 x 8 products by quarter squares (`xb_one`). The reciprocal is kept in ranges of a power of two, so each product ends with a shift of its own kind (`DOWN`).

**B's box.** The visible edges are stored for each picture, already cut to the screen: address, way, length, slope. `xb_lin` makes two lists from them, one to draw now and one to wipe later. The line code has a drawing half (SET one pixel) and a wiping half (write whole bytes). As in blur.asm, SP walks through the records and RET enters the code.

**C** (`xk_pic`). The loop is in RAM and is included twice, for the stars left and right of the middle. It never reads a screen: a star writes a whole byte. So the ROMs may stay in, with the RAM below them being written.

**The fade** consists of bands of 32 lines, each a step darker, that move up by one line a frame. `xs_bnd` rewrites the raster interrupt's event list every frame.

**The valley** is never redrawn. After each picture of C `xv_step` unpacks one row of it or puts one in place. It then appears through a split screen whose line goes up by one a frame, with the vertical soft scroll for the line inside a character row (`xs_val`, `x_val`).

## Memory

| Address | Size | What |
|---|---|---|
| 0x0000, 0xC000 | 16 KB | screens 0 and 1, lines 0-199 |
| 0x40F0, 0x4320 | 560 bytes in each of 8 blocks | lines 200-255 of screens 0 and 1 |
| 0x4580, then 0x4000 | 14 rows | the valley's picture (`VAL_AT`), 8 rows, then 6 |
| `T_YA` 0x8C00, `T_YB` 0xAF00 | 2 pages each | line -> address high, low; screen 0, 1 |
| `T_XB` 0x8E00 | 2 pages | x -> byte, bit (A, B) |
| `T_STA` 0xB100 | 400 | A's stars |
| `T_SUM` 0xA000 | 3 pages | the sums for X, Y, distance |
| `X_LIN` 0xA300 | up to 0xC00 | the line code; the wiping half from 0xA900 |
| `X_L0` 0x9600, `X_L1` 0x9700 | downwards | A's, B's stars on screen 0, 1 |
| `X_DL` 0x9B40 | 8 a line | lines to draw |
| `X_E0` 0x9BA0, `X_E1` 0x9C00 | 8 a line | lines on screen 0, 1, to wipe |
| `X_PL` 0x9C60 | 150 | the picture's stars, copied from the bank |
| `X_EN` 0x6E00 | 8 a line | the new wiping list, until the old one is used |
| `X_RAM` 0xBC00 | up to 0xBF7F | code without ROMs, variables, `x_bnd` |

Bank 0xC6, at 0x4000 while A is on: `X_POS` 0x4000 B's stars; `T_SQ` 0x7000 quarter squares and `T_REC` 0x7200 reciprocals (their second halves 0x800 higher); `X_BS` 0x7400 the stars' indexes; `X_CO` 0x74C0 the picture's 18 numbers.

C puts its tables over what is no longer needed:

| Address | What |
|---|---|
| `T_REC3` 0xA000 | 177 stars, 4 bytes each |
| `T_S` 0x8E00 | n * n / 1024, 512 entries |
| `T_R` 0xA300 | depth -> reciprocal; the page behind: the shade's mask, or for near stars how far they may be |
| `T_XP` 0xA500, `T_XN` 0xA700 | distance to the left, right of the middle -> byte, bits |
| `X_VB` 0xA900 | an unpacked row of the valley, 640 bytes |
| `T_F` 0xAC00 | n * n / 256, 512 entries, low bytes |
| `X_VD` 0xAE00 | a byte for stars that must not be seen |
| `X_KRN` 0xB100 | C's code, up to 0xB68F |
| `X_LA` 0x9DA0, `X_LB` 0x9700 | the lists of C's stars, downwards |

## Data formats

**A's star**, 8 bytes: x * 64 (2), step (2), frames until it comes in again (1), x * 64 where it comes in (2), line (1).

**B's star** (`x_bs`), 3 bytes: offsets into the pages of `T_SUM` for its place, y level and z level. The places are at offsets 8-97, the y levels at 106-169, the z levels at 178-241.

**B's numbers** (`x_cof`), 36 bytes a picture: for X, Y and distance each six words: the last place's sum and minus a step, the last y level's and minus a step, the last z level's and minus a step. The tables are pushed from the last entry down.

**B's box** (`x_box`): number of lines, then 5 bytes each: address on screen 0 (2), way (1), pixel pairs (1), slope (1). The way: bit 6 flat, bit 5 left, bits 4-3 x & 3, bits 2-0 y & 7; bit 7 is added for the wiping code.

**The lines' records** (`X_DL`, `X_E0`, `X_E1`), 8 bytes: address, slope, pairs, code, where to go on (`xc_nx`, last `xc_ne`).

**C's star**: depth / 8, y / 2 + 128, distance from the middle in x (without sign), unused.

**The inks** (`x_inks`), 10 bytes: frame, the field's ink, three star inks. 0xFFFF ends the list.

**Events** are described in [blur.asm](blur.asm.md). In C the raster interrupt's type 2 has a new meaning: bytes 1-2 are the address of three inks (`X_DIM`), or, if the high byte is 0, "the valley begins".

## Routines

### Start and main loop

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| 0xC000 | page 74 mapped | falls into `x_main` | takes the hooks at once, clears both screens, unpacks tables and line code, fills bank 0xC6 |
| `xi_z` | HL, a page's start | 16 KB zero; A, C, HL | clears with plain writes (a ROM may be over it) |
| `xi_2` | HL, DE | BC, DE, HL | copies 1 KB |
| `x_main` | `X_TT`, `X_Q` | | waits by calculating; then a picture of A or B |
| `x_end` | | `X_TT` = `STA_C` | sets up C, falls into its loop `xd_1` |
| `xd_end` | | | maps `VAL_PAGE` and enters it at 0xC000 |
| `xv_low` | | `T_YA`, `T_YB`, `X_VL` | sends lines 200-255 of both screens to `X_VD` |
| `xv_l1` | HL in a line table | HL, F | the same for one table |
| `xv_step` | `X_VS`, `X_TT` | `X_VS` | one bit of the valley: unpack a row (even) or put it in place (odd); the last three wait until stars are gone from there |
| `xd_mov` | `X_YY`, `X_ZZ`, `X_VN`, `X_VZ`, `X_VY` | the same; A, DE, HL | a frame's flight; after 100 frames slower each frame, y's speed down to -2 |

### Calculating ahead (page 74, bank 0xC6 in)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `xc_work` | `X_CN`, `X_CI` | Z: all is done | one star (`xb_one`), or the next picture's tables |
| `xb_tab` | `X_CP` | `T_SUM` | the nine tables of one picture, by PUSH |
| `xb_lin` | `X_LP`, `X_S` | `X_DL`, `X_EN`, `X_EL`, `X_LP` | the box's records for this screen |

### In RAM (`X_RAM`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `x_in` | | A, BC | both ROMs out |
| `x_wipe` | `X_S` | HL the list's end; patches `xw_n`, `xa_y` | zeroes this screen's stars |
| `xw_n` | A = number of stars | | stores it, ROMs in |
| `xa_pic` | `T_STA` | a picture of A | moves and draws the 50 stars |
| `xb_pic` | `X_PL`, `X_DL`, `X_EN` | a picture of B | wipes stars and lines, draws lines, then stars |
| `xb_del` | `X_S` | | only wipes what B left on this screen |
| `xb_one` | A = `X_CN`, `X_BP` | 3 bytes at `X_OP`; NZ | one star of a coming picture. Not on the screen: address 0x07F8, bits 0 |
| `xc_go` | SP at records, A = low byte of the way back, DE = 0x800 | jumps there | runs a list of lines |
| `x_out`, `xx_r` | | | hooks: the frame interrupt's end; a RET |

### C in RAM (`X_KRN`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `xk_pic` | B = y / 2, C = depth / 8 so far | a picture of C, `X_DN` | patches itself, wipes the old stars, runs `stars3.inc` twice |
| `xv_get` | A = row | `X_VB` | unpacks a row from `VAL_PAGE` |
| `xv_map` | A = cart page | `S_PAGE` | maps it with interrupts off, then lets them in |

### Interrupts

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `x_sw` | page 74, ASIC at 0x4000 | | every frame at line 255 (hook `wf_nc`): next picture, inks, C's bands and valley |
| `xs_bnd` | `G_T`, `X_LIM`, `X_VP` | events from `E_BUF` + 7; HL = the inks of line 0 | the bands |
| `xs_val` | HL = frames since `VAL_R0` | `X_VAL`, `X_VP`, `X_LIM` | the valley's first line now: split line, scroll |
| `x_bnd` | HL behind the event's type | goes to `bi_out` | raster interrupt: waits for the blank, writes three inks |
| `x_val` | as `x_bnd` | goes to `bi_out` through `x_bx` | raster interrupt: split and scroll, then the valley's inks |

## Inner loop

The plot of a star in A. A = x / 4, C = its line, H = `T_XB`, L = x:

```
xa_3:   inc   h
        ld    b,(hl)
        ld    l,c
xa_y:   ld    h,0
        add   a,(hl)
        ld    c,a
        dec   h
        ld    a,(hl)
        adc   a,0
        ld    h,a
        ld    l,c
        ld    a,b
        or    (hl)
        ld    (hl),a
        push  hl
```

| Lines | NOPs | What |
|---|---|---|
| 1-2 | 3 | B = the pixel's bit |
| 3-6 | 6 | H = the page of low bytes for this screen (patched); C = low byte of the address |
| 7-11 | 7 | the high byte from the page before, with the carry; HL = the address |
| 12-14 | 5 | set the pixel |
| 15 | 4 | remember the address for the wiping |

25 NOPs. C's loop is described in [stars3.inc](stars3.inc.md).

## Interrupts and timing

- A: a picture every frame; B's calculation gets what is left, about 8,000 NOPs a frame. If it is not finished when B begins, `xm_2` completes it first.
- B: a picture takes about 17,000 NOPs, 20,200 at most. C: about 110 a star.
- `X_TT` is the frame for which the next picture is meant; `x_sw` advances it by 1 in A, by 2 from `STA_TURN` on, and counts late pictures in `X_LATE`.
- `x_bnd` and `x_val` are entered three lines before their band. The inks must change in the blank before the band's first line; `x_bnd` waits for it with a counted loop and NOPs, `x_val` has the split's writes in that place. `x_val` writes the scroll before the blank, where the screen above is black: after a late interrupt it would otherwise miss it.
- The valley's split replaces the one at line 199 as soon as the valley's first line is less than 203 (just before `xs_v2`): there is one split at a time.
- `xb_tab` pushes with interrupts on. Each table has 8 free bytes below it, the size of what a raster interrupt pushes.

## Self-modifying code

| Where | By | What |
|---|---|---|
| `xa_y`, `xw_n`, `xw_s` | `x_wipe` | line table, star count's address, SP |
| `xa_sp` | `xa_pic` | SP |
| `xb_y` | `xc_work` | line table of the picture's screen |
| `xb_x`, `xb_v` | `xb_one` | the turned X, Y |
| `xb_k1`, `xb_k2` | `xb_one` | distance of a JR into `DOWN`: how far the product is shifted |
| `xc_ne` | `xc_go` | where the list of lines ends (low byte only) |
| `zlab`, `ylab`, `plab` in both copies of stars3.inc | `xk_pic` | depth, y, line table |
| `xk_l`, `xk_n`, `xk_sp` | `xk_pic` | list, count's address, SP |
| `bi_top` | `xs_bnd` | becomes a jump to `x_bnd` |
| `bi_bo` | `x_sw` | the border's ink |
| `wf_pg`, `wf_nc`, `wf_wc`, `w_out` | the start | the frame interrupt's hooks |

## Traps

- While there are rules, the empty strips show the first rows of one of our screens. Nothing may be drawn there then; `assert STA_SC = 0` makes sure B's first picture is on screen 0.
- No stack in 0x4000-0x7FFF: the interrupts map the ASIC there.
- The overlays in C follow an order. The first two pictures of C call `xb_del`, which needs the wiping half of the line code at 0xA900. Only then (`X_FST` = 3) may the near stars' tables and the valley's row buffer go there.
- `xb_2`, `xb_3` and `xb_e` must be in one page: `xc_go` patches a low byte. `X_VAL` and `X_DIM` must not cross a page either.
- `DOWN` has five entries at fixed distances (0, 6, 12, 22, 31), stored as data by `hwstars.py`. Changing its code means changing the table `way` there.
- sjasmplus: a non-local label inside a macro cuts off the local ones without an error. That is why C's loop is an include in a MODULE.
- `x_bnd`, `x_val` and `x_out` stay in use during the valley, the ball of dots and the hand: 0xB100-0xB3FF and 0xBC00-0xBF7F must survive.
