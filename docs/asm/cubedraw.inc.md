# cubedraw.inc - polygon shapes drawn as differences

This file draws the solid shapes of four parts: the [glass cubes](cubes.asm.md), the [light cubes](light.asm.md), the [ship](ship.asm.md) and the ship in front of the [big logo](logo.asm.md). A shape is a set of filled areas on 2 x 2 pixel cells: one mode 0 pixel, two lines. Nothing is cleared and nothing is filled as a whole. The code knows which shape the buffer still holds, moves the old shape's edges to the new shape's places, and paints only what lies between.

See [Glass cubes](../WRITEUP.md#glass-cubes), [Light cubes](../WRITEUP.md#light-cubes) and [Space journey](../WRITEUP.md#space-journey) in the write-up. The data and exact models come from [hwcubes.py](../../tools/hwcubes.py), [hwlight.py](../../tools/hwlight.py) and [hwship.py](../../tools/hwship.py). The code is assembled once per user, with options.

## Words used here

- **Pair**: two screen lines that always show the same shape. Pair y is lines 2y and 2y + 1.
- **Edge**: a line between two points. It becomes a **table**: 128 bytes, `table[pair]` = the x of the edge in that pair (0-159).
- **Order**: a list of edges from left to right, each with the colour behind it (to its right). The last colour is 0.
- **Band**: consecutive pairs that have the same order. A shape is a list of bands.
- **Run**: consecutive pairs in which neither the new shape's order nor the old shape's order changes. It is what `c_run` works on.
- **Set**: the pages with all edge tables of one shape. There are three sets.

## The options

| | none (cubes) | `LIGHT` (light) | `LIGHT` + `SHIP` (ship, logo) |
|---|---|---|---|
| Shape | always 8 corners, 12 edges (`c_edg`) | any points and edges, from the data | the same |
| Input | HL = packed corners and bands | page `C_PGN`, offset `C_ED` | points and edges in page `C_PTP`, bands in page `C_PGN` |
| Orders | numbers into the table `cub_ord` | written out in the bands, a byte an edge | the same |
| Entry in an order | 3 bytes: table low, page in the set, colour byte | 1 byte: table and pen; `c_lut` gives the colour byte | the same |
| Tables, pages a set (`C_SETP`) | 12, 6 | 12, 6 | 14, 7 |
| Buffer's old bands | copied to `C_OB` | stay in their own page; three pages change roles | the same |
| A row on the screen | 64 bytes, 32 rows, never crosses a page | the same | 80 bytes, 100 pairs, can cross a page |
| `FIRST`, `NEXTB` | `or b`, `inc l` | the same | 16-bit add, `inc hl` |
| Colour 0 | an ordinary fill | an ordinary fill | the clean picture's bytes are copied back (`cc_0`) |
| Part-filled byte | read once, written to both lines | the same | read and mixed for each line, because the picture's two lines differ |
| Where it runs | in the cart page | in the cart page | in RAM under the kernel's ROM (`SH_C1`, `SH_C2`, `SH_T`), ROMs off |
| Work addresses | the `equ` lines at the top | the same, and a few more | from `ship_s.inc` |

`SHIP` is only used together with `LIGHT`. The logo part uses the ship's assembled copy and replaces the filling, from `ci_0` on, with [logofill.inc](logofill.inc.md).

## How it works

### 1. Three sets of tables

Two buffers are drawn in turn. For each buffer the tables of the shape it holds must be kept, because they are the "old" edges next time. A third set takes the new shape's tables. After a drawing the new set belongs to the buffer and the buffer's former set is free (`c_shape`). Only page numbers move, never tables. With `LIGHT` the three pages of bands rotate in the same way (`C_PGN`, `C_PGB`, `C_PGO`).

### 2. Edge stepping (`c_edges`)

Each edge is stepped once for its whole height, in 8.8 fixed point:

1. The end with the smaller y becomes the start. A level edge is skipped: it bounds nothing in any pair.
2. C = number of pairs. The step is |dx| x 256 / C. A steep edge (|dx| < C) has a step below 256 and needs only an 8-round division (`ce_s`). The others take 16 rounds (`ce_w`). The sign is put back at `ce_q`.
3. x starts at x0 + a half (L = 128).
4. The stepping is an unrolled block of 104 copies of 4 bytes. The code computes `ce_end` - 4 x C, swaps it with x on the stack and enters the block with `ret`. So an edge of C pairs runs exactly C copies, without a loop counter.

The table is filled from index y0 on. The rest of its 128 bytes keeps old values. Two edges whose pairs do not overlap may therefore share a table; the `LIGHT` data uses this.

### 3. Bands to runs (`c_runs`)

The new and the old band list are walked side by side, like a merge. The next run ends at the nearer of the two next band starts. 255 stands for "this list is over". When both are over, the work is done. `c_run` is called for each non-empty piece from `C_Y0` up to, not including, `C_Y1`.

This is where the bands pay off: inside a run the list of edges is constant, so all decisions about edges are made once per run and not once per line. The converters also keep the order of the pair above wherever it draws the same picture, or nearly the same with `LIGHT`, to get fewer bands.

### 4. Old edges become new edges (`c_run`)

Think of the old order and the new order as two lists. Two pointers start at the first edge of each. `c_op` then moves the old edge to the new edge's place, for all pairs of the run. After that one of three things happens:

| Case | Action |
|---|---|
| both lists have more edges and the colours behind the two current edges are equal | both pointers go on: the old edge has become the new one |
| the colours differ, and the new list has at least as many edges left as the old one, or the old one has none | only the new pointer goes on: a piece of a new colour appears at this edge |
| the colours differ, and the old list has more left, or the new one has none | only the old pointer goes on, with the old edge's colour: a piece shrinks into the new edge |

The last pair of edges closes the run. This greedy rule has no search and needs no saved state but the two pointers and two counters. The Python models contain the same rule (`greedy`) so that the tools can predict the cost.

Two simple cases have their own code. If the old shape has nothing in the run (`cn_new`), each piece is filled from edge to edge. If the new shape has nothing (`cn_old`), everything from the first to the last old edge gets colour 0.

### 5. One edge, all pairs (`c_op`)

For each pair the old x and the new x are compared:

- **Equal**: nothing to do. This is the short path.
- **It went left** (new < old): pixels new .. old - 1 get the colour that is behind the edge now, IYL.
- **It went right** (new > old): pixels old .. new - 1 get the colour that is left of the edge, IYH. Here the start is limited to the left neighbour's *new* place, read through IX. Without this, a wide move would paint over the neighbour's finished area.

Working from left to right makes this correct: everything left of the current new edge is already final. Pixels right of it may be painted again by the next step.

### 6. Filling

B is the first pixel, C the one behind the last. Two pixels are a byte.

1. An odd first pixel changes only the right half of a byte (mask 0xAA keeps the left pixel, `ci_odd`).
2. The whole bytes follow. An odd count is made even with one single byte. Then two bytes a round go *down one line and up the other*: line 0, line 1, next byte, line 1, line 0 (`ci_2`). Bit 3 of H selects the line of the pair, so `set 3,h` and `res 3,h` change the line, and each is needed only once every two bytes.
3. From 8 bytes on `ci_m` is used, with 4 bytes a round.
4. An odd end changes only the left half of one more byte (mask 0x55, `ci_4`).

With `SHIP`, colour 0 goes to `cc_0` instead. The clean picture is in bank 7 at 0xC000, with the same layout as the buffer at 0x4000. So `set 7,h` turns a buffer address into the clean byte's address. Whole bytes are copied forwards with `ldir` in the first line and backwards with `lddr` in the second, which saves setting the addresses up again.

## Memory

Without `SHIP` (the ship's addresses are in `ship_s.inc`):

| Address / symbol | Size | What |
|---|---|---|
| 0x4000 | 16 KB | the buffer to draw into. The caller selects RAM configuration 0xC3 (buffer 0, the RAM of 0xC000) or 0xC0 (buffer 1) |
| `C_TAB` = 0xA000 | 3 x 6 pages | three sets of edge tables, two tables a page |
| `C_ADR` = 0xB200 | 2 pages | address of each pair's first line: low bytes, then high bytes. The entries are repeated at index + 128 |
| `C_CRN` = 0xB400 | 16 | no option: x, y of the 8 corners |
| `C_PTS` = 0xB400 | | `LIGHT`: the points between two shapes; kept by light.asm, not used in this file |
| `C_NB` = 0xB420 | 32 | no option: the new bands |
| `C_OB` = 0xB440 | 2 x 32 | no option: the bands of buffer 0 and buffer 1 |
| `C_BUF` | 1 | which buffer is drawn: 0 or 1. Set by the caller |
| `C_SN`, `C_SO`, `C_SB` | 1, 1, 2 | page of the new set; of the buffer's old set; of the sets of buffers 0 and 1 |
| `C_Y0`, `C_Y1` | 1, 1 | the run: first pair, behind the last |
| `C_NO`, `C_OO` | 1, 1 | no option: numbers of the new and old order |
| `C_PN`, `C_PO` | 2, 2 | places in the new and old band lists |
| `C_LN`, `C_LO` | 2, 2 | the current new and old entry in the orders |
| `C_RN`, `C_RO` | 1, 1 | how many entries come after them |
| `C_PGN`, `C_PGO`, `C_PGB` | 1, 1, 2 | `LIGHT`: pages of the bands: new, the buffer's old, those of buffers 0 and 1 |
| `C_ED` | 1 | `LIGHT`: offset of the edges in their page. Set by the caller |
| `C_PG0` = 0xBC | 3 pages | `LIGHT`: the three pages 0xBC00-0xBEFF |
| `c_nul` | 128 (`SHIP`: 256) | zeros: the "left neighbour" of the first edge |

With `SHIP`: the code is in two blocks at `SH_C1` = 0x0460 and `SH_C2` = 0x0C60, and the tables `c_lut` and `c_nul` are at `SH_T` = 0x1500. The first 0x460 bytes of every 0x800 there are screen, hence the two blocks. `C_ADR` is 0x1D00, `C_PTP` is page 0x1F, and the small variables are at 0x9FD0. `sh_c1`, `sh_c2`, `sh_c3` and `sh_ce` mark the blocks in the cart page, for the copy that `ship.asm` makes.

## Data formats

**Shape, no option** (HL at `c_shape`):

| Bytes | What |
|---|---|
| 16 | 8 corners: x (mode 0 pixels), y (pairs) |
| 2 a band | length in pairs, number of the order (1 and up) |
| 1 | 0: the end |

`c_shape` turns the bands into `C_NB`: first pair, order, first pair, order .., end, 0.

`cub_ord` (from the tool): 256 low bytes, 256 high bytes of the orders' addresses. An order: number of edges after the first; then for each edge 3 bytes: low byte of its table (0 or 128), page in the set (0-5), colour byte. `c_edg` holds 4 bytes an edge: low address of the first corner, of the second, the table's low byte, its page in the set.

**Shape, `LIGHT`** (one page):

| Offset | What |
|---|---|
| 0 | offset of the bands |
| 1 | frames until the next shape (used by the caller) |
| 2-10 | 9 colours (used by the caller) |
| 11 | number of edges |
| 12 .. | points: x, y |
| (`C_ED`) .. | edges, 3 bytes: offset of the first point, of the second, table |
| (byte 0) .. | bands: first pair, number of edges, the edges' bytes; next band ..; the end: last pair + 1, 0, 255 |

With `SHIP` the points and edges (offsets 11 and up) are in page `C_PTP`. The bands page starts with a byte 1 and the bands follow at once.

A table byte: bit 7 = low byte 0 or 128, bits 0-2 = page in the set. In a band, bits 3-6 add the pen. `c_lut` is a page that turns this whole byte into a colour byte, two equal mode 0 pixels.

**Empty buffer**, as `c_tabs` sets it: one band of order 0, or with `LIGHT` a page 1, 0, 0, 255.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `c_tabs` | - | all | Builds `C_ADR`, marks both buffers as empty, gives out the sets (and pages), `C_BUF` = 0. Call it once, with both buffers cleared (`SHIP`: holding the clean picture) |
| `ct_2` | HL = start of a page | HL + 3; A kept | `LIGHT`, inside `c_tabs`: writes the empty shape 1, 0, 0, 255 |
| `c_shape` | `C_BUF`, the buffer at 0x4000. No option: HL = data. `LIGHT`: `C_PGN`, `C_ED` | all registers, IX, IY, the other set too. No option: HL behind the data | Draws the shape; the sets and pages change roles |
| `c_sb` | `C_BUF` | HL = address of the buffer's entry in `C_SB`; A | Small helper |
| `c_edges` | corners or points, `C_SN` | tables; A, BC, DE, HL, IX | Steps all edges into the new set |
| `c_runs` | band lists, sets | all | Merges both lists into runs and calls `c_run` |
| `c_ord` | A = number of an order | A = edges after the first, HL = first entry | No option only: looks the order up in `cub_ord` |
| `c_run` | `C_Y0`, `C_Y1`, the places in both lists | all | Turns the old edges into the new ones for one run |
| `c_op` | BC = new edge's table, DE = old edge's table, IX = left neighbour's new table, IYL = colour right of the edge, IYH = colour left of it | IX = the new edge's table, IYH = IYL; A, BC, DE, HL, the other set | One edge, all pairs of the run |
| `ci_0` | other set in: B, C = pixels, HL = the pair's row, D = colour, E = pair | jumps back into `c_op`'s loop | The filling. `logofill.inc` replaces the code from here on |
| `ci_l`, `ci_pl` | other set in, A = bytes (8 or more) | back into the loop at `cu_3`; on to `ci_4` | The ways from the filling into `ci_m`: whole bytes only, or with one more left pixel |
| `ci_m` | A = bytes (8 or more), HL', D' as above; called with the main set in | HL' behind them; main set in | Many whole bytes, 4 a round |
| `cc_0` | as `ci_0` | jumps to `cu_4s` | `SHIP`: colour 0, copies the clean picture |

Entry macros: `TABLE` splits an entry's byte into a table address. `FIRST` adds B to the row address. `NEXTB` goes to the next byte. `PAST` goes to the next entry of an order. `CLEAN` restores one pixel in both lines.

## Inner loop

The loop over the pairs that need nothing. Two pointers walk through the tables in the main registers; the pair's number for the address table is in E'.

```
cu_2:   ld    a,(de)
        ld    c,(hl)
        cp    c
        jr    nz,cu_4
cu_3:   inc   l
        inc   e
        exx
        inc   e
        exx
        djnz  cu_2
```

| Lines | What | NOPs |
|---|---|---|
| `ld a,(de)`, `ld c,(hl)` | old x, new x | 4 |
| `cp c`, `jr nz` (not taken) | the same? | 3 |
| `inc l`, `inc e` | next pair in both tables; a table never leaves its half page | 2 |
| `exx`, `inc e`, `exx` | the pair's number | 3 |
| `djnz` | B = pairs left | 4 |
| | an unchanged pair | **16** |

After a fill the loop goes on at `cu_4s`, the same steps for the case that the other registers are in.

The edge stepping is 7 NOPs a pair (`ld a,h` 1, `ld (bc),a` 2, `inc c` 1, `add hl,de` 3). HL is x in 8.8, DE the step, BC the place in the table.

The fill of `ci_2` writes 2 bytes in 2 lines per round: four `ld (hl),d` (8), `set` and `res` (4), two `inc l` (2), `djnz` (4) = 18 NOPs, 9 a byte column. `ci_m1` does 4 columns in 32 NOPs, 8 each. With `SHIP` add 1 a column, because `inc hl` takes 2.

The converters use a cost formula to give each shape its time. Its numbers are fitted to the counts of the Z80 tests (T states / 4, without the CPC's rounding):

| | cubes | light cubes |
|---|---|---|
| a shape | 2200 | (in the edges) |
| an edge; its pair | (in the shape) | 260; 10.6 |
| a run | 228 | 175 |
| an edge in a run; its pair | 116; 30 | 113; 16 |
| a fill; a byte of it | 55; 7.3 | 58; 7.8 |

## Traps

- **An edge has at most 104 pairs.** The stepping block has 104 copies and nothing checks this. A higher edge would jump into the code before the block. `hwlogo.py` splits such edges (`TALL`).
- **Tables must stay in their half page.** `inc l` and `inc e` have no carry. That is why `c_nul` is aligned to 128 (checked by an `assert`) and why tables start at 0 or 128.
- **Sets must begin at the page in `C_SN`.** The page in the set is simply added.
- **An order needs at least two edges.** `cn_new` counts the edges after the first down to 0; with a count of 0 it would run 256 times.
- **`C_SB` must be even** and in the same page as its neighbours: `c_sb` adds the buffer to the low byte only, and `c_shape` steps from `C_SB` to `C_PGB` in the same way.
- **The buffer must really hold the old shape.** Anything else written there, or a buffer cleared without `c_tabs`, stays wrong until an edge passes over it.
- `c_shape` reads the screen (`ld a,(hl)` in part-filled bytes). The buffer must be readable RAM at 0x4000, not the RAM under a mapped cart page.
- With `SHIP` the ROMs must be out while the code runs, and bank 7 must be at 0xC000. The blocks at `SH_C1` and `SH_C2` must not reach the next 0x800 boundary; two asserts check that.
- The code uses both register sets, IX and IY. An interrupt must save them all. The jump through the stack in `c_edges` is safe with interrupts on.
- The labels `ce_x`, `cu_o3` and others exist once for each option; look at the `ifdef` around them first.
