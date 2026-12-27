# spl.asm - the bouncing B-splines: script and frame interrupt

A wire cube with a curve inside bounces over a blue field, drawn live at 25 or 17 pictures a second. This file is the frame around it: unpacking, script, double buffer, and the music in the interrupt. The lines are drawn by [splbank.asm](splbank.asm.md). An overlay at `SPL_ORG` (0x9191), loaded by [bobs.asm](bobs.asm.md) beside it; at its end it loads glenz.asm. Background: [Bouncing B-splines](../WRITEUP.md#bouncing-b-splines). Script: `tools/hwspline.py`. Shared variables: [spl_v.inc](spl_v.inc.md).

## How it works

A picture takes two or three frames. So the music cannot wait for the main program: everything with a fixed time is in the interrupt of line 255, `s_fr`. The main program only draws.

**The main program** (`s_l`), a record at a time: note the picture's length and inks, write text if there is some, copy the record to `S_REC`, bring in the bank with the drawing code, take both ROMs out, draw with `s_pic` into the hidden screen, put everything back, set `S_RDY`. Then it halts until the interrupt has cleared `S_RDY`, and changes to the other screen.

**The frame interrupt** `s_fr` is hooked into the bobs' `b_int` through `bi_hk`. First it brings the ROMs back and starts the music's lists (`mus_go`), so that they start at the same line in every frame. Then it counts `S_CNT` down. When a picture is due and ready, it shows it: new inks into `B_F`, the new screen into the first split. The picture's length is *added* to the counter, which may be below zero, so a late picture is made up for by the next ones and the time stays the original's. Then it takes the RAM bank out, enables interrupts, builds the next lists (`mus_build`), and puts back what the drawing had paged in.

**IM 2.** With the lower ROM out, 0x0038 is screen memory. The vector table at 0x9000 is 257 times the byte 0x91, so any vector leads to 0x9191. That is `SPL_ORG`, the entry `s_int`.

**The screen** has three parts: lines 0-7 with the upper rule and lines 208 on with the lower rule and the text come from 0x4000; the 200 lines between are one of the two screens. A change of pictures touches only the split's address.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0x9000 | 257 | the IM 2 table |
| `SPL_ORG` = 0x9191 | `SPL_N` = 0x36F | this code, up to `B_LLO` at 0x9500 |
| `B_LLO` = 0x9500 | 512 | the bobs' line addresses, still used by `b_text` |
| `S_REC` = 0x9700 | up to 192 | the picture's record |
| `S_V` = 0x97C0 | 48 | variables ([spl_v.inc](spl_v.inc.md)) |
| 0x9800-0xB690 | | the notes of what was drawn |
| `TOPROW` = 0x4230 | 8 lines | the lines 0-7 of the display |
| 0xC000, 0x0000 | 16 KB each | the two screens |
| bank 0xC6 | | the drawing code, unpacked from `SPZ_AT` |

Variables of this file: `S_CFG` (the RAM configuration the main program has in, 0 = none), `S_ROMS` (0x0C while the ROMs are out), `S_PAGE` (the main program's cart page), `S_SW` (1 = change to the new display at the next line 255).

## Data formats

The script, a record a picture:

| Item | What |
|---|---|
| byte | frames (bits 0-3) \| 0x10 text \| 0x20 inks; 0 = the end |
| 6 bytes | inks 1-3, if 0x20 |
| text | as in [bobs.asm](bobs.asm.md), if 0x10 |
| byte, then so many | the record for `S_REC`, see [splbank.asm](splbank.asm.md) |

`s_disp` is a display with events as in [bobs.asm](bobs.asm.md): splits after line 7 and after line 207, the rule at 217.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `s_int` | interrupt | jumps to `b_int` | the IM 2 entry: PUSH AF and padding |
| `spl` | from `b_step` | goes on into `s_l` | IM 2, rules, first text, unpacks the drawing code |
| `s_l` | - | loops; leaves to the glenz vectors | a picture |
| `s_cl` | HL = a line | B, HL | clears 80 bytes |
| `s_in` | A = RAM configuration | A | notes it in `S_CFG`, then `bank_in` |
| `s_out` | - | A | `S_CFG` = 0, then `bank_out` |
| `s_fr` | AF, BC, HL saved by `b_int` | all kept | line 255: pictures, music |
| `s_unz` | HL = packed, DE = where to | HL and DE behind; AF, BC, IX | unpacks a whole stream |

`s_unz` is [unzxp.inc](unzxp.inc.md) with the single bits read inline (macro `BIT1`) and numbers read by the kernel's `up_gam`. The source gives ten frames instead of thirteen for the drawing code. Later parts use `s_int`, `s_unz`, `s_in` and `s_out` through `build/spl_s.inc`.

## Interrupts and timing

- `s_int` takes as long as the kernel's way to `b_int` (the NOPs of `INTPAD`), so that the rules' colours change at the same place in the line.
- `mus_go` is in the lower ROM, and the drawing takes the ROMs out (`S_ROMS`). `s_fr` must switch them in before the call.
- `s_fr` enables interrupts before `mus_build`. The raster events at lines 1 and 20 of the next frame may come while it still runs; `b_int` handles them on the same stack.
- `s_fr` pushes DE, IX, IY, the second register set and AF' on the interrupted program's stack. While drawing, that is the area below the notes; 80 bytes are kept free there.
- Before the music it sets `B_ROM` = 0 and mode byte `GA_ROMS`, and calls `bank_out`: the music needs both ROMs and no bank. Afterwards it puts back `S_PAGE`, `S_CFG` and `S_ROMS`, in this order.
- A picture that is due but not ready is counted once in `S_LATE`.

## Self-modifying code

| Operand | Written by | What |
|---|---|---|
| `sf_t0` + 1 | `spl` | the low byte of `FRAME` at the bobs' end; the first picture is due `SPL_T1` frames after it |
| `bi_hk` + 1 in bobs.asm | `spl` | `s_fr` |
| `bi_sh` + 1 in bobs.asm | `s_fr` | the screen that is on: 0x30 = 0xC000, 0 = 0x0000 |
| `bi_md` + 1 in bobs.asm | `s_fr` | 0x81: the field in mode 1 |

## Traps

- Set `S_PAGE` *before* `map_page`, and use `s_in` / `s_out`, not `bank_in` / `bank_out`. The interrupt puts back what the variables say.
- The code must end at 0x9500: `B_LLO` and `b_text` are still needed. An assert checks `SPL_N`.
- `spl` must stand at `SPL_ORG` + `SPL_GO`: bobs.asm jumps there.
- `S_CFG` is the same byte as `S_DRAW` in [spl_v.inc](spl_v.inc.md). It holds the RAM configuration, not only 1.
- IM 2 stays on after this part; its table and `s_int` must stay in place.
