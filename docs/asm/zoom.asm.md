# zoom.asm - the zooming logos and the wire box

Four logos in mode 1 slide in, zoom, and give way to the next; then a wire box turns in the same drawing code. The first overlay: the end of [credits.inc](credits.inc.md) copies it from cart page `ZM_PAGE` to 0x9000. It ends by jumping to [bobs.asm](bobs.asm.md). Background: [Zooming logos](../WRITEUP.md#zooming-logos). Scripts and lists: `tools/hwzoom.py`.

## How it works

**Slides** use the hardware: the script gives a start address (CRTC registers 12 and 13) and a soft scroll for each frame. Every pixel moves at 50 Hz and the CPU is nearly idle.

**Zooms** are drawn into the hidden one of two screens, 0xC000 and 0x0000. Every line is shown twice, so all work goes to pairs of lines. What changes between the old and the new content of that screen is a list of runs. A run is a first byte, n bytes of 0x00 or 0xFF, and a last byte. A list ends with "pokes" of two bytes for the few details that are not the same on both lines.

**Two stages.** A zoom has no time to decode anything, but a slide has. So the lists exist in two forms. In the cart they are a compact code. During the slides `zm_code` expands it into the RAM banks 0xC6, 0xC7 and 0xC0, some frames' worth at a time. During the zoom `zm_draw` pops the finished lists from the stack.

**Drawing.** `zm_draw` sets SP to the list. A run is two words: the screen address; the entry point with the middle's value in bit 0, and the "pens". The pens are one byte that holds the two end bytes: `Z_TAB` gives the first, the page after it the last. The middle is filled by jumping into `Z_FWD`, a chain of `ld (hl),a` / `inc l`, on the second line; then back to the left on the first line through `Z_BACK`, a mirror image with `dec l`. Both chains have the same layout, so the same low byte in IXL enters both, and only IXH changes.

**The end of a list** needs no test. It is a run whose entry is 0xF0, and there `Z_FWD` holds a jump to `zd_4`, which draws the pokes. Its address is `SCRATCH`, so its first byte goes nowhere.

**The box** runs through the same loop with another script. `zb_start` changes the frame to 256 lines, patches the script's page, the ink and the exit, and goes back to `zframe`. For the box the script copies other tables over `Z_TAB` and `z_dict`.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `OVL` = 0x9000 | 0x400 | the code and the variables `Z_PTR` .. `Z_CPY` |
| `z_dict` = 0x9400 | 512 | the 255 most common runs: entry bytes, on the next page pens |
| `Z_TAB` = 0x9800 | 512 | pens -> first byte, on the next page last byte |
| `Z_FWD` = 0x9A00 | 256 | 78 x `ld (hl),a` / `inc l`, a jump to `zd_2`; at 0xF0 a jump to `zd_4` |
| `Z_BACK` = 0x9B00 | 159 | 78 x `ld (hl),a` / `dec l`, a jump to `zd_3` |
| `BOB_OVL` = 0x9C00 | `BOB_N` | [bobs.asm](bobs.asm.md), copied here by the box's script |
| `SCRATCH` = 0x8C00 | 1 | the end run's write |
| 0xC000, 0x0000 | 16 KB each | the two screens |
| banks 0xC6, 0xC7, 0xC0 | | the lists (0xC0 = the normal RAM at 0x4000) |

Variables: `Z_WAIT` (frames without a record), `Z_FLAG` (the record's flags), `Z_DRAW` (bank, address of the list to draw), `Z_SPG` and `Z_SRC` (the code: page, address), `Z_BNK` and `Z_DST` (where the lists go), `Z_ROW` (the line pair's address), `Z_SP`, `Z_CPY` (page, from, to, bytes).

## Data formats

**The script**, a record a frame: flags, then in this order:

| Flag | Follows |
|---|---|
| 0x01 | R12, R13; also sets ink 3 |
| 0x02 | soft scroll |
| 0x04 | border: 0 or 0xFF |
| 0x08 | code from: page, address; lists to: bank, address (0 = go on where the last ended) |
| 0x20 | a list to draw: bank, address |
| 0x40 | a copy: page, from, to, bytes |
| 0x10 | nothing: expand a stretch of code in this frame |

0, n = nothing for n frames. 0xFF = the end.

**A list**, in words:

| Item | Words |
|---|---|
| run | address; low byte: 2 x (78 - n) \| the value's bit 0, high byte: pens |
| end of the runs | `SCRATCH`, 0x00F0 |
| pokes | count of the first round (high byte) and number of rounds (low byte), then per poke an address and two bytes |

**The code** that `zm_code` reads:

| Byte | Meaning |
|---|---|
| 0x00-0x4F | a run or poke at this column of the line pair; its pattern follows |
| 0x80-0xCF | the same, one line pair further down |
| 0x50-0x7F | go down 1-48 line pairs |
| 0xD0 | stop for this frame |
| 0xD1 | the line pair's address follows |
| 0xD2 | end of the runs; the pokes' word follows |
| 0xD3 | runs again |
| 0xD4 | the pokes' line of the pair, 0 or 8, follows |

A run's pattern is a number in `z_dict`; 0 = two bytes follow. A poke's pattern is a pens byte.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `zoom` | from `cr_end` | goes on into `zframe` | black, 200 lines, tables, both screens cleared |
| `zframe` | - | loops | a frame |
| `z_wait` | - | ends in `mus_go` | counts the frame, waits for the interrupt |
| `z_step` | - | A, BC, DE, HL | the record: scroll, colours; notes the jobs. At the end leaves the loop |
| `z_work` | - | all but IY | draw, copy, expand |
| `zm_code` | `Z_SPG` .. `Z_ROW` | AF, AF', BC, DE, HL | code -> lists, up to a 0xD0 |
| `z_copy` | `Z_CPY` | A, BC, DE, HL | a copy from a cart page |
| `zb_start` | from `z_step` | jumps to `zframe` | the change to the box |
| `z_down` | BC = a line pair's address | BC, A | the next line pair, wrapping in the 2 KB |
| `zm_draw` | `Z_DRAW` | A, BC, DE, HL, IX | draws a list |
| `z_make` | - | A, BC, DE, HL | builds `Z_TAB`, `Z_FWD`, `Z_BACK` |
| `zk_2` | HL = a page, C = opcode of the step, DE = where the chain goes on | A is kept; B; L = 0xF0 | writes one chain; `z_make` calls it for `Z_FWD` and falls into it for `Z_BACK` |

## Inner loop

A run, from the pop to the second chain:

```
zd_1:   pop   hl
        pop   de                  ; E = where to enter + the value, D = the pens
        ld    c,d
        ld    a,(bc)
        ld    (hl),a
        set   3,h
        ld    (hl),a
        inc   l
        inc   b
        ld    a,(bc)
        dec   b
        ld    d,a
        ld    a,e
        rra
        sbc   a,a
        res   0,e
        ld    ixl,e
        jp    (ix)                ; the second line, to the right
```

B is the page of `Z_TAB`. The first byte goes to both lines (`set 3,h` is one line down). The last byte waits in D. `rra` / `sbc a,a` make 0x00 or 0xFF of bit 0. The chain then writes n bytes to the right. `zd_2` writes the last byte on both lines, and `Z_BACK` fills the upper line on the way back. Each middle byte costs 3 NOPs a line. The source gives 50 NOPs a run + 6 a byte (adding up the instructions gives 52), and 15 for a poke.

## Interrupts and timing

- Interrupts are off but for the `halt` in `z_wait`, so SP may point into the lists. The kernel's interrupt only returns, as `C_ON` is 0.
- The raster line is 223 (`LINE`); in the box 255, the same moment.
- `tools/hwzoom.py` plans 10,300 NOPs a frame for drawing and expanding.
- Pen 3 stays black until the first picture: lists are being written into the 16 KB that is shown.

## Self-modifying code

| Operand | Written by | What |
|---|---|---|
| `zc_odd` + 1 | `zc_ctl`, `zc_rs` | 0 or 8: the pokes' line |
| `zc_val` + 1 | `zc_pk`, `zc_rs` | the jump to `zc_run`, or 0 = fall into the poke's way |
| `zs_ink` + 1 | `zb_start` | the ink set with a new screen |
| `zs_pg` + 1 | `zb_start` | the script's cart page |
| `zs_end` + 1 | `zb_start` | where the script's end goes: `zb_start`, later `BOB_OVL` |

## Traps

- The credits copy only 0x400 bytes, so all code must fit below `z_dict` (assert). `zoom` copies the dictionary itself.
- The kernel's `cr_clr` ends with `ei`; the `di` after it is needed.
- `z_step` is left by a jump at the script's end, so its return address is still on the stack. `zb_start` and `bob` pop it.
- A run must not cross a 256-byte page: the chains use `inc l` and `dec l`.
- `Z_FWD` and `Z_BACK` must be neighbouring pages in this order (`inc ixh`, `dec ixh`).
