# toilet.asm - the raytraced toilet: a film from the cartridge

A raytraced object turns: 36 pictures of 86 x 70 pixels in mode 0, each line shown twice, a new picture every three frames. A window opens over it at the start and closes at the end. Two screens are used, and only the bytes that differ from the picture two before are copied, straight from the cartridge. See [the write-up](../WRITEUP.md#raytraced-toilet); converter and model: `tools/hwtoilet.py`. The part before is [bubbles.asm](bubbles.asm.md), the next is [twist.asm](twist.asm.md).

## How it works

1. The beginning runs in the cart page itself. It waits for its time, copies the interrupt to `T_HORG`, hooks it in, waits until that interrupt has set up the display (`T_SW`), and copies the player to `T_ORG`.
2. The player clears both screens with PUSH, with the ROMs switched out, and then makes picture after picture (`t_l`).
3. **Why two before:** with two screens in turns, the hidden one still holds the picture before last. A record stores what changes from that one, so all 36 records together form an endless loop.
4. **The window** is a number e: lines 0 to e - 1 and 70 - e to 69 are hidden. For picture N it is (68 - 3N) / 2 while opening, (3N - 672) / 2 while closing, 35 at most. Three values are kept: `T_E0` for the picture two before (what this screen shows), `T_E1`, `T_E2` for the new one.
5. The difference record is drawn for the lines that were visible before **and** are visible now. Lines that become visible have no old picture to differ from: they come whole from a second, packed record, unpacked to `T_BUF`. Lines that go are cleared to blue (`t_bl`).
6. Drawing is ahead of time. `T_DUE` tells the interrupt in which frame to show the picture. It then changes screen and inks and clears `S_RDY`.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000, page `TOI_PAGE` | 0x580 (`TOI_CODE`) | this file; records fill the rest of the page and three more |
| `T_HORG` = 0x9480 | to 0x95FF | interrupt and variables |
| `T_ORG` = 0xA410 | up to `T_BUF` | the player and its tables |
| `T_BUF` = 0xAC00 | to 0xB690 | unpacked record of uncovered lines |
| 0xC000, 0x0000 | 16 KB each | the screens, `S_SCR` = 0, 1; written under the ROMs |
| `t_ink` | 32 | the inks shown with the next picture |

Variables: `T_SW` 1 = the display is still the old part's; `T_MB` 1 = music is being made; `T_DUE`; `T_N` picture number, `T_K` the same modulo 36, `T_R` the record's address, `T_T` the next due time.

## Data formats

- **A record**, not packed: for each of the 70 lines one byte with the number of runs. For each run: bytes to skip from the end of the last run, number of bytes, the bytes. Differences 4 bytes apart or closer are one run.
- **The uncovered lines** have the same format, a whole line as one run of 43, and are packed for `s_unz`.
- **`tt_tab`** (`toi_t.inc`), 3 bytes a record: cart page, address. Entries 0-35 are the differences, from 36 on the uncovered lines, starting with picture `TOI_N1`.
- **`tt_rows`**: 70 words, the address of each picture line's first screen line, relative to the screen. Its second one is at + 0x800.
- **`tt_ink`**: 16 words.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| start (0xC000) | `G_T` | - | see above |
| `t_out` | - | returns from the interrupt | SP from `G_ISP`, POP AF, EI, RET |
| `t_fr` | BC, HL on the stack | - | line 255: music, time, change of pictures |
| `tf_new` | - | A, BC, DE, HL; `T_SW` = 0 | once: sprites off, all inks blue, mode 0, a new list of raster events, the original first bytes of `bi_top` and `bi_bot` |
| `t_l` | `T_N`, `T_K`, `T_E0`, `T_E1`, `T_T` | - | the loop of pictures; ends in `tl_9`, which starts `twist.asm` |
| `t_get` | A = record | page mapped, HL = its address; A, DE | |
| `t_ren` | HL = record, A = lines to leave out at top and bottom | all but the EXX set and AF' | copies the runs, every line twice |
| `tr_j` | IX = entry in the row of LDI | as LDI | `JP (IX)`, so that `CALL` can reach it |
| `t_bl` | A = line | A, DE, HL | clears a picture line, both screen lines |
| `tb_1` | HL | A stays, B | 43 bytes of one screen line |

## Inner loop

One run, after the skip count has been added to DE. HL = record, DE = screen, `tr_e` = the RET behind 43 `LDI`:

```
tr_2:   ld    a,(hl)              ; so many LDI
        inc   hl
        add   a,a
        cpl
        add   a,(tr_e & 255) + 1
        ld    ixl,a
        push  hl
        push  de
        call  tr_j
        pop   de
        pop   hl
        set   3,d
        call  tr_j
        res   3,d
        pop   bc
        djnz  tr_1
```

- The length n becomes a jump address: `tr_e` - 2n, formed in IXL as NOT(2n) + `tr_e` + 1.
- The first `CALL` copies the run; HL and DE come back from the stack, bit 3 of D selects the line below, the second `CALL` copies it again.
- After the second copy both HL and DE are at the right place for the next run.
- BC has to be saved: `LDI` counts it down.

A run costs about 70 NOPs, the skip included, and each byte 10 (two `LDI`), counted from the listing. This is why differences up to 4 bytes apart are joined.

## Interrupts and timing

- `t_fr` starts the music lists (`mus_go`) before anything that takes a varying time.
- Music making can last longer than a frame, so `t_fr` can interrupt itself anywhere. It decides which stack to use by looking at where SP was (`G_ISP` in 0x9E00-0x9FFF: go on below it; else `G_ISTK`). A flag would be wrong for a few instructions.
- When `T_MB` is set, the nested interrupt does no work and does not count `G_T`.
- A picture takes 25,200 NOPs at most; three frames leave about 38,000.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `tr_b`, `tb_b` | `t_l` | high byte of the hidden screen, 0xC0 or 0 |
| `tr_lo`, `tr_hi` | `t_ren` | first line to draw, the line after the last |
| `tp_sp` | the player's start | SP |
| `bi_fr` - 2, `bi_hk` + 1, `bi_md` + 1, `bi_sh` + 1, `bi_top`, `bi_bot` | start, `t_fr`, `tf_new` | in `bobs.asm`: exit, line 255, mode, screen, the parts that `bubbles.asm` had replaced |

## Traps

- **Clearing with PUSH and interrupts on** needs the ROMs out: the return address lies in screen RAM and must be readable. `S_ROMS` = 0x0C makes the interrupt switch them out again before it returns.
- **LDIR over the screen** (copying a byte to the next) would read ROM. `tb_1` writes with `LD (HL)`.
- The row of 43 `LDI` and `tr_e` must be in one page: only IXL is computed. The conditional `ds` takes care of that.
- The interrupt restores no RAM bank here: the player must not use one.
- `spl.asm`'s helpers (from 0x9191 on) are still called, so they must end below `T_HORG`; nothing in this file checks it.
- The loop runs two pictures past `TOI_N2`, with the window closed, so that both screens end empty.
