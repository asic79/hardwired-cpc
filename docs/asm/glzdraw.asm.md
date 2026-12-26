# glzdraw.asm - the glenz vectors: edges and fill

Draws one picture of the transparent solid in mode 0, 72 pixels (36 bytes) wide, in cells of two lines. Each edge leaves one mark per pixel column in a store; then each byte column is filled downwards by XOR and goes straight to the hidden screen. Input are the corners and edge pens of [glzcalc.asm](glzcalc.asm.md); the main loop is [glenz.asm](glenz.asm.md). See [the write-up](../WRITEUP.md#glenz-vectors); converter and model: `tools/hwglenz.py`.

## How it works

**Marks.** A column's pen only changes where an edge crosses it. So an edge writes into each pixel column one XOR value: the bits of the pen that change there. The store has a page for each byte column (0x40-0x63) and in it a byte for each cell. Both transparent layers are bits of the same pen, so one pass handles both.

**Edges as chains of code.** `ch_r` and `ch_l` are unrolled: one small piece for each pixel column, alternately for a left and a right pixel. An edge of n columns jumps in n pieces before the end and runs to the RET. The two chains differ in the kind of pixel they end in. `g_edge` pushes the entry address and leaves by RET, so entering the chain costs no patching; the chain's own RET goes back to the edge list.

**The outline.** `g_fill` must know where each column begins and ends. Outline edges use other chains, `ch_top` or `ch_bot`, that also note the cell of their mark in `G_TOPS`. These pieces are tied to their column, so the edge enters at its first column, and a RET is written over the piece behind its last one and taken out afterwards.

**Slopes** are quotients by logarithm: `S_EXP`[`S_LOG`[dy] - `S_LOG`[dx]], an 8.8 fixed point number. `S_EXP` has separate pages for negative results.

**Folded shapes.** If the outline crosses a column more than twice, the notes are only those of the last edge. This is detected by its total length: more than twice the distance from its first to its last column. Then `gx_box` gives every column the highest and the lowest corner of the whole object.

**Fill.** SP points to the first mark, A is the running pen byte. `POP DE` fetches the marks of two cells; each is XORed into A and A is stored on two lines. Then the marks are cleared with `PUSH HL` over the same memory, going back up.

**What the screen had.** Each screen has its own page of notes: from which to which cell each column was filled last time. The new pass covers both the old and the new range. Outside the object A is 0, so the old picture is erased by the same loop.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| bank 0xC6 at 0x4000 | up to 16 KB | everything below, and the code |
| pages 0x40-0x63, bytes 0-127 | 36 x 128 | the marks (`G_MARK`), all zero between two pictures |
| the same pages, bytes 128-255 | | small tables, then the edge list |
| `S_TOP`, `S_BOT` (+ 1 page: high bytes) | 73 | address in `ch_top` / `ch_bot` for pixel column x, at 0x81 + x |
| `ELIST` * 256 + 0x80 | the rest of the upper halves | the unrolled edge list, with jumps from one half page to the next |
| `S_LOG` | 1 page | 40 * log2 of 0-89 |
| `S_EXP` | 8 pages | positive low (2 pages), high (2), negative low (2), high (2) |
| `S_END` | 2 pages | entry of `ch_r` (at n) and `ch_l` (at 0x80 + n) for n columns, low and high bytes |
| `S_ROW` | 2 pages | words, index = cells: entry of the fill; + 0x80 entry of the clearing; next page: a cell's address on the screen |
| `G_TOPS` = 0xB400 | 3 x 144 | notes, see below |
| `G_TSTK` = 0x9E00 | | stack between two columns |

## Data formats

- **`G_TOPS`**, page 0, 4 bytes a byte column: first and last marked cell of the left pixel, first and last of the right pixel. Empty: 255, 0, 255, 0. `g_fill` sets them back as it reads them.
- **`G_TOPS`**, pages 1 (screen 0x0000) and 2 (screen 0xC000), bytes 4c + 2 and 4c + 3: the first cell and the cell after the last one filled there.
- **`EDGES`** (in `glz_n.inc`): 72 lines `EDGE e,va,vb`. Each is code that loads DE = corner va, HL = corner vb, A = the byte in `G_EV`, and calls `g_edge`.
- A cell c is shown on field lines 2(c - 12) and the one after.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `g_pic` | `G_XY`, `G_EV`, `S_SCR` | all registers; `S_SCR` flipped | one picture: saves SP, runs the edge list, which ends with a jump to `g_fill` |
| `g_edge` | DE, HL = two corners (E, L: x + 0x81; D, H: y), A = pen bits | AF, AF', BC, DE, HL, IX | marks of one edge; nothing for an upright one. Ends in a chain by RET |
| `ch_r`, `ch_l` | HL = y (8.8), BC = slope, D = page, IXL / IXH = left / right pixel's bits | A, DE, HL | inner edges, last pixel right / left |
| `ch_top`, `ch_bot` | the same | the same, `G_TOPS` | outline edges, with notes |
| `gx_box` | `gx_min`, `gx_max`, `G_XY` | `G_TOPS` page 0 | the whole object's first and last cell for all columns |
| `g_fill` | the marks, `G_TOPS` | returns from `g_pic` | waits until the picture before is shown, takes the other screen, fills and clears all 36 columns |

## Inner loop

The first two cells of an unrolled row of the fill (`gf_rows`). HL = screen, BC = 80 - 0x3000, SP = marks:

```
        pop   de
        xor   e
        ld    (hl),a
        set   3,h
        ld    (hl),a
        xor   d
        set   4,h
        ld    (hl),a
        res   3,h
        ld    (hl),a
        res   4,h
        set   5,h
        pop   de
```

- `POP DE` (3 NOPs): E = this cell's mark, D = the next one's.
- `XOR E`, `LD (HL),A`, `SET 3,H`, `LD (HL),A` (1 + 2 + 2 + 2): the pen, on the cell's two lines, 0x800 apart.
- The next cell goes the other way: `SET 4,H` leads to line 3, then `RES 3,H` to line 2. Changing one bit at a time avoids any address sum.
- `RES 4,H`, `SET 5,H`: lines 4-7 of the character row.
- The next two cells follow with the same code up to the second `RES 3,H`. Then bits 4 and 5 of H are set, and `ADD HL,BC` takes them out and goes to the next character row.
- Four cells = 8 screen lines of one byte: 45 NOPs, counted from the listing.

The number of cells is always even: the first is rounded down to an even one, the end up to a multiple of 4. So there are two kinds of entry, 31 bytes (a full row) or 14 bytes (its second half) apart.

An inner edge costs 10 NOPs in a left and 11 in a right pixel column:

```
        macro DOT_L
        add   hl,bc
        ld    e,h
        ld    a,(de)
        xor   ixl
        ld    (de),a
        endm
        macro DOT_R
        add   hl,bc
        ld    e,h
        ld    a,(de)
        xor   ixh
        ld    (de),a
        inc   d
        endm
```

## Interrupts and timing

Interrupts stay on while SP is in the marks. One that comes during the fill pushes its return address and AF over marks that are already popped; the clearing pass goes 4 cells further up than the fill began for that reason. One that comes after the last PUSH leaves 4 dirty bytes below the cleared range. So after each column SP goes to `G_TSTK`, and if `G_DIRTY` is set (by the interrupt's exit in `glenz.asm`) those 4 bytes are cleared too (`gf_dirt`).

An inner edge may have marks up to 2 cells outside the outline's notes. So the fill begins 2 cells higher, and the clearing goes 2 cells further down for rare strays.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `gp_sp` | `g_pic` | the caller's SP |
| `gx_sum`, `gx_min`, `gx_max` | `g_edge`; reset in `g_fill` | the outline's columns in all, first and last corner x |
| `ge_j`, `ge_4` | `g_edge` | entry of the outline's chain; where the RET is taken out again |
| a piece of `ch_top` / `ch_bot` | `g_edge` | 0xC9 (RET) for one edge, then 0x09 (ADD HL,BC) again |
| `gf_s` | `g_fill` | high byte of the screen: 0xC0 or 0 |
| `gf_o` | `g_fill` | the screen's page of notes |
| `gf_c`, `gf_j` | `g_fill` | end of the marks to clear (SP), entry of the clearing |

## Traps

- The lengths of the pieces are built into the tables: 6 / 7 bytes a pixel in the inner chains, 10 / 11 in the outline's, 31 / 14 in the fill. Only the fill's row has an assert. A change means a change of the table formulas at the top.
- The first instruction of each piece must be `ADD HL,BC`: that is the byte that is patched and restored.
- The file needs `glz_n.inc` from `tools/hwglenz.py` and writes its binary itself (`savebin`): the edge list is assembled last, with an `org` back to lower addresses.
- `S_LOG` ends at 89, so an edge may be 89 cells high or wide at most.
- `g_fill` reads `S_RDY` in a loop: without the interrupt that clears it, the code hangs.
- Cells 0-127 must be enough for everything, strays included: bit 7 of the index belongs to the tables.
