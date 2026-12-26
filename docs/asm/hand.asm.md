# hand.asm - the hand that wipes the valley away

A hand with a sponge comes from below, moves over the chequered valley, wipes it off and leaves. The hand is one still picture on all 16 sprites, moved 50 times a second. Included at the end of [valley.asm](valley.asm.md) (cart page 75); [dots.asm](dots.asm.md) jumps to `h_go` when the cube of dots is gone. The next part is [ice.asm](ice.asm.md).

See also: [the part in the write-up](../WRITEUP.md#chequered-valley-balls-dot-ball-hand), the converter and model `tools/hwhand.py`.

## How it works

**The picture.** Fourteen sprites are the hand, magnified by two in both directions; two are the arm, magnified by four. They are loaded once. After that a frame only needs 16 new places: the hand's place plus each sprite's fixed offset.

**The way** is stored as differences, one byte in x and one in y for each of 512 frames. The interrupt adds them up. If a frame was missed, it adds several until it has caught up with `G_T`.

**The wiping** is independent of the hand's place. The valley is divided into 54 x 80 cells, each 4 x 2 pixels: one byte in two lines. A table gives the time at which each cell goes, measured in the original. The foreground looks through the whole table again and again and clears every cell whose time has come. The entry then becomes 255, which no time reaches. No sorting is needed, and a cell is only as late as one pass takes.

## Memory

| Address | Size | What |
|---|---|---|
| `H_WAY` 0x8C00 | 512 + 512 | the way: x differences, y differences |
| `H_VAR` 0x9500 | | the variables |
| `H_TAB` 0xA000 | 54 x 80 = 4320 | the cells' times; before that the buffer for unpacking the sprites' pictures |
| 0x9DFE | downwards | the stack |
| 0x4000 | | the ASIC while the pictures are loaded, then the standard RAM with the valley |

## Data formats

**A cell's time**: (frame - `HND_G0`) / 2, from 1 on; 255: it is gone.

**A sprite** (`h_spr`, 5 bytes): x offset times 2 (word), y offset (word), magnification (10: x2 both ways, 15: x4 both ways).

**`h_rows`**: 54 words, the screen address of every second line of the valley.

**`H_T` ... `H_NUM`**: the frame the place belongs to, pointer into the way, x, y, x times 2, sprites loaded so far.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `h_go` | page 75 mapped, ASIC at 0x4000 | falls into `h_loop` | variables, way, the top three sprites; takes the hooks `wf_pg`, `wf_nc`; the other sprites; the table; then the standard RAM at 0x4000 |
| `h_pic` | HL packed, DE = the first sprite's pixels, BC = 256 x sprites | `H_NUM` + sprites; A, BC, DE, HL | unpacks to `H_TAB`, copies into the ASIC |
| `h_loop` | `G_T` | the valley's bytes, `H_TAB` | one pass through the table; after `HND_TE` one with limit 254, which clears all that is left |
| `h_end` | | | maps page 77 and enters it at 0xC000 |
| `h_sw` | page 75, ASIC at 0x4000 | inks, sprites | every frame at line 255 (hook `wf_nc`): black above the valley, the first time the 14 inks; the way; the places. Outside `HND_T0` ... `HND_TE` all sprites off |

## Inner loop

The search, 16 cells a round, unrolled:

```
hl_4:
        DUP   15
        cp    (hl)
        jr    nc,hl_hit
        inc   l
        EDUP
        cp    (hl)
        jr    nc,hl_hit
        inc   hl
        dec   iyh
        jp    nz,hl_4
```

A = the time now, HL = the cell, IYH = groups of 16 left in the row. A cell that stays costs 5 NOPs: compare 2, jump not taken 2, `inc l` 1. The 16th needs `inc hl` and the count, 11. A row of 80 is about 460 NOPs, a pass without a hit about 24,700.

At a hit (`hl_hit`) the cell's column is L - IYL. It is added to the row's address in DE, two bytes are cleared, and the group of 16 starts again from its first cell.

## Interrupts and timing

- The table is searched in the time the frame interrupt leaves. The notes give 8 frames as the longest a cell is late.
- The top sprites are loaded first, because the hand comes from below; `h_sw` shows only the `H_NUM` that are there.
- The raster interrupt for the valley (`x_val` in stars.asm) goes on.

## Self-modifying code

None, apart from the hooks `wf_pg` and `wf_nc` in the frame interrupt.

## Traps

- `H_TAB` must start on a multiple of 16, and a row must be a multiple of 16 cells: `inc l` inside a group and `and 0xF0` after a hit depend on it.
- `H_TAB` ends at 0xB0DF. From 0xB100 on is code of stars.asm that is still running.
- A row of the picture may continue at the beginning of its 2 KB block: `hl_hit` checks bit 3 of the address's high byte for it.
- The pictures can only be loaded while the ASIC is at 0x4000, the valley only be wiped while the RAM is there. The order in `h_go` matters, and `S_CFG` must agree, since the frame interrupt restores from it.
- `HND_TE` - `HND_T0` must be a multiple of 256: `h_sw` compares the high byte only.
