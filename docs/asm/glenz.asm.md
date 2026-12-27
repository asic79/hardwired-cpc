# glenz.asm - the glenz vectors: titles, main loop, frame interrupt

Four titles in mode 1 fade in and out, then a transparent solid of 48 faces turns and changes its shape in mode 0. This file shows the titles, decides which moment of the animation the next picture shows, and keeps music and screen changes running from the frame interrupt. The object itself is made by [glzcalc.asm](glzcalc.asm.md) (corners, faces) and [glzdraw.asm](glzdraw.asm.md) (edges, fill). See [the part in the write-up](../WRITEUP.md#glenz-vectors); converter `tools/hwglenz.py`; shared variables in `glz_v.inc`. The raster interrupt comes from [bobs.asm](bobs.asm.md), the helpers `s_in`, `s_out`, `s_unz` from [spl.asm](spl.asm.md).

## How it works

1. **Taking over.** `spl.asm` copies this overlay to `GLZ_ORG` and jumps to its first byte. The code clears its variables, then patches the running interrupt with interrupts off: a new entry, a new exit and a new line 255 routine. The old picture's timing goes on: `G_T` is worked out from the old part's counter `S_CNT`.
2. **Titles.** Each title is unpacked into RAM bank 0xC7 and copied to the hidden screen while the title before it is shown. `S_RDY` = 1 tells the interrupt that it is drawn. While the last title is on, the two banks get the object's code: 0xC6 `glzdraw.asm`, 0xC7 `glzcalc.asm`. Then both screens are cleared.
3. **The object.** The animation does not count pictures, it counts time. `g_when` gives the frame in which the picture begun now is expected to be seen: now + 3 (`LEAD`), and one more if the picture before still waits. The difference to the picture before is the number of spring steps (`g_step`). So a slow picture makes the animation coarser, never slower.
4. **Overlap.** Corners, faces and edge marks go to RAM that is not displayed, so they are made while the previous picture is still waiting for its frame. Only `g_fill` in `glzdraw.asm` waits for `S_RDY` = 0, then takes the free screen.
5. **End.** At `GZ_N` frames both screens are cleared, `ELA_N` bytes of the next overlay are copied to `ELA_ORG`, and the code jumps there.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `GLZ_ORG` = 0xA000 | up to 0x500 (`GLZ_N`) | this code, copied from page `GLZ_PAGE` |
| 0x9700 (`G_XY`) - `S_V` | 192 bytes | variables of the part, cleared at the start |
| `S_V` = 0x97C0 | - | variables shared with `spl.asm`: `S_RDY`, `S_SCR`, `S_CFG`, `S_PAGE`, `S_LATE` |
| `G_TOPS` = 0xB400 | 3 pages, 144 bytes used in each | per column notes for `glzdraw.asm`; set here to 255, 0, 255, 0 ... |
| `G_XSTK` = 0x9E40 | grows down | stack of the short raster interrupts |
| `G_ISTK` = 0x9F80 | grows down | stack of the line 255 interrupt |
| `G_TSTK` = 0x9E00 | grows down | where `glzdraw.asm` parks SP between two columns |
| bank 0xC7 | 16 KB | an unpacked title, later `glzcalc.asm` |
| bank 0xC6 | 16 KB | `glzdraw.asm` |
| 0xC000, 0x0000 | 200 lines each | the two screens: `S_SCR` = 0 is 0xC000, 1 is 0x0000. Both lie under ROMs: this file only writes them |

Variables of this file (addresses in `glz_v.inc`): `G_T` the frame number the tools count in; `G_CNT` frames since the title came on, negative before the first; `G_TN` title changes still to come, 0 = the object; `G_PREV` the time of the picture before; `G_ISP` SP when the interrupt came.

## Data formats

- **Title table** at `GZ_TTL`, four records of 4 bytes: first line of the field, number of lines, address of the packed picture (word). A picture is 80 bytes a line, packed for `s_unz`.
- **`GZ_DRAW`, `GZ_CALC`**: the two banks' code, packed, in the same page.
- **`g_fade`**: 33 words (`TFRAMES`), ink 1 for each frame of a title: 13 frames white, 14 fading, 6 without.
- **`g_inks`**: 8 words, inks 0-7 of the object. The first four go to `B_F`, the bobs interrupt's list of field inks, the others straight to the palette.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| start (`GLZ_ORG`) | - | - | patches the interrupt, shows the titles (`gl_t`), runs the object (`gl_o`), starts the next part (`gl_e`) |
| `g_when` | `G_T`, `S_RDY` | HL = time relative to the object's start, may be negative; A, DE | time of the picture begun now |
| `g_wait` | - | A; `S_SCR` flipped | HALTs until the interrupt has shown the picture, then selects the other screen |
| `g_unz` | HL = packed data in the mapped page, A = bank | all | unpacks to 0x4000 in that bank, then switches it out |
| `g_wipe` | - | all | clears 200 lines of the hidden screen; same loop as `g_copy`, chosen by carry |
| `g_copy` | HL = source, C = first line, B = lines | HL behind the data | copies lines of 80 bytes to the hidden screen with unrolled `LDI` |
| `g_int` | - | - | 10 bytes, never run here: copied into `s_int` behind its PUSH AF. Saves SP, sets `G_XSTK`, jumps to `b_int` |
| `g_out` | SP anywhere | returns from the interrupt | common exit: sets `G_DIRTY`, takes SP back, POP AF, EI, RET |
| `g_fr` | BC, HL on the stack, ASIC page in | - | line 255: ROMs in, starts the music's lists; counts time, changes the picture and the title's ink; then builds the next lists with interrupts on |
| `gr_flip` | `S_SCR` | A; `S_RDY` = 0 | shows screen `S_SCR` from now on (split address, and `bi_sh` for later frames) |

## Interrupts and timing

- While `g_fill` runs, SP points into the marks at 0x4000-0x7FFF. An interrupt pushes its return address and AF there. The handler must change SP **before** it lets the ASIC page in at 0x4000: any later push would land in sprite memory. `g_int` does that. It takes 9 NOPs, as many as the code it replaces, so the ink changes on the raster lines stay in place.
- The four damaged bytes are repaired by the drawing code, which looks at `G_DIRTY`.
- `g_fr` first moves to `G_ISTK`, because `G_XSTK` is needed by the raster interrupts that come while the music is made. These overwrite `G_ISP`, so its value is pushed at the start and written back, with interrupts off, at the end.
- `g_fr` returns the machine as it was: cart page `S_PAGE`, RAM bank `S_CFG` (0: none). The main program must therefore always change pages and banks through these variables (`s_in`, `s_out`).
- A title that is not ready at its frame is delayed frame by frame and counted in `S_LATE`. An object picture is shown at the first line 255 after it is ready.
- A picture of the object takes about 43,000 NOPs in the middle, 2.97 frames on average.

## Self-modifying code

All of it is in other files' interrupt code:

| Place | Written by | Meaning |
|---|---|---|
| `s_int` + 1, 10 bytes | start | `g_int` |
| `bi_fr` - 3, 3 bytes | start | the end of `b_int` becomes `JP g_out` |
| `bi_hk` + 1 | start | line 255 goes on at `g_fr` |
| `bi_md` + 1 | `g_fr` | 0x80 = mode 0 for the object |
| `bi_sh` + 1 | `gr_flip` | high byte of the screen address in frames that follow |

## Traps

- The main program switches interrupts off only right after a HALT: the next raster interrupt is at least 9 lines away then.
- The loop at `gl_4` would run 256 times for a difference of 0. That cannot happen: a new picture is only finished after the one before was shown, so the time always moves on.
- `G_TOPS` is used up to byte 143 of each page only. The bobs' variables follow in the last page.
- The code that is still used while the next overlay is copied (the copy loop, the interrupt) must lie below `ELA_ORG` (0xA410). `GLZ_N` allows the file to reach 0xA500, and no assert checks this case.
