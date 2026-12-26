# elaedge.inc - the elastic spline: curve, edges, triangle

Part of [elastic.asm](elastic.asm.md). It turns three control points into a closed curve, and the curve into a left and a right x for every row of two lines. It also draws the triangle and takes it off. The rows themselves are drawn by [elarows.inc](elarows.inc.md). See [the write-up](../WRITEUP.md#elastic-vector-spline); model: `points`, `edges`, `lines` in `tools/hwelastic.py`.

## How it works

**The curve** has three cubic pieces, one for each control point, with eight steps each. A piece is walked by forward differences: place += D1, D1 += D2, D2 += D3, additions only. With a, b, c the coordinates of this point, the next and the third, u = (a - c) / 2, v = (b - c) / 2 and t = u - v, `ep_set` makes D1 = 56u - 71t, D2 = -16u - 10t, D3 = 6t from shifts and adds. The place is 24 bits: H' L' and the fraction C'. x is stored in 1/64 pixel, limited to 16 bits, y in rows of two lines.

`e_few` changes the code for 12 points: `ed_two` makes a second step without storing.

**The two sides.** The highest and the lowest point split the ring in two. From the highest point one side goes forward (+2 in the table), the other back (-2). Which one is right is decided once, by comparing the x of the two neighbours of the highest point.

**A side** (`ec_go`) goes from point to point and writes x for each row. Pieces above, below or upward are skipped. The slope is a real division (`e_div`), once a piece. Then SP is set into the edge buffer and generated code does the work: `PUSH HL`, `ADD HL,BC`, 7 NOPs a row. The buffer runs downwards, row y at + 510 - 2y, so a PUSH is exactly one row further down the screen.

**Off the screen.** x in 1/64 pixel has a pleasant property in mode 1: the high byte is the byte column, 0-79, and bits 6-7 of the low byte are the pixel in it. "High byte >= 80 unsigned" means outside. A piece with both ends on the same outer side becomes a constant, 0 or `E_HIGH`. If only one end is outside, the piece is written as it is, then `ec_w` goes over its rows and limits them.

**The triangle** is drawn by setting one bit plane. Every byte it touches is pushed on a list. Taking it off is `AND 0xF0` for each address on the list; the shade bits lost that way come back when the rows are drawn after it.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `E_P2` = 0x9C80 | 20 | the three points, then the first two again |
| `E_T4` = 0x9C98 | 4 | scratch: 4t, D2 |
| `ev_b` = 0x9C9C | 1 | low byte of the lowest point's address, + 2 |
| `E_VX`, `E_VY` | 48 each | the curve's points as words, `E_VY` directly behind `E_VX` |
| `E_L0` / `E_R0`, `E_L1` / `E_R1` | 514 each | output edges, by `E_LB` |
| `E_TOP`, `E_BOT` | 2 each | first row, row after the last, clipped at 0 and 128 |
| `E_PUSH`, page-aligned | 259 | the generated writer |
| `E_LST`, `E_LT0` - `E_LT2` | - | the lists of triangle bytes |

## Data formats

The formats of a triangle's side and of `E_TAB` are in [elastic.asm.md](elastic.asm.md). `E_LST` has two words a list: the fixed end and the current beginning. Lists grow down, and `t_draw` fills them up to a multiple of four addresses with copies of the last one, because `t_erase` takes four in each turn.

The row above the first one gets an extreme edge (`ec_top`: left 0x7F00, right 0xFF80), so that no shade seems to come from it.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `e_edges` | `E_P`, `E_LB` | edge buffer, `E_TOP`, `E_BOT`; all registers | the curve and both sides |
| `ec_top` | DE = value, `ec_h` | BC, HL | the sentinel in the row above the first |
| `ev_x` | A = low byte of a point's y | DE = its x; A, HL | reads x of a curve point |
| `ec_next` | A = a point, B = 2 or -2 | A | the next point round the ring |
| `ec_go` | A = 2 or -2, HL = end of the right or left buffer 0 | all | writes one side; takes buffer 1 if `E_LB` is set |
| `e_div` | HL signed, C | HL = HL / C towards 0; A, DE | division for the slopes |
| `e_udiv` | HL, C | HL = HL / C; A | the same unsigned; 11 steps when H < 8, else 15 |
| `ed_two` | as `ep_add`, B = steps left | B - 1 | a step that is not stored, for 12 points |
| `e_few` | - | A, HL; code | patches the file for 12 points |
| `ep_set` | IX = point's coordinate, HL = table | HL, DE = D1, D2; HL', C' = place; DE' = table; B = 8 | starts a piece |
| `ep_add` (`ep_1`, `ep_3` inside) | as `ep_set` leaves it | the same, one step on; A, BC, B' | one step of the differences |
| `t_sides` | `E_P2`, IX = 25 bytes | the sides and their number 3; all | the triangle's three sides |
| `ts_64`, `ts_in` | HL | HL * 64; B = 1 if x is outside 0-319 | helpers |
| `t_erase` | IX = the list's place in `E_LST` | empties the list; A, BC, DE, HL | takes the triangle off |
| `t_draw` | IY = sides, IX = list, DE = address of line B, lines B up to C | all | draws the part of the triangle between two lines |
| `td_side` | IY = a side | all | one side: clips it, chooses one of four loops |
| `td_clip`, `tc_in` | HL = x, BC = slope, E = line, D = lines | the same, shorter | only the lines that are wholly on the screen |

The four loops: `tr_s` and `tl_s` for less than a pixel a line to the right or left, `tr_1` and `tl_1` for more.

## Inner loop

The steep line to the right. HL = screen, C = the pixel's bit (8, 4, 2, 1), E = fraction, D = slope, SP = the list, B = lines:

```
tr_s:   ld    a,(hl)              ; less than a pixel a line, to the right
        or    c
        ld    (hl),a
        push  hl
        ld    a,e
        add   a,d
        ld    e,a
        jr    nc,tr_t
        srl   c
        jr    nc,tr_t
        ld    c,8
        inc   hl
tr_t:   DOWN2 tr_s
```

- The first three lines set the bit: 5 NOPs. `PUSH HL` notes the byte for `t_erase`: 4.
- `ADD A,D`: a carry means one pixel further. `SRL C` moves the bit, and when it falls out the next byte begins with bit 3.
- `DOWN2` goes to the next line: H + 8, and after every eighth line 80 bytes further. The rows begin at a multiple of 0x4000, so bits 3-5 of H tell when.
- A line without a pixel step inside a character row takes 27 NOPs, counted from the listing.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `ed_x`, `ed_y` | `e_few` | three NOPs become `CALL ed_two` |
| `ec_n1`, `ec_n2`, `ec_n3`, `ev_3` + 2 | `e_few` | the ring's size: 24 bytes for 48 |
| `ep_3` | `ep_set` | D3 |
| `ev_t`, `ec_t` | `e_edges` | the highest point + 2, then the point itself |
| `ec_d`, `ec_h` | `ec_go` | way round, end of the buffer |
| `ec_j`, `ec_c`, `ec_f`, `ec_l`, `ec_e` | `ec_go` | next point, rows of the piece, needs limiting, rows written, SP |
| `td_a`, `td_l`, `td_h`, `td_sp` | `t_draw` | address of line B, B, C, the list |
| `td_n`, `td_m`, `td_x`, `tr_k`, `tl_k` | `td_side` | lines, pixel bit, SP, whole pixels a line |
| `te_s` | `t_erase` | SP |

## Interrupts and timing

Interrupts stay on while SP is in the edge buffer or in a list. During PUSH they write only below SP, where the next rows still have to come. During POP they write over addresses that are already used. The 128 rows take only the upper 256 bytes of a buffer, so the four bytes below row 127 are free.

## Traps

- `E_PUSH` must be page-aligned (assert): the entry is computed in IXL alone. `E_VX` and `E_VY` must be 48 bytes apart in the same page (assert).
- The operand of `ec_c` is one byte: a piece's height is taken modulo 256.
- `e_div` is called with C = 1 or more only. For a piece of one row it is skipped and the "slope" is whatever is in HL; it is never used.
- `t_erase` removes shade bits too. It must run before `e_rows`, and a row's edge bytes must be rewritten even when they did not move.
- `t_draw` reads the screen: the ROMs must be out for 0xC000 and 0x0000.
