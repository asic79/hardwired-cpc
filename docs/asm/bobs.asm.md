# bobs.asm - the shade bobs, and the raster interrupt of all later parts

Discs of 31 x 31 pixels move over a blue field, and every pixel under a disc gets one shade brighter. A text in mode 1 stands below. An overlay at `BOB_OVL` (0x9C00), copied by the box's script of [zoom.asm](zoom.asm.md); at its end it loads [spl.asm](spl.asm.md). Its interrupt `b_int` and helpers (`b_text`, `b_rom`, `hs_mv`) stay in RAM and serve the parts that follow. Background: [Shade bobs](../WRITEUP.md#shade-bobs). Tables, script and the discs' code: `tools/hwbobs.py`.

## How it works

**A disc** is unrolled code. For each byte under it the code does `ld e,(hl)`, `ld a,(de)`, `ld (hl),a`: read two pixels, look up "one brighter", write. D selects one of three tables: only the right pixel, both, only the left one. The masks for the disc's edge are thus in the tables' choice and cost nothing in the middle. Lines are done to the right and to the left in turns, so the pointer only has to go down at the end of a line.

There are six versions of this code. Four are for the pixel positions 0-3 in units of a mode 1 pixel inside a byte; they step with `inc l`. Two (positions 0 and 2) step with `inc hl` for discs that lie over the end of a 256-byte page. The table `B_COL` tells for each line where such a page end is.

**Where a disc goes.** Four numbers run through sine tables: y = YT[a] + YT[b] + 5, x = XT[c] + XT[d]. Every disc adds a step to each of the four. A *group* of discs starts from a place of its own, which moves by another step from group to group. Two sets of "add to the start, number of discs" are used in turns. The steps are the original's.

**A disc over line 199.** The screen has two parts: lines 0-199 at 0xC000, the rest at 0x4000. The disc's code goes down by adding 0x800, and corrects by a character row on overflow; that fails at line 200 and in the lower part. So `bd_low` cuts the disc. It puts a RET into the code just before the step to the critical row, calls the code, takes the RET out, and starts the next piece at that row with a new address. The table `B_ROWS` gives for every row its code address, first byte and D.

**The display.** Lines 0-3 and from 217 on are mode 1 with the text's inks; 4-216 are the field in mode 0. `b_int` changes mode, inks and border at both places. A picture slides down by a split below the field's start.

**The script** gives each frame a number of discs that fits, plus text, clearing and new displays.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `B_INC` = 0x9000 | 3 x 256 | one brighter: right pixel, both, left pixel |
| `B_XT`, `B_YT` = 0x9300, 0x9400 | 256 each | the paths |
| `B_LLO` = 0x9500 | 2 x 256 | a line's address: low bytes, high bytes. Used by `b_text` in later parts too |
| `B_ROWS` = 0x9700 | 6 x 128 | per shape and row: code address, first byte, D |
| `B_COL` = 0x9A00 | 224 | per line the column at a page's end |
| `B_SHT` = 0x9AE0 | 12 | the six shapes' code addresses |
| `E_BUF` = 0x9B00 | 32 | the display that is on |
| `BOB_OVL` = 0x9C00 | up to 0xBC00 | the code; the discs' at + 16 |
| 0xC000, 0x0000 | 16 KB each | the field's lines 0-199; 0xC000 for the discs |
| `LOWP` = 0x4000 | | rows 25-31: lines 200 on |

Variables: `B_PTR` (script), `B_EV` (the next event), `B_FLAG` (set at line 255), `B_ROM` (0 = upper ROM in, 8 = out), `B_MODE` (the Gate Array byte last set), `B_F` (the field's inks 0-3), `B_N` (discs to go), `B_Q` (discs left in the group), `B_V` (the four numbers), `B_REC` (the record's flags). The round's record is `B_G`, `B_GF`, `B_K`, `B_A0`, `B_A1`.

## Data formats

**A display** (32 bytes at `BT_DISP`): CRTC register 12, the first split line, then events:

| Byte | What |
|---|---|
| 0 | type: 1 split, 2 the field starts, 4 the field ends, 0 line 255 |
| 1 | split line (bytes 1-4 are there but not used in type 2) |
| 2-3 | address, high byte first |
| 4 | scroll |
| 5 | line of the next interrupt |

**The script** (`BT_SCR`), a record a frame: discs (0-15) | flags, then in this order:

| Flag | Follows |
|---|---|
| 0x20 | the display's number |
| 0x80 | a round: 22 bytes for `B_G` .. `B_A1`, 16 inks |
| 0x10 | text: how many, then each: line, x, bytes, data for 8 lines (bytes \| 0x80: clear, no data) |
| 0x40 | clear: how many, then each: end address, bytes / 16 |

The 22 bytes: the first group minus one step, a group's step, a disc's step (4 each), then twice what is added to the group's start (4) and the number of discs. The order inside the fours is Y, Y, X, X. 0xFF ends the script.

## Routines

### Jump table
| Address | What |
|---|---|
| `BOB_OVL` + 0 | to `bob` |
| `BOB_OVL` + 3 | to `b_int`; the kernel's `OVL_INT` |
| `BOB_OVL` + 6 | `bd_r`: the discs' code comes back here |

### The part
| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `bob` | a return address to drop | goes on into `bframe` | inks, rules, tables (two frames), rows cleared |
| `bframe` | - | loops | a frame: `b_wait`, `b_step`, music, `b_work` |
| `b_wait` | - | ends in `mus_go` | waits for `B_FLAG` |
| `b_head` | HL = a screen's first byte | A, BC, HL | lines 0-2 black, 3 white |
| `b_rule` | HL = a line | A = 0xFF, B, HL | a white line |
| `b_line` | HL, A = the byte | B, HL | a line of 80 bytes |
| `b_step` | - | A, BC, DE, HL | display and round; at the end loads [spl.asm](spl.asm.md) |
| `b_top` | - | A, BC, DE | first split line and screen from `E_BUF` |
| `b_work` | - | all but IX, IY | text, clearing, discs |
| `b_text` | HL = texts | HL behind; A, BC, DE | writes or clears pieces of 8 lines |
| `b_clr` | HL = a clear list | HL behind; AF, AF', B, DE | clears downwards, 16 bytes a turn |

### The discs
| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `b_discs` | A = how many | all but IX, IY | takes the upper ROM out, draws, puts it back |
| `b_rom` | A = 0, 8 or 0x0C | A, BC | ROMs: both in, upper out, both out |
| `bd_low` | L = line, E = byte, C = shape | - | a disc in two or three pieces |
| `bl_go` | A = row | jumps into the code | draws from this row on |
| `bl_row` | A = row | DE = its code, HL = that word's second byte | looks it up in `B_ROWS` |

### The interrupt
| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `b_int` | AF on the stack | all kept | an event |
| `bi_fr` | from `b_int` | | line 255: first split, `B_FLAG`, the events from the start; leaves through `bi_hk` |
| `bi_top` | from `b_int` | | the field starts: mode, inks 0-3, border |
| `bi_bot` | from `b_int` | | the field ends: mode 1, the text's inks, black border |
| `hs_mv` | D = R0, E = R2 value, B = wait; interrupts off | A, BC | moves the picture sideways without losing sync; called by later parts |

## Inner loop

The discs' code is generated by `shape` in `tools/hwbobs.py`. A byte is 6 NOPs plus 1 for `inc l` (2 for `inc hl`); a change of table is `inc d` or `dec d`, 1 NOP. Between two lines stands a step of 10 bytes: `ld bc,` 0x0800 + dx, `add hl,bc`, `jr nc` over `ld bc,0xC050` and `add hl,bc`. A whole disc is 1,750 to 1,950 NOPs. BC, DE and HL are all in use, so the four numbers live in BC' and DE':

```
bd_2:   exx
        ld    a,c
bd_k0:  add   a,0
        ld    c,a
        ld    a,b
bd_k1:  add   a,0
        ld    b,a
        ld    a,e
bd_k2:  add   a,0
        ld    e,a
        ld    a,d
bd_k3:  add   a,0
        ld    d,a
```

The operands are the steps of this round, written there by `bd_g`. The code address is then pushed and reached with RET (`bd_4`), and the code ends with a jump to `bd_r`.

## Interrupts and timing

- Up to 5 raster interrupts a frame. Each comes three lines above its event's line. The split is written before the next line's display ends; scroll, mode and inks at the end of the line after that. `TOP_DLY` and `BOT_DLY` place the mode change in the line.
- Interrupts stay on for the whole part. The drawing changes the paging through `R_CUR`, and the ROMs through `B_ROM`.
- `b_rom` and `b_int` both write the Gate Array's mode. `b_rom` compares afterwards: if `b_int` has changed `B_MODE` meanwhile, it writes once more. Turning interrupts off instead makes a scroll come a line late.
- The tool plans 9,750 NOPs a frame for text, clearing and discs.
- `hs_mv` waits for the vertical sync, lengthens or shortens one line with R0 behind its horizontal sync, and changes R2 in the next line. From sync to sync it stays 64 characters. The source names the values: DE = 0x432A, B = 8 (4 characters to the right) and DE = 0x3B2E, B = 7 (back).

## Self-modifying code

| Operand | Written by | What |
|---|---|---|
| `bd_k0` .. `bd_k3` + 1 | `bd_g` | a disc's steps |
| `bd_4` + 2 | `bd_3` | low byte of the shape's entry in `B_SHT` |
| `bt_x` + 1 | `b_text` | the text's column |
| `bl_x`, `bl_y`, `bl_t` + 1 | `bd_low` | byte, line, table of the cut disc |
| the discs' code | `bd_low` | a RET in place of the step's first byte (0x01), then back |
| `bi_hk` + 1 | later parts | what follows at line 255, e.g. `s_fr` |
| `bi_sh` + 1 | later parts | the screen (address high byte) of the first split |
| `bi_md` + 1 | later parts | the field's mode |
| `bi_bo`, `bi_top`, `bi_bot`, `bi_t1`, `bi_t2` | later parts | border, own handlers, the text's inks |

## Traps

- Never clear with the stack here. 0x0000 and 0xC000 are under ROMs: an interrupt would push its return address there and could not read it back. That is why `b_clr` uses `ld (hl),a`.
- `b_clr` steps with `dec l` inside 16 bytes: end addresses must be multiples of 16.
- The upper ROM must be out while discs are drawn (they read the screen at 0xC000), but in for text and script. `b_work` does the text and the clearing first.
- `B_F` must be ready before the event at the field's start; `bi_top` copies it in every frame.
- The labels in the export list of `build_hw.sh` (`build/bobs_s.inc`) are an interface. Later parts patch them and count bytes from them.
- The code must end below 0xBC00 and inside `BOB_N` (asserts).
