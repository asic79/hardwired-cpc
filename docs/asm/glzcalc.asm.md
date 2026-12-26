# glzcalc.asm - the glenz vectors: corners, faces, edge pens

The numbers behind the transparent solid: from the frame number and the shape's "spring" this file works out 26 corners on the screen, which of the 48 faces are seen from the front, and what each of the 72 edges changes when a line crosses it. [glzdraw.asm](glzdraw.asm.md) draws from that. The main loop is [glenz.asm](glenz.asm.md); see [the write-up](../WRITEUP.md#glenz-vectors); tables and lists come from `tools/hwglenz.py`, which also holds an exact model.

## How it works

**The object is small.** It is two tips and three rings of 6, 12 and 6 corners on one axis. Eight numbers describe a shape: two places of tips, and a place and a radius for each ring. Only one axis vector and six directions, 30 degrees apart, have to be turned. The other six directions are their negatives, so every ring is made in pairs of opposite corners: centre + r and centre - r.

**Products from squares.** a*c/128 is ((a+c)/2)^2/128 - ((a-c)/2)^2/128. `MULS` and `MULB` look up both squares in page-aligned tables. Numbers are kept as value + 128, so that sums and differences index the tables directly. `T_U` and `T_S` hold the squares, `T_B` is `T_U` + 128. Taking the first square from `T_U` gives a signed result (`MULS`), from `T_B` a result + 128 (`MULB`). H stays at `T_S` between products.

**One frame of the spring** (`g_step`): speed += -r >> a; r += speed; speed -= speed >> b. r says how much of the last shape is left. Every 250 frames the next shape becomes the target. This runs once for every 50 Hz frame, also for those no picture shows.

**One picture** (`g_calc`):

1. The eight numbers are blended: target + (last - target) * r. When the difference does not fit in 8 bits, half of it is multiplied and the product doubled.
2. The two angles are 1430 - n and 3570 - 3n in 1/720 of a turn (`G_A1`, `G_A2`); `g_ang` makes them 1/256.
3. Axis: (cC, s, -cS). First direction U: (sC, -c, -sS); second direction W: (S, 0, C). The six directions mix them with factors 1/2 (a shift) and 0.866 (table `T866`).
4. Each corner is put into perspective: `PERSP`[z] is a factor, two more products give x and y.
5. Each face is tested: front if (x1-x0)(y2-y0) < (x2-x0)(y1-y0). Different signs decide at once. Otherwise the magnitudes are compared through logarithms: log + log - log against log, no product.
6. Each face adds its part to its three edges. A line's fill changes at an edge by the XOR of what its two faces show. Each edge lies between a face of an odd and one of an even kind. So all odd faces come first and **store**, the even ones then **XOR**, and nothing has to be cleared.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| bank 0xC7 at 0x4000 | up to 16 KB | tables, code, variables |
| 0x4000 / 0x4100 / 0x4200 | 256 each | `T_U`, `T_S`, `T_B`: the squares |
| `SINE`, `PERSP`, `T866`, `LOGS` | 256 each | pages 0x43-0x46; the sine and the perspective factors are + 128 |
| `G_XY` = 0x9700 | 52 | output: 26 x (x, y) |
| `G_EV` = 0x9740 | 72 | output: one byte an edge |
| `G_N`, `G_SEG`, `G_LEFT`, `G_R`, `G_VEL` | 9 | time, target shape's record, frames left, r, speed (`glz_v.inc`) |
| `g_par` | 8 | the blended shape, + 128 |
| `g_s`, `g_c`, `g_ss`, `g_cc` | 4 | sines and cosines of the two angles, + 128 |
| `g_ax`, `g_u`, `g_d` | 3, 3, 18 | axis, U, six directions of x, y, z, all + 128 |

## Data formats

- **`g_shp`**, 10 bytes a shape: tip, (place, radius) x 3, tip, all signed; then 8 - a and b of the spring. Record 0 is the start shape: `G_SEG` begins at `g_shp` + 10, and the shape before is always 10 bytes lower.
- **`G_XY`**: x = pixel from the box's left edge + 0x81; y = cell (two lines) + 16. The offset makes x / 2 the page of the marks in `glzdraw.asm`.
- **`G_EV`**: bits 7, 5, 3 = the change of the pen, in the places of a mode 0 left pixel; bit 0 = the edge belongs to the outline; bit 2 = the edge's direction, used for the outline only. Two front faces cancel bit 0.
- What a face gives: kinds 1, 2, 3 seen from the front `G_FP`, `G_FR`, `G_FQ` (their pen's bits + 1) with 0 or 4 for the direction; from the back an odd kind gives `G_BP`, an even one nothing.
- **`FACES`** (in `glz_n.inc`): 48 lines `FACE va,vb,vc,kind, e0,s0, e1,s1, e2,s2`: corners, kind, then edge and direction bit three times. Odd kinds first.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `g_step` | `G_R`, `G_VEL`, `G_SEG`, `G_LEFT` | the same; A, BC, DE, HL | one 50 Hz step of the spring, and the change to the next shape |
| `g_calc` | `G_N`, `G_R`, `G_SEG` | `G_XY`, `G_EV`; AF, BC, DE, HL, B', D', IX, IY | corners, faces and edges of one picture |
| `g_ang` | HL = 1/720ths of a turn, 0-7 turns | A = 1/256ths; BC, DE, HL | takes 720 off until it is negative, then * 91 / 256 |

Macros: `PERSX`, `PERSY`, `PERSZ` (perspective), `AXIS` (a ring's centre, to IXH, IXL, IYH), `TIP`, `PAIR` (two opposite corners: x in B', y in D', z in D), `FACE`.

## Inner loop

Everything is unrolled. The heart is the product, 15 NOPs, used for every turned and projected coordinate:

```
        macro MULS
        ld    a,b
        sub   c
        rra
        ld    e,a
        ld    a,b
        add   a,c
        rra
        ld    l,a
        dec   h
        ld    a,(hl)
        ld    l,e
        inc   h
        sub   (hl)
        endm
```

| Lines | NOPs | What |
|---|---|---|
| LD A,B - LD E,A | 4 | E = (B - C) / 2; RRA takes the borrow in as the sign |
| LD A,B - LD L,A | 4 | L = (B + C) / 2, nine bits thanks to the carry |
| DEC H, LD A,(HL) | 3 | the square of the half sum, from `T_U` |
| LD L,E, INC H, SUB (HL) | 4 | minus the square of the half difference, from `T_S`; H is `T_S` again |

B and C are kept, so C can hold a factor (radius, perspective) for several products in turn.

## Self-modifying code

`gc_s1` + 1: the first angle, written a few lines earlier in `g_calc`. `gc_o` + 1 is written too, but the value it loads is replaced at once by the next instruction: it has no effect.

## Traps

- The tables' pages are fixed: `MULS` and `MULB` step H by one from `T_S`. `T_U`, `T_S`, `T_B` must stay in this order.
- `G_EV` must not cross a page: `FACE` changes only L between its edges. `INC L` in `FACE` needs the same of `G_XY`.
- Odd faces must come before even ones in `FACES`.
- r = 0x4000 exactly would give a factor of -128 instead of 128. `g_step` has always run at least once after it sets that value.
- A coordinate has to stay within -128..127 before the perspective. The model asserts this; the Z80 code does not check it.
