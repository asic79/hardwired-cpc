# music.inc - the soundtrack: three sound-DMA lists a frame

The music after the intro. Every 50 Hz frame this file builds three lists for the ASIC's sound DMA, which writes the AY's registers without the CPU. Channel 0 carries the tone voices' registers and voice A's changing pulse width, channel 1 the drums as 4-bit samples (a volume a line, 15.6 kHz), channel 2 voice C's pulse width. Part of the kernel ([main.asm](main.asm.md)); all parts call it. Background: [Music](../WRITEUP.md#4-music). The streams come from `tools/hwmusic.py`; the patterns are unpacked by [unpack.inc](unpack.inc.md); the intro's sound is in [intro.inc](intro.inc.md).

## How it works

**Double buffer.** There are two sets of lists. `mus_build` fills one while the DMA plays the other. It notes the addresses in `M_P0`, `M_P1`, `M_P2` and the channels in `M_PD`. In the next frame `mus_go` stops the DMA, writes these addresses and starts the channels. This takes a few instructions, so it can stand at a fixed raster line. That is why the work is split in two calls.

**Lists.** A list word is LOAD (0x0Rvv: register R = vv), PAUSE (0x10nn) or STOP (0x4020). A LOAD takes one line of 64 us, a PAUSE n lines.

**Tones.** The record of a frame holds channel 0's and channel 2's list in a short form. `LISTGEN` expands it: raw words are copied, and a SID-like wave is written as cycles of four words: LOAD level, PAUSE, LOAD 0, PAUSE. The record stores one level and two pause lengths a cycle, 2 bytes instead of 8.

**Drums.** Channel 1's list is 312 LOADs of register 9 and a STOP. The high bytes never change, so `mus_init` writes them once. A frame then only fills in 312 low bytes from 156 packed bytes, two volumes each. The 156 bytes are put together from a few pieces that are stored once anywhere in the cartridge. `mf_6` goes through the pieces and calls `digi` for each.

**Patterns.** The records of a pattern are unpacked into a RAM bank. While one pattern plays, `up_step` unpacks the next. When `M_LEFT` reaches 0, `mus_next` reads the next entry of `order`, which names the bank that now plays and the next job.

## Memory

| Symbol | Address | Size | What |
|---|---|---|---|
| `MB_0` | 0x8000, 0x8100 | 256 each | channel 0's lists, page-aligned |
| `MB_2` | 0x8200, 0x8300 | 256 each | channel 2's lists |
| `MB_1` | 0x8400, 0x8700 | 626 each | the drums' lists: 313 words |
| `M_BUF` | 0x8A00 | 1 | 0 / 1: which pair to build |
| `M_ORD` | + 1 | 2 | the next entry of `order` |
| `M_LEFT` | + 3 | 1 | frames left in this pattern |
| `M_BANK`, `M_PTR` | + 4, + 5 | 1, 2 | the bank of its records and the next record in it |
| `M_FLAG` | + 10 | 1 | the record's flags |
| `M_CPAGE`, `M_CPTR` | + 11, + 12 | 1, 2 | the next drum list: cart page (0xFF = silence), address |
| `M_LPAGE`, `M_LPTR` | + 14, + 15 | 1, 2 | where the last new drum bytes ended |
| `M_SEGS` | + 17 | 34 | this frame's drum list, copied, with a 0 behind it |
| `M_P0`, `M_P1`, `M_P2`, `M_PD` | + 60 .. + 66 | 2, 2, 2, 1 | the lists to start next, their channel bits |

ROM: `nib_hi`, `nib_lo`, `digi_t` and `order` are in [main.asm](main.asm.md); `zeros` is 156 bytes of silence.

## Data formats

**`order`**: first a job of 5 bytes for the first pattern, then entries of 7 bytes:

| Byte | What |
|---|---|
| 0 | frames; 0xFF = the end, back to the first entry (`order` + 5); see below |
| 1 | the bank its records are in: 0xC4-0xC7, bits 3-5 = where in the bank, in steps of 2 KB |
| 2 | the job that runs meanwhile: cart page, 0 = none |
| 3-4 | the job's address |
| 5 | the bank it unpacks to, in the same coding |
| 6 | bytes a frame |

**A record**: one a frame:

| Item | What |
|---|---|
| flags | bit 0: six bytes follow, copied to `M_CPAGE` .. `M_LPTR`: the drums go on elsewhere |
| channel 0's list, then channel 2's | number of groups; then per group: count of raw words, the words, count of cycles, and if that is not 0 the level and per cycle two bytes (high - 1, low - 1) |

**A drum list**: a count byte, then so many bytes of pieces. Count 0: page and address of the list follow instead. A piece starts with:

| Byte | Follows | Meaning |
|---|---|---|
| 1-156 | - | so many new bytes, from where the last new ones ended |
| 157 | n | n bytes of silence |
| 158 | address, page, n | new bytes from a new place |
| 160 + page | address, n | bytes that were stored before |
| 0 | - | the end (written by the player) |

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `mus_init` | - | all | empty lists, 312 LOADs in the drum lists, calls `int_init`. In a test build it also unpacks the first pattern |
| `mi_d` | HL = a drum list | A, BC, HL | 312 x LOAD R9,0 and STOP |
| `mus_next` | - | A, DE, HL | the next entry of `order` |
| `mn_1` | HL = an entry | A, DE, HL | the same for a given entry; [show.inc](show.inc.md) calls it for the first pattern |
| `mus_go` | ASIC page in | A, HL | starts the lists built last |
| `mus_build` | ASIC page in | AF, BC, DE, HL, IX; in the intro also IY and the second register set | builds the next lists; goes to `int_frame` while `I_LEFT` is not 0 |
| `list_a`, `list_c` | HL = the record's list, DE = the buffer | HL behind the list; A, BC, DE, IXL | `LISTGEN` for registers 8 and 10 |
| `digi` | A = bytes (0-156), HL = from, DE = in the drum list | HL and DE behind; A, BC | two volumes a byte |

`mus_build` leaves another cart page at 0xC000 when it returns.

## Inner loop

One of the 156 copies in `digi_u`:

```
        ld    c,(hl)
        inc   hl
        ld    a,(bc)
        ld    (de),a
        inc   e                   ; (DE is a multiple of 4 here)
        inc   e
        inc   b
        ld    a,(bc)
        ld    (de),a
        inc   e
        inc   de
        dec   b
```

B is the page of `nib_hi`, C the packed byte: `ld a,(bc)` gives the high nibble. It goes to the low byte of a LOAD word. Two `inc e` skip the high byte. `inc b` changes to `nib_lo` for the second volume. Only the last step is `inc de`, since only there a page can end. The source gives 20 NOPs a byte; the instructions add up to 19.

Every step is 12 bytes long. For fewer than 156 bytes `digi` enters the chain later: `digi_t` holds the address `digi_u + 12 * (156 - n)`, and `ex (sp),hl` / `ret` jumps there with HL restored.

## Interrupts and timing

- `mus_go` must run at the same raster line in every frame. The DMA goes on by itself, so a late start is heard. `tools/emuharness/hw_frame.py` measures that line.
- The byte after the final 0xFF is 0 if the order can loop, 1 if its first pattern would be in the other bank. The player does not look at it. The demo's order has a 1: a loop would read the wrong bank and crash, so [end.asm](end.asm.md) fades the music and stops the machine about 57 seconds before.
- `mus_build` has the rest of the frame, but must be finished before the next `mus_go`.
- `tools/hwmusic.py` counts about 100 NOPs for a piece. A frame has at most 4 pieces, and only 1 in the parts with no time to spare (`TIGHT`).
- `mus_build` may be interrupted: it changes the paging only through `bank_in` and `bank_out`, which keep `R_CUR` right.

## Traps

- The lists of channels 0 and 2 must stay below 256 bytes: `LISTGEN` counts with `inc l` only.
- `mf_m` saves the count on the stack and not in AF', because AF' may belong to the scene. Keep it so.
- The drums' high bytes are written once. Anything that writes to 0x8400-0x8971 destroys the drums for good.
- A drum list is read from the cart page at 0xC000, then the pieces map other pages. That is why it is copied to `M_SEGS` first.
