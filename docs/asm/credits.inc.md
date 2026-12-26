# credits.inc - the credits: strips placed by raster interrupts

Large names float up and down, each on its own, at 50 Hz in mode 1 over 256 lines. Nothing is redrawn to move: a line of text is a strip in screen RAM, and the split screen with the vertical soft scroll puts it where it belongs, up to six a frame. Part of the kernel ([main.asm](main.asm.md)); it ends by loading [zoom.asm](zoom.asm.md). Background: [Credits](../WRITEUP.md#credits). The script is made by `tools/hwcred.py`.

## How it works

**Strips.** There are 12 slots of 4 character rows, six at 0xC000 and six at 0x0000; 0x4000 stays blank. A strip is 29 rows of 76 bytes. It comes packed from the cart into bank 0xC6 or 0xC7 and is copied from there into a slot in two halves.

**Placing.** The split screen sets a new start address below a given line, but only by character rows. The soft scroll supplies the rest. The strip shows raster (line + scroll) & 7 of its row, so for a strip whose first row is r and which starts at line l the scroll is (r - l) & 7. `cr_disp` calculates that and writes a list of events. Each event is one interrupt: it sets the split, the scroll, and the line of the next interrupt.

**The frame.** The last event, at line 255, sets `C_FLAG`. The main loop `cframe` waits for it, then calls `mus_go`, `cr_step` (the script, the new event list), `mus_build`, `up_step` for the music, `cr_work` for the slow jobs, `next_f`. The interrupts go on over all of this.

**Two unpackers.** The music's pattern and the credits' strips are unpacked in the same frames. There is one decoder and two sets of variables: `up_swap` exchanges the 14 bytes at `U_PH` with those at `C_UP`.

**Changing the frame's height.** The intro has 200 visible lines, the credits 256. `cred_start` makes one frame of 35 rows and then moves the sync from row 30 to row 34. From sync to sync it stays 312 lines, and the new line 255 is the moment of the old line 223. At the end `cr_end` makes one frame of 43 rows, as the next part's sync is 32 lines higher again.

## Memory

| Symbol | Address | What |
|---|---|---|
| `C_ON` | 0x8B20 | which interrupt is on (see [main.asm](main.asm.md)); 0xB8 here |
| `C_FLAG` | 0x8B21 | set at line 255 |
| `C_EV` | 0x8B22 | the next event |
| `C_PTR` | 0x8B24 | the script, in cart page `CR_PAGE` at 0xC000 |
| `C_WAIT` | 0x8B26 | frames without a record |
| `C_TODO` | 0x8B27 | this frame's flags |
| `C_COPY` | 0x8B28 | 6 bytes: bank, from, to, rows |
| `C_CLR` | 0x8B2E | high byte of the 4 KB to clear |
| `C_UP` | 0x8B30 | the second unpacker, 14 bytes |
| `C_TOP` | 0x8B3E | the soft scroll of line 0 |
| `C_PRI` | 0x8B3F | the first event's interrupt line |
| `C_SP` | 0x8B40 | SP, saved by `cr_clr` |
| `C_NUP` | 0x8B42 | calls of the unpacker in this frame |
| `E_BUF` | 0x8C00 | the events, 5 bytes each, page-aligned |
| `cr_ma` | ROM | CRTC start address of each slot, words |

## Data formats

**An event** in `E_BUF`: split line (the strip's line - 1), address high, address low, scroll, line of the next interrupt. A 0 as the split line is the end of the frame.

**A record of the script**: a byte of flags, then in this order:

| Flag | Follows |
|---|---|
| 0x01 | display: slot at the top (12 = blank), its first row, number of events, then per event the line and slot \| first row << 4 |
| 0x08 | inks 1-3, 6 bytes |
| 0x04 | a job for the second unpacker: page, address, bank, rate |
| 0x02 | a copy: bank, from, to, rows |
| 0x20 | clear 4 KB: high byte |
| 0x10 | how many times to call the unpacker |

A record 0, n means: nothing for n frames. 0xFF is the end.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `cr_int` | AF on the stack | all kept | the raster interrupt, from 0x0038 |
| `cred_start` | interrupts off | goes on into `cframe` | black, then the change to 256 lines |
| `cframe` | - | loops; leaves in `cr_end` | a frame |
| `next_f` | - | HL | `FRAME` + 1 |
| `crtc` | D = register, E = value | BC | a CRTC register |
| `cr_step` | ASIC page in | A, BC, DE, HL, IX | the frame's record; at the end loads zoom.asm and jumps to 0x9000 |
| `cr_disp` | HL = slot, row, events | HL behind; A, BC, DE, IX | start address, `C_TOP`, `C_PRI`, the events |
| `cr_work` | - | all but IY | clear, copy, unpack |
| `up_swap` | - | A, BC, DE | exchanges the two unpackers' variables |
| `cr_clr` | `C_CLR` | A, B, HL; interrupts are **on** after it | clears 4 KB with PUSH |
| `cr_copy` | `C_COPY` | AF, AF', BC, DE, HL | rows of `CR_W` bytes from a bank to the screen |

## Inner loop

`cr_clr`, 256 turns of 16 bytes:

```
cc_1:   push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        push  hl
        djnz  cc_1
```

HL = 0 and SP starts at the end of the block. A PUSH writes 2 bytes in 4 NOPs, so a turn is 32 NOPs + 4 for the DJNZ, 36 for 16 bytes. B = 0 at the start gives 256 turns.

## Interrupts and timing

- An interrupt comes three lines above the strip, in that line's sync. Split line and address are written before the next line's display ends. The scroll must be written in the border at the end of the line after that: one emulator counts it at once, another from the following line, and that line can be the last one of the strip above. The wait `CR_DLY` (14 turns of DJNZ) places it.
- The handler sets RMR2 to the ASIC page and puts `R_CUR` back. Everything that takes the ASIC page out while interrupts are on must keep `R_CUR` right.
- `cred_start` sets the next frame's interrupt (line 16) before it builds the music: if the music takes longer, the interrupt stays pending.
- `tools/hwcred.py` plans 10,600 NOPs a frame for the jobs and takes 120 of them off for a split.

## Traps

- `cr_clr` moves SP, so it runs with interrupts off, and it always ends with `ei`. A caller that needs them off must follow with `di`, as zoom.asm does.
- `E_BUF` must be page-aligned (`inc e`).
- `cr_step` writes the new events after line 255, when the interrupt is through with the old ones. Do not move it.
- `cr_end` runs with interrupts on and has time for only 0x400 bytes of the next part. That part copies its rest by itself.
- `L_CRED` must be `L_FRAME` + 32; an assert checks it.
