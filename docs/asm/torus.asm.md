# torus.asm - the dot torus: 704 new dots a picture, 2816 on the screen

A torus of dots turns and changes its shape. A new picture comes every second frame, and the last four pictures stay on the screen, each older one darker. The whole field rises into its place at the start and leaves at the top at the end. This file makes the curves, draws the dots, and adds its own work to the twist scroller's frame interrupt.

See also: [the part in the write-up](../WRITEUP.md), [the working notes](../DETAILS.md), the converter `tools/hwtorus.py` (the numbers and a model), [twist.asm](twist.asm.md) (its page holds this code, its frame interrupt goes on), [cube.asm](cube.asm.md) (the next part).

## How it works

**No 3D.** There are two curves, x(j) and y(j), each the sum of two sines with different steps. Dot i of the picture with time n is at (x(n + i), y(2n + i)). So a picture is a walk along two tables, with starting points that depend on the time.

**Curves as ready operands.** `gen` works the curves out once, when the part starts. An entry of x is a byte offset in the row and a mask for the left or the right pixel of that byte. An entry of y is the address of the line's first byte. Setting a dot is then an addition and an OR.

**Every fourth dot.** A picture has the dots i = 0, 4, 8, .. (`TOR_K` = 4). The start is shifted by 0, 2, 1 or 3 (`q_ord`), so four pictures in a row take turns. To walk with a step of 4 without extra work, each curve is stored as four *sets*: set s holds the entries s, s + 4, s + 8 ..., one after the other.

**A bitplane for each picture.** The screen is mode 0: a pixel has 4 bits, and each of the last four pictures has one of them (`q_pl`). A new picture wipes only the bit of the oldest one and sets it again for the new dots. The 16 inks are chosen so that a pen shows the shade of the *newest* picture among its bits. When the new picture comes, another of four ink tables is shown, and all older dots get darker without being touched.

**SP reads y, DE reads x.** In the drawing loop `pop hl` fetches a line address, (DE) gives byte and mask. Wiping needs no list of its own: `q_ring` keeps for each plane where in the curves its picture began, and the wiping loop walks the same way again.

**Interrupts while SP is in the data.** An interrupt pushes 4 bytes over the curve y, just below SP. A copy of the curve is 0x2000 higher in the same bank. Every interrupt ends in `q_out`, which sees that SP was in the curve, saves the return address and AF from there, and puts the 4 bytes back from the copy.

**The way in and out.** Only addresses change. `q_list` makes a list of events with up to two extra splits: some rows of characters come from an empty screen area (`BLANK`), the others from the torus' screen (`FIELD`). The rows for each picture are in two short tables, `q_ins` and `q_outs`.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `TOR_ORG` = 0xF000, cart page 71 | 4 KB | this file: the beginning runs here, the rest is copied to RAM |
| 0x0000 (RAM, lower ROM out) | 4 x `TOR_NX` x 2 = 6656 | the curve x, set after set |
| bank 0xC6, `QY` = 0x4008 | 4 x `TOR_NY` x 2 = 7648 | the curve y, set after set; 8 bytes are free below it |
| bank 0xC6, `QY` + 0x2000 | the same | its copy, with the 8 bytes below |
| 0xC000 | 16 KB | the torus' screen; its first line is `TOR_ROWS` = 2 rows of characters below the field's |
| `Q_IORG` 0x9C60 .. 0x9D7F | | the interrupt's part and its variables |
| `Q_ORG` 0xA000 | below `Q_SIN` | the drawing code, its variables, `q_inks`, `q_ins`, `q_outs` |
| `Q_SIN` 0xAC00 | 4 x 256 | four sines, x first, then y |
| `Q_LIN` 0xB000 | 2 x 256 | a line's address on the screen: low, high |
| `BLANK` = CRTC address 0x1140 | 17 rows | empty rows behind the captions; twist.asm has cleared them |
| `FIELD` = CRTC address 0x3000 | | 0xC000 |
| `E_BUF` | 32 | the raster interrupt's events (bobs.asm) |

Variables: `Q_RDY` (1: a picture is ready), `Q_TT` (when it is due), `Q_LST` (its events), `Q_NTOP`, `Q_TOP` (first address of the next and of the present picture), `Q_INK` (its inks), `Q_T` (time of the next picture to draw), `q_u` (its plane), `Q_LATE` (pictures whose time had passed).

## Data formats

**Curve x**, 2 bytes: byte in the row (0-79), mask 0xAA (even pixel) or 0x55 (odd pixel). ANDed with the plane's mask it leaves one bit.

**Curve y**, 2 bytes: address of the first byte of the line.

**`q_gen`**, 14 bytes for each of the 8 sets, read through IX by `gen`:

| Offset | What |
|---|---|
| 0 | the address behind the set's end |
| 2 | how many: low byte, high byte (+ 1 if the low byte is not 0) |
| 4, 6 | the two sines' phases for the last entry (65536 = a turn) |
| 8, 10 | the two steps from one entry to the one before (negative) |
| 12 | page of the first sine |
| 13 | 0 = x, 1 = y |

**`q_ring`**, 4 x 4 bytes: for each plane the address of its first entry in x, then in y. A high byte of 0 in the y address means that the plane is still empty.

**`tor_d.bin`** (at `TOR_DAT`): four sines of 256 bytes, four ink tables of 16 words (one for each newest plane), `TOR_NI` = 13 bytes for the way in, `TOR_NO` = 14 for the way out. A byte is the first row of the field: 0 = in place, 1-24 = so many rows below, 25 = not to be seen, negative = so many rows above.

**Events** (as `b_int` reads them): 6 bytes: kind 1, split line, address high, low, scroll, line of the next interrupt. `Q_NEW` holds at most `Q_LEN` = 31 bytes: the field's beginning, two events of `ql_ev`, the 13 bytes of `q_tl`.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| (start) at `TOR_ORG` | twist.asm jumps here; page 71 at 0xC000 | goes to `q_main` | installs the interrupt's part, waits until the empty field is on, copies code and tables, makes lines, curves and copy |
| `gen` | IX = a record of `q_gen` | AF, IY, both register sets | makes one set, last entry first |
| `q_first` | from `wf_nc`, line 255 | goes on at `q_sw` | once: ends the twist scroller's own line loop, switches the statue's sprites off |
| `q_sw` | from `wf_nc`, every frame, ASIC page in | AF, BC, DE, HL | if a picture is ready and due: its events, inks, first address; always writes the first address |
| `q_out` | `G_ISP`; the end of every interrupt | - | returns, and mends the curve y if SP was in it |
| `q_main` | - | does not return | clears the screen, then `q_go`: one picture after the other |
| `q_adr` | HL = an entry's number, BC = `q_x0` or `q_y0` | HL = its address; AF, BC | set = number & 3, place in it = number / 4 |
| `q_list` | HL = the picture's time | `Q_NEW`, `Q_NTOP`; all but IX, IY | the display for that time |
| `ql_ev` | A = row, HL = CRTC address, DE = where to write | DE moved on; A, HL | one split event at line 8 x A + 7 |
| `q_end` | when the next picture's time is after `TOR_END` | does not return | ROMs in, bank out, page `CUB_PAGE`, jump to cube.asm |

### gen

Four values per entry have to move on: two phases and two steps. They are in the two register sets, DE = phase and BC = step in each; H is the sine's page and L gets the phase's high byte. IY counts. For x the sum is halved: the carry says odd or even pixel, and `sbc a,a` / `xor 0xAA` turns it into the mask. The entries are written with `push`, from the end of the set down. An interrupt therefore spoils only what is not yet written.

### q_go

1. Wait until `Q_RDY` is 0.
2. Take `Q_T`. If that time has passed, take the next even time after now and count it in `Q_LATE`.
3. Make the event list. n = time - `TOR_TB`.
4. The first dot is entry n + order for x, rounded down to a multiple of 16 inside its set, and n more for y.
5. Wipe the plane's old picture, if there is one. Note the new start in `q_ring`. Draw.
6. `Q_RDY` = 1. The interrupt shows it when `G_T` reaches `Q_TT`.

## Inner loop

A new dot, 15 times in a row (the 16th uses `inc de` at its end):

```
        dup   15
        pop   hl
        ld    a,(de)
        inc   e
        ld    c,a
        add   hl,bc
        ld    a,(de)
        inc   e
        and   ixh
        or    (hl)
        ld    (hl),a
        edup
```

| Instruction | NOPs | What |
|---|---|---|
| `pop hl` | 3 | the line's address, from the curve y |
| `ld a,(de)`, `inc e`, `ld c,a` | 4 | the byte in the row, from the curve x; B is 0 |
| `add hl,bc` | 3 | the dot's address |
| `ld a,(de)`, `inc e` | 3 | the pixel's mask |
| `and ixh` | 2 | IXH = this picture's plane: one bit is left |
| `or (hl)`, `ld (hl),a` | 4 | set it |

19 NOPs a dot. The wiping loop skips the mask (`inc e` twice), and does `and ixh` with the plane's complement: it clears both pixels' bits of that plane in the byte. That is 17 NOPs a dot. With the ends of the blocks of 16 this makes about 13,640 + 12,230 NOPs for a picture. IXL counts `TOR_N` / 16 = 44 blocks.

`inc e` instead of `inc de` works because every start is a multiple of 16 entries = 32 bytes, so a page of x can only end between two blocks.

## Interrupts and timing

- The twist scroller's frame interrupt goes on: music first, then `q_sw` through the patched call `wf_nc`. With `W_FG` = 0 it also does the music's unpacking and the captions.
- 25 Hz: a picture may take two frames, less what the interrupts take. `Q_T` moves on by 2.
- `Q_RDY` hands a picture over. The drawing code works on the visible screen: there is only one. The wiped bits belong to the oldest picture. Until the inks change, the new dots have the shade of that plane, the darkest one.
- Raster lines: 1 (the field begins), 8 x row + 7 for the splits of the way in and out, each followed by an interrupt 2 lines later, 214 and 255.

## Self-modifying code

| Operand | Patched by |
|---|---|
| `wf_nc` (a call in twist.asm's `w_fr`) | the start: `q_first`; then `q_first`: `q_sw` |
| `w_out` (twist.asm) | the start: becomes `jp q_out` |
| `bi_bo` + 6 .. + 8 (bobs.asm) | `q_first`: `pop hl` / `jr bi_out` again, which twist.asm had replaced |
| `qo_pc` + 1, `qo_sp` + 1 | `q_out`: where to return, with which SP |

## Traps

- **ROM states.** `W_ROM` = 0x04 (lower ROM out) while the curves are made, 0x0C (both out) while drawing, since the screen at 0xC000 and the curve x at 0x0000 are read. `bank_in` is in the lower ROM and must be called before. `W_ROM` is also what the frame interrupt sets again at its end.
- **q_out** tests only the high byte of `G_ISP`: 0x40-0x5F means "in the curve". No other stack may be there.
- While the sets of y are being made, `q_out` restores from a copy that does not exist yet. That is harmless for places not yet written.
- An interrupt near the start of a set writes into the end of the set before it. The last two entries of a set are never drawn.
- Asserts: `TOR_NX` a multiple of 16, `TOR_K` = 4, `TOR_N` a multiple of 16, the curve y below 0x6000, the interrupt's part below 0x9D80, the tables below `Q_SIN`.
- `q_sw` always copies `Q_LEN` = 31 bytes to `E_BUF` + 2. The last one falls on 0x9B20, behind the buffer's 32 bytes: the first byte of `w_go` in twist.asm, which does not run any more.
- The file must fit behind the twist scroller's data, from 0xF000 to the page's end. `build_hw.sh` checks the total.
