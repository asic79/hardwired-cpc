# elastic.asm - the elastic vector spline: main loop, interrupt, setup

A closed, filled curve stretches and turns between two white rules, with a shade behind it; later a triangle of lines joins its three control points. Mode 1. This file moves the points, decides which moment a picture shows, writes the text, and runs the frame interrupt. The curve's edges and the triangle are in [elaedge.inc](elaedge.inc.md), the drawing of rows in [elarows.inc](elarows.inc.md). See [the write-up](../WRITEUP.md#elastic-vector-spline); converter and model: `tools/hwelastic.py`.

## How it works

1. `glenz.asm` copies this overlay to `ELA_ORG`. The setup (`ela`) lies at the end of the code and is copied once more, into a buffer at `E_X`, because it may be overwritten afterwards. It installs the interrupt, copies and generates tables, and generates two pieces of code (`E_PUSH`, `E_FILL`).
2. Stored are only the first three points and six signed bytes a frame. For every picture `el_go` adds as many frames' moves as time has passed (`el_3`). The picture is made for the frame it will be seen in: now + 5 (`LEAD`), one more if the picture before still waits.
3. `e_edges` makes the left and right edge of each row, in one of two edge buffers (`E_LB`). This happens while the previous picture may still wait.
4. When `S_RDY` is 0 the other screen is free: the old triangle is taken off (`t_erase`), the rows are redrawn as differences (`e_with`, `e_rows`), the new triangle is drawn (`t_sides`, `t_draw`). Then `S_RDY` = 1.
5. The interrupt at line 255 changes screens. Lines 208-215 exist only once, so when the curve reaches them, the interrupt itself draws them, right after the change (`e_other`).

The curve is made in rows of two screen lines, the triangle in single lines. The colours are bit planes: curve = pen 1 (0xF0 in a byte), shade = pen 2 (0x0F), the triangle sets the second bit over anything.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `ELA_ORG` = 0xA410 | up to 0xB690 | the code |
| `E_X` = 0x9480 | up to 0x9700 | the setup code, once; at the end `el_11` |
| 0xC000, 0x0000 | lines 8-207 | the two screens (`S_SCR` = 0, 1), read as well: the ROMs are switched out for drawing |
| 0x4000 | 0x280 of each 0x800 | the lines that are there once: rules, 208-215, text |
| `E_L0`, `E_R0` = 0x9FF0, 0xA200 | 514 each | left and right edges, buffer 0; row y at + 510 - 2y, so the 128 rows fill the upper half only |
| `E_L1`, `E_R1` = 0x9800, 0x9478 | 514 each | the same, buffer 1 |
| `E_NSTK` = 0x9570 | grows down | second stack of the interrupt, in the unused lower half of `E_R1` |
| 0x9700-0x978F | 144 | variables: `E_P` the points, `E_VX`, `E_VY` the curve's points, `E_TOP`, `E_BOT`, `E_NEW`, `E_I`, `E_PTR`, `E_LB`, `E_TPT` |
| `E_TAB` = 0x9D00 | 256 | parts of bytes by pixel |
| `E_PUSH` = 0xB700 | 259 | 128 x (PUSH HL, ADD HL,BC), then `JP ec_s` |
| `E_FILL` = 0xB820 | 161 | 80 x (LD (HL),A, INC HL), RET |
| `E_TR` = 0x9C20 | 2 x 25 | each screen's triangle: 3 sides and their number |
| `E_LST` = 0x9C60 | 12 | three lists of bytes with a triangle: end and beginning |
| `E_LT0`, `E_LT1`, `E_LT2` = 0x6800, 0x7000, 0x7800 | growing down | these lists: addresses of screen bytes |

The lists and the notes of `elarows.inc` use the parts of RAM at 0x4000 that are never shown: 0x280-0x7FF of every 0x800.

## Data formats

- **Points** at `ELA_P0`: six signed words (x, y three times), then six signed bytes for each frame: the change of each.
- **Text** at `ELA_TXT`: time (word), screen address (word), a byte with the width in bytes and bit 7 = clear; then, unless it clears, 8 lines of data. The end is a time of 0xFFFF.
- **`E_TAB`** and the copies `T_L`, `T_R`, `T_S`: bits 6-7 of the index are the pixel p. Low bits: 0 curve from p on; 1 curve up to p, shade behind; 2 shade up to p; 3 all bits from p on; 6 the single pixel p in the triangle's bit; 7 all bits up to p; 15 (with q in bits 4-5) curve up to p, shade up to q.
- **A triangle's side** (8 bytes, `T_SIDE`): x in 1/64 pixel, first line, slope a line in 1/64, number of lines, 1 = an end is off the screen.
- **`E_NEW`**: which edge buffer, first row, row after the last (5 bytes). This is the picture as the interrupt may use it.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| start (`ELA_ORG`) | page `ELA_PAGE` mapped | - | copies the setup to `E_X` and jumps to `ela` |
| `ela` | - | - | setup: variables, interrupt hooks, tables, generated code; ends at `el_1` |
| `el_1`, `el_go` | - | - | waits for the first picture's time; the loop of pictures |
| `el_end` | - | - | when the last picture is shown: copies `el_11` to `E_X`, which loads the code of `bubbles.asm` over this one |
| `e_fr` | BC, HL on the stack | - | line 255: ROMs in, starts the music's lists; change of screens, builds the next lists, then `e_other` |
| `e_out` | - | returns from the interrupt | SP from `G_ISP`, POP AF, EI, RET |
| `e_text` | HL = time | all | writes every text record that is due |
| `e_other` | `E_NEW`, `S_SCR` | all | lines 208-215 for the picture now shown; returns early when nothing is or was there |
| `eo_t`, `eo_w`, `eo_u`, `eo_v` | - | - | parts of it: rows 104-107 at 0x4000, with the notes `S_U2` |

`eo_a` to `eo_r` and other labels with the same prefix belong to `elarows.inc`.

## Interrupts and timing

- `e_fr` uses the stack scheme of [glenz.asm](glenz.asm.md): SP is saved in `G_ISP` by the interrupt's entry, `G_ISTK` is the stack while music is made.
- `e_other` can last past the next line 255. While it runs, `ef_s` is patched so that a nested frame interrupt uses `E_NSTK` instead. The nested one finds `S_RDY` = 0, so it does not call `e_other` again.
- `e_other` shares `e_rows`, `t_erase` and `t_draw`, with all their patched operands, with the main program. This is safe because it only runs after `S_RDY` was 1. The main program is then somewhere between `el_go` and `el_6`, where none of these is used.
- The interrupt restores page, bank and, if `S_ROMS` is set, the ROMs' state (`b_rom`).
- About 47,000 NOPs a picture with the triangle, 58,000 before it (then the curve has 24 points and is larger): 3.4 and 4.1 frames.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `ef_s` + 1 | `e_fr` | the frame interrupt's stack |
| `e_tri` + 1 | `el_go` | 1: this picture has a triangle |
| `bi_fr` - 2, `bi_hk` + 1, `bi_md` + 1, `bi_sh` + 1 (in `bobs.asm`) | `ela`, `e_fr` | exit, line 255 routine, mode 1, the screen |

## Traps

- The first `BUB_K` bytes hold the interrupt and must stay intact until `bubbles.asm` replaces them. An assert before `el_1` checks it. The new code's first `BUB_K` bytes go to `BUB_TMP` for that reason.
- `spl.asm`'s helpers (from 0x9191 on) are still called. They must end below `E_X` (0x9480), where the setup is copied; nothing checks that here.
- With the ROMs out, an IM 2 vector is needed: 0x0038 is screen memory. `spl.asm` sets it up.
- `E_R1` overlaps the setup at `E_X`. The setup is gone after the first use of buffer 1.
- `e_few` is called for every picture with a triangle and is never undone. The triangle must not go away and come back with 24 points expected.
