# intro.inc - the cinematic intro's sound

Plays the original's intro sound at 7.8 kHz (156 samples a frame) on all three AY channels, with the sound DMA. Part of the kernel ([main.asm](main.asm.md)). `mus_build` in [music.inc](music.inc.md) jumps here while the intro lasts. Background: [Cinematic intro](../WRITEUP.md#cinematic-intro) and [Music](../WRITEUP.md#4-music). The stream is made by `tools/hwintro.py`.

## How it works

1. **Two lists.** Channel 0 writes registers 8 and 10 in turns, channel 1 registers 9 and 7. A LOAD takes a line, so a sample is two lines. Register 7 is always set to 0x3F: tones and noise off, so that a volume register is a plain level. `ii_b` writes all words once; a frame only changes the volume bytes.
2. **Every channel carries the whole sound.** A level 0-30 becomes volume level / 2 on A and C and (level + 1) / 2 on B. Whatever the mix of the three is, it is the signal.
3. **Differences.** The stream holds the change of the level for every sample. There are only 16 different changes a table and two tables of step sizes, one chosen for each frame.
4. **Runs.** A byte of the stream stands for a run of 1-8 differences from a dictionary of 256 runs. `ii_run` copies the runs of a frame one behind the other to `I_DIFF`, 156 bytes in all. Each run stores where to enter a chain of eight LDIs, so there is no length counter.
5. **Levels.** `int_26` adds each difference to the level in L. HL then points into the volume table, so the addition is the table look-up at the same time.

## Memory

| Symbol | Address | Size | What |
|---|---|---|---|
| `IR` | 0x9000 | `IR_N` bytes | the dictionary, copied from the cart |
| `IB_0` | 0xA600, 0xA880 | 626 each | channel 0's lists: R8, R10 |
| `IB_1` | 0xAB00, 0xAD80 | 626 each | channel 1's lists: R9, R7 |
| `I_DIFF` | 0xB000 | 156 | the frame's differences, page-aligned |
| `I_LEFT` | 0x8A33 | 2 | frames to go; 0 = the intro is over |
| `I_PTR`, `I_PAGE` | 0x8A35, 0x8A37 | 2, 1 | the stream |
| `I_BUF` | 0x8A38 | 1 | the pair built last |
| `I_LEVEL` | 0x8A39 | 1 | the level after the last sample |
| `IT_PAGE` << 8 | 0x3D00 in ROM | 512 | level -> volume of A and C, on the next page that of B |

The buffers and the dictionary are free after the intro; overlays go there. The stream is in 7 cart pages from `INTRO_PAGE` (13) on.

## Data formats

**The dictionary** at `IR`: 256 low and 256 high bytes of the runs' addresses, the same again for the second table of differences, then the runs. A run: the low byte of its entry into the LDI chain, then 1-8 differences.

**The stream**, after the dictionary: per frame the number of runs, the high byte of the address table to use, then the runs' numbers. A 0 as the number of runs: the frame is at the start of the next page.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `int_init` | - | A, BC, DE, HL | builds the four lists, copies the dictionary, sets the variables |
| `ii_b` | HL = a list, D and E = its two registers | A, B, HL | 156 x LOAD D,0, LOAD E,0 (0x3F if E = 7), then STOP |
| `int_frame` | HL = `I_LEFT`, not 0 | all registers, also the second set, IX, IY | the lists of the next frame |
| `int_26` | BC = differences, DE = channel 0's list, IY = the middle of a third of channel 1's, H = `IT_PAGE`, L = level | BC, DE, IY, L go on | 52 samples (a `rept 26` of two) |
| `ii_run` | in the other register set: HL = run numbers, B = their number + 1; in this one: B = page of the address table, C = 0xFF, DE = `I_DIFF`, IXH = its own page | leaves to `if_3` | unpacks the differences |

## Inner loop

The macro `INTSMP`, one sample in 26 NOPs:

```
        ld    a,(bc)
        inc   c
        add   a,l
        ld    l,a
        ld    a,(hl)              ; A and C
        ld    (de),a
        inc   e
        inc   de
        ld    (de),a
        inc   e
        inc   de
        inc   h
        ld    a,(hl)              ; B
        ld    (iy + D),a
        dec   h
```

BC reads the difference; `add a,l` makes the new level, and HL is at once the address of its volume. DE goes through channel 0's list and writes the low bytes of two LOAD words. `inc h` selects the table for B. Its byte is written with IY and a constant offset, as no register pair is left. An offset reaches from -128 to 127, so the list is done in three thirds of 208 bytes, with IY in the middle of each.

`ii_run` changes register sets for every run, so that the numbers' pointer (HL, B) and the copy (HL, DE) do not disturb each other. The source gives 28 NOPs a run + 5 a difference; the instructions of a run add up to 29.

## Interrupts and timing

Interrupts are off in the whole intro frame. The sound takes about 75 lines (DETAILS.md). `tools/hwintro.py` writes each frame's unpacking cost to `build/intro_cost.bin`, and `tools/hwshow.py` plans the pictures around it.

## Traps

- C = 0xFF before `ii_run`: 156 LDIs then never borrow from B, which holds a page number.
- `ii_run` must be page-aligned, and the chain must start at `ii_run` + `I_CHAIN`, the value the tool has put into every run.
- `I_DIFF` must be page-aligned (`inc c`), and IY must be moved by `int_26` only.
- With `START_ORD` (test carts) `I_LEFT` starts at 2 and the two frames are silent: those carts have no intro pages.
