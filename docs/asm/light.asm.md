# light.asm - the light cubes

A small cube circles a big one and throws shadows on it. The light is a ball that flies around them. The shapes are drawn live by [cubedraw.inc](cubedraw.inc.md) with the option `LIGHT`, into the two buffers the [glass cubes](cubes.asm.md) had. The ball is a hardware sprite with a new place in every frame. This file unpacks the shapes one at a time, shows them, sets the inks and moves the ball. See [Light cubes](../WRITEUP.md#light-cubes); data and model: [hwlight.py](../../tools/hwlight.py). The next part is [ship.asm](ship.asm.md).

## How it works

1. **Main program.** For each shape: `l_rec` builds the shape's data in a free page, `c_shape` draws it into the hidden buffer, `LI_RDY` tells the frame interrupt, and the program waits until it is shown. The time of the next shape comes from the record.
2. **Two streams.** The packed data is split by kind, because each kind packs better alone. Stream A has the coordinates: the points and the first pairs of the bands. Stream B has the rest: frames, colours, edges, orders. Most points are stored as a step from the point with the same number in the shape before, in one byte.
3. **Unpacking a piece at a time.** `l_dec` works like `up_step` of [unpack.inc](unpack.inc.md), a decompressor that can stop after any command. It runs only until at least the longest possible record lies behind the current place. Its state is 16 bytes at IY, so that both streams use the same code. Each stream writes into its own bank, 0x5400-0x7FFF; that memory is also the history for the copies. The data is cut into chunks that fit in it, and every chunk starts at 0x5400 again.
4. **Light by inks.** Each shape brings 9 inks for pens 1-9. They are set in the same frame in which the buffers change.
5. **The ball.** Four sprites hold the ball in four sizes. The one of the current size is on, the others are off. The path has one byte a frame. Where the ball is partly behind a cube, its visible part is cut out in the data, and `l_cut` copies it row by row into a fifth sprite.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000 | - | code and data, cart page 79 (`LIG_PAGE`); page 80 (`LIG_P2`) holds only packed data |
| 0x4000 in configurations 0xC3, 0xC0 | 16 KB each | buffer 0, buffer 1 |
| `LI_HIS` = 0x5400 in bank 0xC4 | 0x2C00 | stream A, unpacked |
| 0x5400 in bank 0xC5 | 0x2C00 | stream B, unpacked |
| 0xA000-0xB498 | | the work area of `cubedraw.inc`; `C_PTS` = 0xB400: the points as they are now |
| `LI_XY` = 0xB4A0 | `MAXXY` = 72 | the shape's coordinates, copied out of bank 4 |
| `LI_RAM` = 0xB500 | below 0xB690 | code that must be in RAM and the variables (`li_cod` to `li_cde`) |
| 0xBC00-0xBEFF | 3 pages | the shapes' records (`C_PG0`) |
| sprites 0-3 / 4 | 256 each | the ball's sizes / the cut ball |

Variables: `LI_PH` (0xFF: not begun, 0-4: ball pictures loaded so far, 5: ready), `LI_SHW` (high byte of the shown buffer), `LI_RDY`, `LI_LAT` (the most frames a shape was late; only written), `LI_PG` (page of the latest shape's record), `LI_NXT`, `LI_CNT` (next shape's time, shapes left), `LI_BT`, `LI_BP`, `LI_SP` (ball: next step's time, place in the path, place in the sizes), `LI_SZ` (size, 4: cut, 5: hidden), `LI_BX`, `LI_BY` (the ball's middle).

## Data formats

**The record page** is described in [cubedraw.inc](cubedraw.inc.md#data-formats). This file uses byte 1 (frames until the next shape) and bytes 2-10 (offsets of the inks in `li_pal`).

**Stream A**, a shape:

| Bytes | What |
|---|---|
| 1 a point | step: (x + 8) << 4 \| (y + 8). Or 3 bytes: 0, x, y = a new place |
| 1 a band | its first pair |
| 1 | the pair behind the last |

**Stream B**, a shape:

| Bytes | What |
|---|---|
| 1 | number of points |
| 1 + 9 + 1 | frames, 9 colours, number of edges: go to offsets 1-11 as they are |
| 3 an edge | two point offsets, table |
| 1 | number of bands |
| 1 + n a band | number of edges, their bytes |

**A stream's state** (IY; `LI_SA`, `LI_SB`):

| Offset | What |
|---|---|
| 0 | 0: this chunk is all unpacked, 1: a literal is next, 2: after a literal, 3: after a copy |
| 1, 2-3 | cart page, address of the packed data |
| 4-5 | where it writes next |
| 6-7 | the last offset (IX) |
| 8 | the bit buffer |
| 9 | shapes left in this chunk |
| 10-11 | the next chunk's entry in `li_cha` / `li_chb`: page, address, number of shapes |
| 12-13 | the next shape in the unpacked data |
| 14 | RAM bank |
| 15 | the longest record (`MAXXY`, `MAXREC` = 220) |

**The ball's path** `li_bal`, a byte a frame: bits 4-7 = x step + 8, bits 1-3 = y step + 4, bit 0 = another size now; 0xFF = the end. **The sizes** `li_siz`: 0-3, 5 = hidden, or 8 + size, followed by 13 bytes, one a row: first column << 4 | number of pixels, 0 = none.

**The ball's pictures** `li_spr`: 4 x 7 rows of 16 pens. Only the upper half and the middle row are stored; the lower half is the upper one mirrored.

## Routines

### In the page

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `l_go` | - | - | Entry from cubes.asm at 0xC000. Waits until `LIG_GO`, sets the hooks, waits for the sprites, calls `c_tabs`, clears the points |
| `l_1` | - | - | The main loop; at its end it starts page 63 (ship.asm) |
| `l_rec` | `C_PGN` | the record in that page, `C_ED`; all registers, IX, IY, the other set | Unpacks the next shape and puts its record together |
| `l_fr` | frame interrupt, line 255, ASIC at 0x4000, interrupts off | all | The frame's work: see below |
| `l_cut` | A = 8 + size, HL = 13 row bytes | A = 4, HL behind them; BC kept, DE lost | Writes the visible part of the ball into sprite 4 |
| `l_cols` | `LI_PG` | A, BC, DE, HL | Inks 1-9 from the record, the ball's 9 inks |
| `l_pic` | A = C = 0-3 | A, BC, DE, HL | Loads that size into that sprite: 7 rows down, 6 rows back up, 3 rows empty |

### In RAM (`LI_RAM`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `l_ev` | HL behind the event's type | to `bi_out` | The raster event: skips it, does nothing |
| `l_out` | | | The end of the interrupts: SP from `G_ISP`, `pop af`, `ei`, `ret` |
| `l_wk` | | | The hook after the music: a `ret` |
| `l_cfg` | A = RAM configuration | as `bank_in` | Registers it in `S_CFG` and selects it |
| `l_dec` | IY = a stream | its bank at 0x4000; A, BC, DE, HL, IX | Unpacks until (iy+12) + the longest record is there, or the chunk is over. In RAM because it maps the data's page |
| `ld_ful` | DE = write address | carry: not there yet; DE kept, HL kept | Has the unpacking got far enough? |

## What l_fr does

1. `LI_PH` = 0xFF, the first frame: move the picture to the middle with `hs_mv` (R2 = 42), copy the RAM code, set the way out, an event list with one empty event, no split, no scroll, all sprites off, inks 0-9 black.
2. `LI_PH` = 0-3: load one ball picture (`l_pic`) and return.
3. Then in every frame: mode 0, pen 0 and the border black.
4. If a shape is ready and it is time: flip the buffer (R12, R13), call `l_cols`.
5. The ball: one step of the path, or more if frames were lost. Then the sprite of its size gets x, y and the magnification `MAG` = 9 (x 2 across, x 1 down), the others 0.

## Interrupts and timing

- Order in the first frame: `hs_mv` comes first. It must be done before the frame's sync, 17 lines after `l_fr` starts, and the copy alone takes 30 lines.
- `w_out` may point to `l_out` only when the copy is there, because the raster interrupts leave through it too. `wf_wc` is set to `l_wk` earlier; that is safe because `l_fr` runs before it in the same frame.
- The tool plans with 12000 NOPs a frame for the drawing, and 5000 for unpacking a shape and putting it together.
- In one frame `l_cut` clears 256 sprite bytes and copies up to 13 rows.

## Self-modifying code

| Operand | Patched by | With |
|---|---|---|
| `ld_lim` + 1 | `l_dec` | the address at which unpacking may stop |
| `wf_pg`, `wf_nc`, `wf_wc` (twist.asm) | `l_go` | page 79, `l_fr`, `l_wk` |
| `w_out` + 1, `bi_top` + 1 | `l_fr` | `l_out`, `l_ev` |

## Traps

- `LI_PH` lies in RAM that the glass cubes used. `l_go` writes 0xFF there with interrupts off, before the hook can run, and the copy sets it to 0.
- The RAM block must end at or below 0xB690 (`assert`).
- `l_rec` reads stream B directly in bank 5. `l_dec` for stream B must therefore be the last bank change before it, and nothing in between may select another configuration.
- A record must fit in one page, and all low-byte steps (`inc e`, `inc l`) rely on that. The tool keeps records at 255 bytes or less.
- `C_PTS` holds the points between shapes: skipping a record breaks all later ones.
- A path byte with x step +7, y step +3 and a new size would be 0xFF, the end mark.
- R1 stays 32 and R2 stays 42 at the end. The next part has to change them, R2 only with `hs_mv`.
