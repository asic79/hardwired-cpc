# valley.asm - the chequered valley and its 32 balls

Thirty-two metal balls fall into the chequered valley and bounce about, 50 times a second, all of them on the 16 hardware sprites. The valley itself is already on the screen: [stars.asm](stars.asm.md) made it rise from the packed rows in this page. The file is cart page 75 (`VAL_PAGE`) and also contains the hand, [hand.asm](hand.asm.md).

See also: [the part in the write-up](../WRITEUP.md#chequered-valley-balls-dot-ball-hand), the converter and model `tools/hwvalley.py`, and the next part, [dots.asm](dots.asm.md).

## How it works

**Moving.** A ball has a speed and a place in x and y, 9.7 bits each. Free flight is two additions and the gravity `VAL_GR` (`v_move`). Bounces are not detected. The converter knows them all from the original, and the data give for each step which balls bounce and what must be *added* to the freely flying values to arrive at the original's.

**Sharing sprites.** The converter also decided which balls share a sprite. A sprite's picture is 16 x 16 pixels with one or more balls of 11 x 11, each at a place from 0 to 5 in x and y. One of the balls "places" the sprite: the sprite moves with it. A new picture is needed only when the balls in it have shifted against each other, or when a ball changes sprites.

**Working ahead.** A step is not shown at once. `v_make` writes it as a record into a ring of 8 (`V_REC`): 16 sprite places and a list of new pictures. The pictures are made in ordinary RAM, in a ring of 16 pages. The frame interrupt `v_sw` takes one record a frame and copies places and pictures into the ASIC. Steps with many new pictures borrow time from the easy ones.

**Making a picture** (`vo_4`). The page is cleared with PUSH, then each ball is drawn by one piece of straight code (`v_ball`, generated into `val_d.inc`): it steps L from pixel to pixel and writes D, E or C, the three pens. The outer pixels are not touched, so balls overlap correctly.

## Memory

| Address | Size | What |
|---|---|---|
| `V_B` 0x8C00 | 32 x 8 | the balls |
| `V_VAR` 0x8D00 | | the variables, copied from `vi_var` |
| `V_S` 0x8D80 | 16 x 4 | the sprites: who places them |
| `V_REC2` 0x8E00 | 4 x 128 | records 4-7 |
| `V_REC` 0x9500 | 4 x 128 | records 0-3 |
| `V_PIC` 0xA000 | 16 pages | the pictures' ring |
| 0x9DFE | downwards | the stack |
| 0x4000 | bank 0xC6 | the steps' data (`VB_BN` ...) and the bounces' records `VB_REC` |
| 0xC000 | page 75 | this code; the valley's rows (`val_r`), their addresses at 0xC002 |

0xB100-0xB3FF and 0xBC00-0xBF7F belong to code of stars.asm that is still used: the raster interrupts `x_bnd` and `x_val`, the way out of the frame interrupt.

## Data formats

**A ball** (`V_B`, 8 bytes, words): x speed, x, y speed minus the gravity, y. The gravity is added before the speed is used.

**A sprite** (`V_S`, 4 bytes): low byte of its ball's x in `V_B`; the ball's place in the picture + 4 in x; the place in y, or 0xFF for "off"; unused.

**A record** (128 bytes):

| Offset | What |
|---|---|
| 0-63 | 16 x (X, Y), words, as the ASIC wants them: X in mode 2 pixels, Y in lines. A sprite that is off is at Y = 300 |
| 64 | number of new pictures |
| 65... | for each: the sprite's page in the ASIC (0x40 + number), the page in RAM |

**The steps**, separate streams read by their own pointers:

| Stream | Pointer | What |
|---|---|---|
| `VB_BN` | `V_PBN` | bounces in this step |
| `VB_BW` | `V_PBW` | a byte a bounce: the ball; + 0x40: it is where the one before is (8 bytes are copied); + 0x80: it is gone |
| `VB_REC` | `V_PBF` | 8 bytes a bounce: four words to add to the ball |
| `VB_SN` | `V_PSN` | sprites that change in this step |
| `VB_SK` | `V_PSK` | a byte a change: bits 0-3 the sprite; bits 4-7 the number of balls, 0 = off, 8 = only another ball places it, the picture stays |
| `VB_SB` | `V_PSB` | the ball that places it: 8 x number + 2 |
| `VB_SP` | `V_PSP` | places in the picture, x in the high nibble, y in the low; the placing ball's first |

The bounces come packed field by field (`VB_BF`: all first bytes, all second bytes ...); the start code turns them into records.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| 0xC000, `v_go` | page 75 mapped | falls into `v_loop` | variables, balls, bank 0xC6; makes the first record; takes the hooks `wf_pg`, `wf_nc` one frame before `VAL_GO` |
| `v_loop` | `V_LEFT`, `V_N` | | one step whenever fewer than 8 records wait |
| `v_end` | | | maps page 76 and enters it at 0xC000; the interrupt here still shows the last records |
| `v_move` | `V_B`, streams | `V_B` | all balls fly on (`FLY`), then this step's bounces |
| `v_make` | `V_W` | a record, `V_W`, `V_N` | the new pictures, then the places of all sprites |
| `v_rec` | A = 0-7 | HL = the record; A, F | also called by the interrupt |
| `v_one` | streams, `V_RP` | `V_S`, a page of `V_PIC`, the record's list | one change of a sprite: off, another ball, or a new picture |
| `v_ball` | HL = page and corner, D = 1, E = 2, C = 3 | L, A | draws one ball |
| `h_go` | page 75 mapped | | in hand.asm; dots.asm comes back to it |

### Interrupt

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `v_sw` | page 75, ASIC at 0x4000 | sprites, inks | every frame at line 255: inks 0-3 and border black for the part above the valley; the balls' inks (a fade of 15 steps from `VAL_FAD`); the next record if its frame `V_TT` has come |

## Inner loop

Half of the `FLY` macro, y and its speed:

```
        ld    a,(hl)              ; vy + the gravity: what it was, one step ago
        add   a,VAL_GR
        ld    (hl),a
        ld    e,a
        inc   l
        ld    a,(hl)
        adc   a,0
        ld    (hl),a
        inc   l
        ld    d,a
        ld    a,(hl)
        add   a,e
        ld    (hl),a
        inc   l
        ld    a,(hl)
        adc   a,d
        ld    (hl),a
        inc   l
```

HL walks through the record. Lines 1-10 add the gravity to the speed and keep the result in DE (16 NOPs), lines 11-18 add DE to the place (12 NOPs). With the x half (18) a ball costs 46 NOPs.

## Interrupts and timing

- `v_sw` is called through `wf_nc` in the frame interrupt of [twist.asm](twist.asm.md), after the music, with interrupts off.
- At most `MANY` = 8 pictures are copied in a frame, 256 bytes each with LDI (1,304 NOPs a picture for the copying loop). If a record has more, `V_DONE` remembers how many are done, the record stays, and the rest goes in the next frame.
- The pictures of a step are sorted by the converter, topmost first, so that copying stays ahead of the beam.
- `V_FREE` counts free pages. `v_one` waits at `vo_3` until the interrupt has copied one.
- The first record is on from `VAL_GO`, but black until `VAL_FAD`; the second follows at `VAL_FAL`, when the balls begin to fall (`V_ONCE` = 1 marks this).
- `V_LATE` counts records shown late, `V_N` how many are ready. The notes give never fewer than 3 of 8.
- The raster interrupt has one event left: line `VAL_TOP` - 3, where `x_val` sets the split and the valley's inks.

## Self-modifying code

None in the drawing. The start patches `wf_pg` and `wf_nc` in the frame interrupt.

## Traps

- The last 32 bytes of a page are cleared without PUSH. An interrupt during the PUSHes writes below SP, and there must still be room in the page; what it leaves is overwritten by the following PUSHes and by those 32 writes.
- `v_rec` runs in the foreground and in the interrupt. It may use only registers.
- The foreground has bank 0xC6 at 0x4000, the interrupt the ASIC. No stack may be there.
- The order of the streams is the order of the code: each pointer only moves forward, and a byte read too many shifts everything after it.
- `V_S` and `V_B` are walked with `inc l`: they must not cross a page.
- 0xC002 is a fixed address: stars.asm reads the rows' table there (`X_VRW`). The `jr v_go` before it must stay two bytes long.
- Balls that are gone keep flying in `V_B`; only the sprites forget them.
