# logo.asm - the big logo rises, the ship flies over it

A logo of 256 x 250 pixels in mode 1 rises on a white screen, a line every four frames. While it still rises the polygon ship appears and flies in front of it; then the logo stands still until all goes black. This file is in cart page 62 from 0xD000 on. It is short, because the drawing and the unpacker are ship.asm's, which are still in RAM.

- The part in the write-up: [Big logo](../WRITEUP.md#big-logo), notes in [DETAILS](../DETAILS.md)
- Converter: `tools/hwlogo.py`
- Siblings: [ship.asm](ship.asm.md) (before it, and the RAM code), [ship_m.inc](ship_m.inc.md) (one shape), [logofill.inc](logofill.inc.md) (the filling), [end.asm](end.asm.md) (after it)

## How it works

**The screen is a ring.** The CRTC shows 32 characters (64 bytes) a row. 32 rows of 8 lines are 256 lines x 64 bytes = 16 KB: exactly one screen block. The display address wraps round inside the block, so the picture can begin at any line of the ring. With `O_OFF` = number of lines the logo still has to go, ring line r is seen at line r + `O_OFF`. The interrupt turns the ring with the CRTC's start address (steps of a row) and the ASIC's vertical soft scroll (steps of a line). Nothing on the screen is moved in memory.

**One new line a step.** The logo's line L is always ring line L + 5. While the logo rises only 31 rows are shown (CRTC register 6). The 8 lines that are not visible are where the next line is written, before the step that brings it in. `o_line` writes it three times: into both buffers and into the clean picture in bank 7.

**The ship.** The clean picture in bank 7 and the two buffers are all rings of the same kind. The shapes are computed by the converter in ring coordinates; a polygon that goes over the ring's end is cut in two there. So the drawing only needs another address table (64 bytes a row instead of 80) and another filling (mode 1). `m_rec` and `m_drw` do the rest. A shape and the steps up come at the same moment: the two top bits of `SH_W` tell how many lines the logo goes up with this shape.

**Four inks.** Ink 0 is black, 1 the ship's blue, 2 a light grey of ship and logo, 3 white. The ship's other colours are two inks in a pattern (`o_pen`, [logofill.inc](logofill.inc.md)). The two palettes at `o_pal` have the same values.

### Order of the main program

1. Hooks, then wait for the interrupt's first call (all white).
2. Bank 7 and both buffers filled with 0xFF (white).
3. `logofill.inc` copied over the end of `cubedraw.inc`'s drawing at `ci_0`; `c_lut` rebuilt with mode 1 bytes; `m_tab`; `C_ADR` rebuilt for 64 bytes a row, 128 pairs, and once more behind them; `C_PTS` cleared.
4. `op_1`: steps of one line until `O_OFF` = `LOG_OFF`.
5. `op_3`: `LOG_N` shapes; after each one the logo's lines that are due next (`op_4`). The last shape is empty.
6. At `LOG_T1` the logo's palette, at `LOG_END` black. The program does not wait for the black: it jumps to `END_ORG` in page `END_PAGE`, which prepares the end credits meanwhile.

## Memory

| Address | What |
|---|---|
| 0xC000, 0x4000 | buffers 0 and 1, rings of 256 lines |
| bank 7 | the clean ring; seen at 0xC000 while drawing |
| bank 6 | the logo as it is stored: 64 columns of 250 bytes (unpacked by ship.asm before this part) |
| banks 4, 5 | the shapes' unpacked records |
| `C_ADR` | the pairs' addresses, rebuilt here |
| (`C_SN`) page | 64 bytes: a logo line on its way from bank 6 |
| `ci_0` .. | the filling, under the kernel's ROM |
| 0xB500 .. | ship.asm's RAM code: `s_cfg`, `s_shp`, `s_dec`, the streams `SH_SA`, `SH_SB` |
| `LOG_D` | in the cart page, behind the program: packed logo and shapes; more shapes in the ends of pages 81 and 78 |

| Symbol | Meaning |
|---|---|
| `SH_NXT` 0x9FF0 | frame at which what waits is due |
| `O_OFF` 0x9FF2 | lines the logo still has to go, as it is with what waits |
| `O_SHW` 0x9FF3 | the buffer of what waits: CRTC register 12, 0x30 or 0x10 |
| `SH_W` 0x9FF6 | frames from this shape to the next |
| `O_FIN` 0x9FF7 | the soft scroll as it is on |
| `SH_RDY` 0x9FF8 | 1: a step or a shape waits |
| `SH_LAT` 0x9FF9 | the most frames something came late |
| `O_PH` 0x9FFA | 0 until the interrupt's first call |
| `O_PAL` 0x9FFB | with what waits: 1 the logo's palette, 2 the ship's, 3 black, 0 no change |
| `O_OLD` 0x9FFE | the `O_OFF` for which the lines are already there |

## Data formats

- `o_cha`, `o_chb`: the pieces of the two shape streams: page, address, number of records.
- `o_pal`: two palettes of 16 inks, 2 bytes each as the ASIC wants them.
- `o_pen`: for each of 8 pens the screen byte of the first line of a pair.
- Shape records as in [ship_m.inc](ship_m.inc.md); bits 6-7 of the second record's first byte are the steps up, bits 0-5 the frames.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `LOG_ORG` (0xD000) | jumped to by ship.asm, interrupts off | - | The main program |
| `op_stp` | - | A = `O_OFF` | One step up: shown 4 frames after the last; then puts line 250 - `O_OFF` in place for the next one |
| `o_nxt` | A frames | HL, DE | `SH_NXT` + A |
| `o_shw` | A CRTC register 12 | AF | Asks for buffer A at `SH_NXT` and waits until it is shown |
| `o_hid` | `C_BUF` | A | The buffer `C_BUF` names as register 12: 0x30 or 0x10. After `m_drw` that is the hidden one |
| `o_fill` | HL start, A byte | HL, B | Fills 16 KB |
| `o_line` | A line of the logo; 250 and more: nothing | all | Collects 64 bytes, 250 apart, from bank 6; writes them to ring line A + 5 of buffer 0, bank 7 and buffer 1 |
| `ol_m` | A RAM configuration, HL source, DE address in the ring | HL, DE kept | 64 bytes to DE + 0x4000 there |
| `o_fr` | every frame at line 255 (`wf_nc`), ASIC in, interrupts off | all | First time: no split, no second palette, no sprites, white, 32 characters a row, picture centred (register 2 = 42 by `hs_mv`). Then: shows what waits, writes the scroll and mode 1 in every frame |
| `of_6` | `O_OFF` | A, BC | CRTC register 6: 31 rows, 32 when `O_OFF` is 0 |
| `of_pal` | A = `O_PAL` | all | Loads a palette, or black (inks and border) |

`m_tab`, `m_rec`, `m_drw` come from [ship_m.inc](ship_m.inc.md), `s_cfg` from ship.asm's RAM code.

## Interrupts and timing

- `o_fr` replaces ship.asm's `s_fr`; `wf_wc` is set to `s_ret`, because there is no background job. The raster event `s_ev` and the exit `s_wout` in RAM stay in use.
- bobs.asm's `bi_fr` clears the soft scroll in every frame. `o_fr` therefore writes `O_FIN` again each time.
- A step waits for `SH_NXT`; if something is late it is shown as soon as it is ready, and `SH_LAT` keeps the worst delay.
- The converter plans the shapes with 10,800 NOPs a frame for drawing and 2,500 for each logo line. The logo's lines are written after a shape is on, in the time of the next one.
- Start address: -`O_OFF` in 8 bits; bits 3-7 give the row (32 characters each), bits 0-2 the scroll (bits 4-6 of the register).

## Self-modifying code

| Place | With |
|---|---|
| `wf_pg`, `wf_nc`, `wf_wc` (twist.asm) | page 62, `o_fr`, `s_ret` |
| `sd_pg` + 1 (ship.asm's unpacker) | page 62: the page it comes back to |
| `ci_0` .. in `cubedraw.inc` | `logofill.inc`'s code |

## Traps

- Everything in RAM from ship.asm must still be there. The data of the streams (`SH_SA` + 9, + 10, + 15) are set anew, the banks (+ 14) are not.
- Writing to buffer 0 goes through the cart page at 0xC000, reading there would give the ROM.
- `m_tab` writes ship.asm's address table (80 bytes a row). The 64-byte table must be made after it.
- `C_ADR` holds 256 entries here (128 twice), because the tables of the edges use both halves of a page.
- `LOG_OFF` must be reached exactly: `op_1` compares for equality.
- Asserts: the program ends at or below `LOG_D`, the page at 0xFFFF.
