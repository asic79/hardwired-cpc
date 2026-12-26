# splbank.asm - the B-splines' line drawing

Draws one picture: the twelve edges of a cube and a curve through a list of points, in mode 1 on 200 lines. First it erases what that screen showed before. The code runs in RAM bank 0xC6 at 0x4000, called by [spl.asm](spl.asm.md). Background: [Bouncing B-splines](../WRITEUP.md#bouncing-b-splines). `tools/hwspline.py` generates the unrolled line cells; [spl_v.inc](spl_v.inc.md) has the shared variables.

## How it works

**A line is a walk through cells.** There is a piece of code, a cell, for every position (x & 3, line & 7) a pixel can have in its byte and character row. A cell knows its position, so all operands are constants:

1. set the pixel with `set n,(hl)` (two of them for pen 3);
2. steep lines: go one line down with `set` or `res` on the one to three bits of H that change;
3. `add a,e`: the short side is added to the error;
4. carry: go one pixel across, `add a,c`, and jump to the cell for that position; else fall into the next cell.

The cells exist 12 times: three pens, steep or flat, to the right or to the left. B counts the character rows of 8 lines (steep) or the bytes (flat), so there is no counter a pixel.

**The end of a line.** The last pixel can be anywhere in a cell chain. `s_line` finds the cell of the last pixel. When only the last row or byte is left (B = 0), a `jp (ix)` is written behind that cell's SET. IX holds the way out. After the line the two bytes are put back.

**Notes instead of clearing.** SP points to a list of notes while a line is drawn. At the start of a line and at every new row or byte the cell does `push hl`. The steep notes stand for 8 lines of one byte column, the flat ones for a single byte. When the same screen is drawn again, `s_pic` pops the notes and clears exactly these places. Each screen has its own two lists. Their lengths are rounded up to 4 and 16 entries by repeating the last one, so that the clearing loops can be unrolled.

**Overlaps.** Pixels are only set, never cleared in between: where a pen 1 and a pen 2 line meet, the pixel has pen 3.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `SC_T` = 0x4000 | 3 x 256 | cell addresses, a page a pen |
| `SC_YLO` = 0x4300 | 2 x 256 | a line's offset in the screen: low bytes, high bytes |
| 0x4500 to `SC_END` | | the cells |
| behind them | | this file's code |
| `S_REC` = 0x9700 | | the picture |
| `S_ENDS` = 0x97C0 | 8 | where the notes end: screen 0 steep, flat, screen 1 steep, flat |
| `S_TS`, `S_TF` | 2 each | the ends of the notes being written |
| `TR_S0`, `TR_F0`, `TR_S1`, `TR_F1` | | where the four lists start; they grow downwards |
| 0xC000 / 0x0000 | 16 KB | screen 0 / 1, read and written |

## Data formats

**`S_REC`**

| Offset | What |
|---|---|
| 0 | the byte of the screen's line where x = 0 is |
| 1-2 | the edges' pens, bit 0 = the first edge: 1 = seen from the front (pen 1), 0 = from the back (pen 2). 0x8000: draw nothing |
| 3 | number of the curve's points |
| 4-19 | 8 corners: x, line |
| 20 on | the points: x, line. Line 0 = a gap, no line to or from it |

**An index into `SC_T`** (low byte): bit 7 steep, bit 6 to the left, bits 5-3 line & 7, bits 2-1 x & 3.

`s_edge` lists the twelve edges as pairs of offsets into the page of `S_REC`.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `s_pic` | A = screen 0 / 1; `S_REC` | all registers, also the second set | erases the old picture, draws the new one |
| `sp_pad` | HL = a list's end, DE = its start, B = mask (6 or 30) | DE = the new end; A, HL | rounds the list up |
| `s_line` | D, E and H, L = x, line of the two ends | A, BC, DE, HL, IX, IY, second set | a line; nothing if the ends are the same |

In a cell: HL = screen address, A = error, E = short side, C = -(long side), B = rows or bytes to go, SP = notes, IX = the way out. In the other register set HL points to the last cell's end and BC holds its old two bytes.

`s_line` always draws downwards, or to the right when both ends are on one line; it swaps the ends if needed. The error starts at (short - (long + 1) / 2) / 2 - short, which gives the original blitter's pixels.

## Inner loop

The cells are generated, so they are not in this source. Counted from the generator: a flat pixel without a step is `set` (4 NOPs), `add a,e` (1), `jr c` not taken (2) = 7 NOPs. A steep one has 2 more for each bit of H that changes, so 9 to 13. Pen 3 has a second SET, 4 more.

The clearing loop for steep notes (one of four copies):

```
        pop   hl
        res   3,h
        res   4,h
        res   5,h
        ld    (hl),a
        set   3,h
        ld    (hl),a
        set   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        set   5,h
        ld    (hl),a
        set   3,h
        ld    (hl),a
        res   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
```

Bits 3-5 of H are the line in the character row. After the start at line 0 they run in Gray code order, 0, 1, 3, 2, 6, 7, 5, 4, so every step changes one bit. That is 39 NOPs for 8 bytes: 3 for the POP, 8 x 2 for the writes, 10 x 2 for the bits.

## Interrupts and timing

- Interrupts stay on. While drawing, SP is at the end of a list, and an interrupt pushes below it: free space, 80 bytes are kept. While clearing, it pushes over notes that are already popped.
- The largest pictures take 44,900 NOPs. `tools/hwspline.py` runs this code to count each picture and gives it two frames up to 29,600 NOPs, else three.

## Self-modifying code

All in this file, by `s_pic` and `s_line`:

| Operand | What |
|---|---|
| `sp_sp`, `sl_sp` | SP, to be put back |
| `sp_c0`, `sp_c1`, `sp_f` | starts of the two lists, end of the flat one |
| `sp_e` | the screen's place in `S_ENDS` |
| `sl_scr` | the screen's high byte: 0xC0 or 0 |
| `sl_t0`, `sl_t1` | the pen's page and the first / last cell |
| `sl_po` | 2 or 4: bytes of the SETs before the end jump |
| `sl_xo` | the byte where x = 0 is |
| `sl_a`, `sl_e`, `sl_bc`, `sl_h` | error, short side, rows and long side, address |
| a cell | `jp (ix)` behind the last pixel's SET, for one line |

## Traps

- Both ROMs must be out: `set n,(hl)` reads the screen at 0xC000 and 0x0000.
- The code patches itself, so it must run in RAM, and only one line can be drawn at a time.
- `S_REC` must stay in one page: `s_edge` and the points are read with `inc l`.
- A line of the picture with number 0 means a gap in the curve, so a point cannot be there.
- The notes' lists lie close together. A picture with more or longer lines needs their room checked; `hwspline.py plan` prints the lowest ends.
