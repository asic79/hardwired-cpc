# icecalc.inc - one picture of the vector ice

This file calculates one picture of the letters TSL as seen through layers of glass: 104 x 112 mode 0 pixels with up to 15 shades. [ice.asm](ice.asm.md) calls it for each picture; [icerec.inc](icerec.inc.md) then stores the changes. [hwice.py](../../tools/hwice.py) is its exact model. See [Vector ice](../WRITEUP.md#vector-ice).

## How it works

A pixel's shade is the number of layers it lies under. The 13 layers lie 1 to 13 lines below the letters' place: the filled letters in lines 1 to 3, only their outlines in lines 3 to 13 (walls of full height). Filling 13 layers one by one would be far too slow. The trick is to write only *differences* and add them up once:

1. **Points** (`i_turn`). 46 points are turned and put into perspective. A product table for the current sine and cosine is built by adding (`i_prod`), so a turned coordinate is two look-ups and an addition. The division by the depth is a multiplication by a reciprocal (`i_rcp`), done with quarter squares: a x b = f(a + b) - f(|a - b|), f(n) = n x n / 4 (`i_mulu`).
2. **Marks** (`i_mark`). Every edge is walked pixel column by pixel column. Where a layer begins in this column, a mark of +1 is added, where it ends, -1. The three fill layers begin or end at the rows y + 1, y + 2 and y + 3. The outline's layers begin at y + 3 and end `i_high` rows further down: one +1 and one -1 stand for the whole wall.
3. **Sums** (`i_sum`). Going down a column and adding the marks gives the shade of every pixel.

A byte of a column holds two pixels: the left one's marks count 16, the right one's 1. The sum of both stays exact, because each shade is between 0 and 15 at the end of every row. So one 8-bit addition does two pixels, and a page look-up (`I_M0`) turns the two shades into the mode 0 byte.

`i_sum` also compares each byte with the last picture and sets a bit in `I_CHG` where it differs. The work is limited to the box around this picture and the last one. Inside it, groups of 8 rows that are empty in both pictures are skipped; a flag for each group is kept in the unused end of the column (bytes 112-125).

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `I_COL` = 0x4000 (standard RAM) | 52 x 128 | the columns of marks, two a page. All 0 before and after a picture |
| - bytes 112-125 of a column | 14 | 1: these 8 rows were not empty in the last picture |
| `I_SQ` = 0x5C00 | 1 KB | squares / 4 of 0-511: 512 low bytes, 512 high bytes |
| `I_PS` = 0x8C00 | 4 pages | products with the cosine (low, high) and the sine (low, high), index -72 .. 72 as a signed byte |
| `I_XY` = 0x9500 | 92 | 46 x, then 46 y |
| `I_V` = 0x9560 | | variables: `i_s`, `i_c`, `i_n`, `i_r0` (first row), `i_r8` (groups of 8 rows), `i_last` (behind the last column), `i_box` (the last picture's columns and rows), `i_high` (height of the walls) |
| `I_PIC` = 0x9FD0 | 52 x 112 | the picture, up to 0xB68F |
| `I_CHG` = 0xBC00 | 0x370 | the map: address = row + 128 x (column / 8), bit = column & 7 |
| `I_M0` | page | two shades -> the mode 0 byte |
| `I_RUN` | page | for [icerec.inc](icerec.inc.md): a map byte -> first bit, last bit x 16, + 128 if it has gaps |

Tables from the tool: `i_pts` (46 x, y pairs), `i_sin` (75 values of 127 x sine, 6 degrees a step), `i_rcp` and `i_row` (reciprocal and screen row for each depth from `ICE_Z0` on).

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `i_tabs` | - | `I_SQ`; A, BC, DE, HL | Once: builds the squares, empties the box |
| `i_prod` | E = factor (signed), H = first page | A, BC, DE, HL, the other set | E x (-72 .. 72), low bytes in page H, high bytes in the next. HL' counts up, DE' down |
| `i_mulu` | D, E unsigned | HL = D x E; A, BC, DE | One product from two squares |
| `i_64` | HL signed | HL / 64; A | By two shifts to the left and a byte move |
| `i_turn` | A = step | `I_XY`; A, BC, DE, HL, IX, IY, the other set | Turns and projects all points |
| `i_mark` | A = height of the walls, 0-11 | marks in `I_COL`; all | Lowers the points by 11 - A rows, then walks the 3 letters' outlines (10, 26, 10 points). 0: no marks at all |
| `ik_sh` | HL = first point, A = points | HL = next letter | One closed outline |
| `i_edge` | HL, DE = two points (low byte in `I_XY`) | marks; all registers, both sets | One edge |
| `ie_up` | (inside `i_edge`) | | An upright edge: only the outline, E rows |
| `i_sum` | marks, `I_PIC`, `i_box` | `I_PIC`, `I_CHG`, marks cleared; all | The picture and the map |
| `i_mima` | HL = 46 bytes | B = least, C = most, HL behind them; A, E | For the box |
| `i_uni` | B, C and H, L: two ranges | B, C = both together; A | For the box |
| `is_new` | other set in: HL = picture, BC = map, A = the byte | A | Stores a changed byte and its bit |

## An edge in detail

`i_edge` makes every edge go from left to right. If it had to swap the ends, the edge closes a letter instead of opening it, and the fill marks change their sign. Rows / columns is divided once by subtraction (`ie_3`); the rest is spread over the columns by a Bresenham counter (`ic_go`).

There are four small programs, made by the macro `I_PART`: `i_left`, `i_right` for opening edges and `i_lefte`, `i_righte` for closing ones. The left ones add +-16, the right ones +-1. DE' and HL' hold the addresses of the two that are needed, and `ex de,hl` with `jp (hl)` alternates between them, so there is no test for "which half of the byte". After a right pixel the address goes on to the next column of bytes: the half page flips, and every second time the page counts up.

Registers: B = half page (0 or 128), C = row, D = +1 or -1, E = rows in this column, H = page; IYH, IYL = quotient and rest, IXL = running rest, IXH = columns left, B' = columns in all.

## Inner loop

The adding pass, unrolled 8 times for 8 rows. HL = marks, D = page of `I_M0`, E = the sum; HL' = the picture's byte, DE' = 52, BC' = the map's byte.

```
        add   a,(hl)
        ld    (hl),0
        inc   l
        ld    e,a
        ld    a,(de)
        exx
        cp    (hl)
        call  nz,is_new
        add   hl,de
        inc   c
        exx
        ld    a,e
```

| Lines | What | NOPs |
|---|---|---|
| `add a,(hl)` | the sum: two pixels at once | 2 |
| `ld (hl),0`, `inc l` | clear the mark, next row | 4 |
| `ld e,a`, `ld a,(de)` | keep the sum; the two shades as a mode 0 byte | 3 |
| `exx`, `cp (hl)`, `call nz` (not taken) | the same as in the last picture? | 6 |
| `add hl,de`, `inc c` | next row in the picture and in the map | 4 |
| `exx`, `ld a,e` | the sum again | 2 |
| | an unchanged byte | **21** |

A changed byte takes 13 more in `call` and `is_new`.

## Self-modifying code

None. The changing jumps of `i_edge` are in registers.

## Traps

- The marks must be 0 before `i_mark`. `i_sum` clears them, but only inside the box. The box covers all marks because it is made from the same points: 22 rows are added below, rounded down to 8.
- The other RAM banks must be out (configuration 0xC0): `I_COL` and `I_SQ` are at 0x4000 in the standard RAM.
- A column has 128 bytes for 112 rows, and bytes 112-125 are the flags. A mark in row 112 or below would damage them, or leave the column. Nothing checks this; the letters' size and place must keep the marks above.
- `I_PIC` ends right at 0xB690, where bobs.asm's interrupt begins (`assert`). The frame's stack ends at 0x9F80, below it.
- `i_mark` changes the y values in `I_XY` when the walls are lower than 11. `i_sum` uses the changed values, as it must.
- The sums are exact only while every shade stays in 0-15. The tool checks this for all steps.
