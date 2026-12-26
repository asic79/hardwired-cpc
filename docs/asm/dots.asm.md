# dots.asm - the ball of dots over the valley

A ball of 179 dots falls into the chequered valley, turns, bounces, is squashed on the floor, and changes into a cube. It is calculated live, a new picture every second frame, and moves at 50 Hz. Cart page 76 (`DOT_PAGE`). It follows the balls of [valley.asm](valley.asm.md) and ends by jumping to `h_go` in [hand.asm](hand.asm.md).

See also: [the part in the write-up](../WRITEUP.md#chequered-valley-balls-dot-ball-hand), the converter and model `tools/hwdots.py`.

## How it works

**A double buffer of sprites.** Eight sprites, two wide and four high, each magnified by four in x (register value 13), show the ball: 32 x 64 pixels. The other eight are switched off and are drawn on. When the picture is ready the interrupt switches the two sets. The ASIC stays mapped at 0x4000 the whole time, and the dots are written straight into sprite memory.

**Rotation by tables.** The ball turns by one angle about two axes, without perspective. A dot's column is Yu[y] + Zu[z] in eighths, its line Yv[y] + Zv[z] + Xv[x] in quarters. The points share few different coordinates, so the five tables are short. They are made anew for each picture.

**A product without multiplying.** `d_squ` holds quarter squares, already scaled to the sums' unit, for -256 to 255. `d_ix` sets IX to its middle plus the factor b. Then b * v is `(ix+v)` minus `(ix-v)`: both terms are one instruction each, with v fixed in the generated code (`d_t0` ...). The product for -v is written in the same go.

**All dots as straight code.** `d_ball` and `d_cube` are generated: every dot is spelled out. Dots with the same z, and within them the same y, share the partial sums, kept in IX and IY.

**The change** (`dm_mix`). Ball and cube get their tables from factors scaled by their share (`d_scal`), and each dot is the sum of its two places. That takes longer, so a picture stays for `DOT_SB` = 4 frames instead of `DOT_ST` = 2.

**The floor.** For each column `d_floor` writes the lowest line a dot may have. `d_dot` compares and puts a dot that is too low on the floor, which squashes the ball. When the floor is out of reach, `d_dot` is copied without its first 7 bytes (`D_FLOOR`) and is faster.

## Memory

| Address | Size | What |
|---|---|---|
| `D_TY` 0xA000 | 2 pages | Yu, Yv; the ball's from offset 0, the cube's from 64 |
| `D_TZ` 0xA200 | 2 pages | Zu, Zv, likewise |
| `D_TX` 0xA400 | a page | Xv |
| `D_LIM` 0xA500 | a page | column in eighths -> lowest line in quarters |
| `D_VT` 0xA600 | a page | line -> sprite page if sprites 0-7 are drawn on |
| `D_VL` 0xA700 | a page | line -> low byte |
| `D_VU` 0xA800 | a page | line -> sprite page for sprites 8-15 |
| `D_UT` 0xA900 | 2 pages | column -> low byte; what it adds to the page |
| `D_VAR` 0xAB00 | | variables; behind them `d_dot`, the plotter in RAM |
| 0x4000-0x4FFF | | the sprites' pixels, a page each |
| 0x9DFE | downwards | the stack |

`D_VL` lies between `D_VT` and `D_VU`. From either one it is one INC H or DEC H away.

## Data formats

**A pixel's place**: high byte 0x40 + sprite, low byte 16 x line + column. The sprite is 2 x (line / 16) + column / 16, + 8 for the second set.

**The entries of `D_VT` and `D_UT` + 1** also get 0x40 if a dot there runs over the lower or right edge of a sprite. Either flag pushes the sum of the two to 0x80 or more: the sign bit then means "slow case".

**A dot** is 11 pixels in 3 columns and 5 lines, in pens 1, 2, 3.

**A place** (`D_PS` for the interrupt, `D_PP` for the picture being made), 6 bytes: frame, pointer into the way, x, y + 40.

**The way** (`d_way`), a byte a frame: x step + 8 in the high nibble, y step + 8 in the low. It begins at `DOT_WB`; before that the ball falls a line a frame until `DOT_WA`, then hangs still.

**`d_ang`**: for 90 angles Yu, then Yv, Zv, Zu, 90 bytes each; Xv is Zu half a turn (45 entries) later, so 45 bytes are appended.

**`d_shr`**: for each frame of the change the ball's share and the cube's, of 256.

**`d_both`**: 6 bytes a dot, offsets into the tables: y, z, x in the ball, y, z, x in the cube.

**`d_grd`**: for every second pixel of the screen the floor's line, then 32 bytes of 144.

## Routines

### Main loop

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| 0xC000 | page 76 mapped | falls into `d_loop` | variables, look-ups, first `d_put`; waits for the balls' last step; takes `wf_pg`, `wf_nc`; sets `S_CFG` to 0 and the ASIC in for good |
| `d_loop` | `D_RDY` | `D_T`, `D_RDY` | waits until the last picture is on, fixes the frame of the next, makes it |
| `d_end` | | | from `DOT_TE` on: maps `VAL_PAGE`, enters `h_go` |

### Making a picture

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `d_make` | `D_T` | the hidden sprites | place, floor, the angle's factors, then ball, change or cube |
| `d_tab0` | HL = five factors | the ball's tables | |
| `d_tab1` | HL = five factors, C = what the Z tables add (120 or 0) | the cube's tables | |
| `d_ix` | A = number of the factor, `D_FP` | IX; A, DE; HL kept | middle of the squares + factor |
| `d_t0`, `d_t0z`, `d_t1`, `d_t1z` | HL table, IX, C | the table; A, D, HL | generated (`dot_t.inc`): ball's x / y levels, its z levels; the cube's |
| `d_scal` | A = share | HL = `D_G`, the scaled factors | five 8 x 8 products by shift and add |
| `d_adv` | IX = a place | the place a frame later; A, DE, HL | also called by the interrupt |
| `d_floor` | IX = `D_PP` | `D_LIM`, `D_NFL`; goes on into `d_put` | the floor's line for 26 columns, if a dot can reach it |
| `d_put` | `D_ON`, `D_NFL` | `d_dot` in RAM | copies the plotter if the kind changes, patches the sprite set |
| `d_clr` | `D_ON` | the hidden sprites | empties what dots can touch (`dot_c.inc`); the first time for each set all of it |
| `d_ball`, `d_cube` | B = 1, C = 16 | | generated: all dots of a shape |
| `d_dot` | A = line, E = column, B = 1, C = 16 | A, D, E, HL | plots one dot |
| `d_slow` | from `d_dot` | | a dot over an edge: jumps through `d_jump` to one of the `dv_` variants |

### Interrupt

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `d_sw` | page 76, ASIC at 0x4000 | | every frame at line 255 (hook `wf_nc`): black above the valley, fade at the end, place, switching the sets |
| `dw_col` | HL = a sprite's registers, BC = x, IX = place | A, DE, HL | places four sprites below each other |
| `dw_mag` | A = 0 or 64, E = magnification | A, B, HL | sets it for eight sprites |

## Inner loop

`d_dot` as it stands in the page (`d_src`):

```
d_src:  ld    h,D_LIM >> 8        ; A = line, E = column: a dot there; not below the floor
        ld    l,e
        cp    (hl)
        jr    c,$ + 3
        ld    a,(hl)
        assert $ - d_src = D_FLOOR
        ld    l,a
        ld    h,D_VT >> 8
        ld    d,(hl)
        inc   h
        ld    a,(hl)
        ld    l,e
        ld    h,D_UT >> 8
        add   a,(hl)
        ld    e,a
        inc   h
        ld    a,(hl)
        add   a,d
        ld    h,a
        ld    l,e
```

| Lines | NOPs | What |
|---|---|---|
| 1-5 | 8 (9 on the floor) | the lower of line and limit; left out when there is no floor |
| 7-11 | 8 | D = sprite page of the line, A = low byte of the line |
| 12-15 | 6 | E = low byte with the column |
| 16-20 | 6 | H = the sprite with the column, HL = the corner |

After that `jp m,d_slow` (3) and `ld a,l` (1) lead into eleven writes (`dot_f.inc`): pen 1 is in B, the line step 16 in C.

A pair of products in the tables (v and -v) costs 20 NOPs with storing.

## Interrupts and timing

- Two frames leave about 27,000 NOPs. A picture takes about 25,000, on the floor 26,800, in the change 42,400.
- `d_loop` sets `D_T` = `G_T` + 2 (or 4). The interrupt switches when that frame has come, and counts late pictures in `D_LATE`.
- The place advances in two copies: `D_PS` for every frame, `D_PP` ahead for the picture being made, because the floor depends on where the ball will be.
- `d_floor` fills `D_LIM` by PUSH with interrupts on. It stops at offset 16 of the page, so what an interrupt pushes stays in the page and is overwritten or unused.
- The valley's raster interrupt (`x_val` in stars.asm) goes on.

## Self-modifying code

| Where | By | What |
|---|---|---|
| `d_dot` as a whole | `d_put` | copied from `d_src`, or from `d_src` + 7 without the floor |
| page after `ld h` in `d_dot` | `d_put` | `D_VT` or `D_VU` |
| the `inc h` two instructions later | `d_put` | INC H (0x24) or DEC H (0x25), to reach `D_VL` |
| `wf_pg`, `wf_nc` | the start | the frame interrupt's hooks |

## Traps

- `S_CFG` must be 0. With a bank registered, the frame interrupt would map it at its end, and the dots would go into RAM instead of the sprites.
- `D_FLOOR` is the length of the floor's test in `d_src`; the assert checks it. Any change to the first instructions after it also moves the bytes that `d_put` patches.
- Dots must keep B = 1 and C = 16; `d_both`'s loop reloads them after using BC.
- The generated code uses IX and IY for sums. `d_dot` must leave both alone, and in the change IXL counts the dots.
- `(ix+v)` reaches 127 at most; `size` in `hwdots.py` limits the coordinates to that.
- Sprites are hidden by magnification 0, and at the end by `dw_off`, before the hand loads its own.
- 0xB100-0xB3FF and 0xBC00-0xBF7F hold code of stars.asm that is still used.
