# bub_r.asm - the bubbles' code that runs from the cartridge

The second half of the bubbles. The small balls are drawn as a new picture only every second frame, but they are seen to move at 50 Hz. This file draws each ball halfway from its last place, and in the picture's second frame moves it to its own place on the screen that is shown. It also makes the sprites' frame between two computed ones.

See also: [bubbles.asm](bubbles.asm.md) (everything else of the part, the variables V), [the part in the write-up](../WRITEUP.md), [the working notes](../DETAILS.md), `tools/hwbubbles.py` (the included `bub_tab.inc`, and the model: `later()`, `between()`, `ended()`).

## How it works

**Halfway back, not ahead.** For each point the code keeps the place it had in the last picture (`DM_X`, `DM_Y`) and when that was (`DM_S`). `um_m` compares: if the point was seen exactly two frames ago, the ball is drawn in the middle between then and now. Its own place is only noted. One frame later `u_mv`, called from the frame interrupt, erases the ball on the visible screen and draws it at the noted place. Both places are known, so nothing is guessed and a slow ball never goes back.

A ball is drawn at its own place at once if it was not in the last picture, if it has moved by more than about 32 pixels in x or 32 lines in y (it left on one side and came in on the other), or if the halfway place would be on the text's lines while a text is on.

**Sprites between.** `ur_mid` works on the 16 sprites of `U_MID`, those just shown. For each it looks up which sprite its point has in the next computed frame (`U_WHO`, checked against `U_SLOT`), and takes the mean of both places. The sprite number may differ; only the point counts.

**A sprite that ends.** If the point has no sprite in the next computed frame, the point has usually become a small ball. `um_st` then projects it with the sprites' own code, moves the sprite halfway there, and notes that place in `DM_X`, `DM_Y`, `DM_S`. The small ball of the next picture goes on from there, so the change has no gap. Sprites with a picture number under 6 (the large ones) are switched off instead. If the point is not visible then, the sprite stays where it was.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `BUB_R` = 0xC000, cart page 29 | up to 0xC00 | this code; the tables begin at 0xCC00 |
| `BUB_R` + `UG_AT` (12) | 32 | `ug_tab`: addresses of the small balls' code; bubbles.asm copies it to `U_TAB` |
| `BUB_R` + `UC_AT` (44) | 48 | `uc_tab`: for each of 12 pictures its pixels and its copy code (`uc_0` ..) |
| `DM_S` 0xB300 | 120 | by point: the frame (low byte) of the last picture it was in |
| `DM_S` page + `UT_L` (0x78) | 126 | the own places of the balls on screen 0 |
| `U_WHO` page + `UT_L` | 126 | the same for screen 1 |
| `DM_A` 0xB400 | 2 x 128 | the dots' own addresses; first half screen 0, second half screen 1 |
| `DM_X` 0xB500 | 120 | by point: x / 2 |
| `DM_X` + 0x80, + 0xC0 | 64 each | screen 0, 1: for each dot the low byte of its pixel's place in `um_ds` |
| `DM_Y` 0xB600 | 120 | by point: the middle line |
| `DM_V` 0xB680 | 2 | the screen that is shown (0x30: 0xC000, 0: 0x0000); 1 = its balls have not been moved yet |

`U_LIST`, `U_DOTS`, `U_MID`, `U_SLOT` are described in [bubbles.asm](bubbles.asm.md).

## Data formats

An entry of `U_LIST` has 3 bytes: first line, byte in the row, low byte of the `U_TAB` entry. In `U_LIST` bit 4 of the third byte is set (the code that erases). The own place at the same index + `UT_L` has it clear (the code that draws).

The `U_TAB` entries: 4 for the 3-pixel ball, one for each x & 3, then 4 for the 5-pixel ball; 16 bytes further the same for erasing.

## Routines

The file begins with four jumps, so that bubbles.asm needs no addresses from here.

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `BUB_R` + 0: `u_mv` | page 29 in | AF, BC, DE, HL, alternate DE, HL, IX, IY | every frame: is this the picture's second frame? Then all balls and dots go to their own places |
| `BUB_R` + 3: `um_m` | E = x (low byte), B = x / 2, C = byte in the row, D = middle line, IYH = the picture's frame, `uw_s` + 1 = depth; alternate L = the point | returns by `mm_out` (`exx`, `ret`) | draws one small ball, notes both places |
| `BUB_R` + 6: `ur_all` | HL = `U_MID`, DE = `ASIC_SPR` | HL, DE, BC | copies x, y, magnification of 16 sprites; 499 NOPs |
| `BUB_R` + 9: `ur_mid` | `U_MID`, `U_SLOT`, `U_WHO` | `U_MID`, `V.MTOPL`, `V.MBOTL`; `V.MNUP` = 0 | the frame between |
| `um_st` | C = sprite x 8, E = its point | goes on at `uv_3` | inside `ur_mid`: a sprite whose point has none in the next computed frame |
| `mv_c` | HL = 3 bytes (line, byte, code), B = the screen's high byte | AF, C, DE, HL, IX | jumps to the code that draws or erases |

`um_m` in steps:

1. The point's number modulo 120. The old x / 2 minus the new one is kept in B: half the way back in pixels. IXL gets half the way back in lines. The new place overwrites the old.
2. `DM_S`: the stored frame must be this one - 2, or B and IXL become 0. The same for the distance and the text's lines.
3. Depth from `BUB_DOT` x 16 on is a dot. Its own address goes to `DM_A`, its pixel to `DM_X` + 0x80 or 0xC0. Then the byte with the halfway pixel is written and its address goes to `U_DOTS`.
4. Otherwise a ball (from depth 12 x 16 on 3 pixels, nearer 5). Its own place goes to the `UT_L` list, the halfway one to `U_LIST`; then the generated code draws it. That code gets HL = the line's entry in `U_RLO`, C = the byte, B = the screen.

## Inner loop

`u_mv` moves the dots with this loop (39 NOPs a dot):

```
mv_3:   ld    a,(de)
        ld    c,a
        inc   e
        ld    a,(de)
        ld    b,a
        xor   a
        ld    (bc),a
        dec   e
        ld    a,(hl)
        inc   l
        ld    c,a
        ld    (de),a
        inc   e
        ld    a,(hl)
        inc   l
        ld    b,a
        ld    (de),a
        inc   e
```

| Lines | NOPs | What |
|---|---|---|
| first five | 7 | BC = the address where the dot is now, from `U_DOTS` |
| `xor a`, `ld (bc),a` | 3 | that byte is cleared |
| `dec e` .. `inc e` | 15 | BC = the dot's own address, from `DM_A` (HL); it also replaces the one in `U_DOTS`, for the next erasing |

The rest of the loop is `exx`, the pixel's index from `DM_X` (alternate HL), the byte from `um_ds` (alternate DE), `exx`, the write to (BC), and the count in IYL: 14 NOPs.

## Interrupts and timing

- `u_mv`, `ur_all` and `ur_mid` run in the frame interrupt; `um_m` runs in the main program and can be interrupted anywhere by them. They work on different screens' lists: `u_mv` on the shown one, `um_m` on the hidden one.
- Moving the balls takes about 1900 NOPs (docs/DETAILS.md).
- `u_mv` does nothing in the first frame of a picture: it sees that `bi_sh` + 1 has changed and only sets the flag.
- `um_m` must be short: a picture that is not ready after two frames takes four.

## Self-modifying code

This file is in ROM, so it patches only RAM code of bubbles.asm:

| What | By |
|---|---|
| `us_set` + 1 (the page `U_MID`), `us_t`, `us_tl`, `us_b`, `us_bl` (the lists `V.MTOPL`, `V.MBOTL`) | `ur_mid`; it puts the page and both limits back at its end. `u_spr` sets `us_t` and `us_b` itself |
| the opcode at `ux_s`: 0xC9 (`RET`), then 0x3E (`LD A,n`) again | `um_st`, around its call of `us_pt` |
| `um_dp` + 1, `um_li` + 1 | `um_m`: the next free places in the lists |

## Traps

- The addresses of bubbles.asm come from `bub_s.inc`, which `build_hw.sh` filters from the symbol file. bubbles.asm has to be assembled first.
- Asserts: the jumps end at `UG_AT`; `uc_tab` is at `UC_AT` and all within the first page; the code ends before the tables (0xC00).
- A full dot list (low byte 0xFE) and a full ball list (3 x `U_BALLS`) must be checked before anything is written. The dots' list lies directly behind the balls'.
- `DM_A`'s index is odd when it is rotated right. This is how bit 7 gets set for the index in `DM_X`.
- `um_st` marks "not visible" with 0x80 in the alternate D: `us_out` returns with the other register set than the normal exit.
- `um_m` leaves by `ret` to the loop in `EIGHT`; the main register set must be untouched there.
