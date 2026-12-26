# show.inc - the picture stream of the intro

Shows the cinematic intro: full-screen pictures, fades, moving parts, at 50 Hz. It plays a stream of one record a frame that says which inks, which screen and which bytes. Part of the kernel ([main.asm](main.asm.md)). Background: [Cinematic intro](../WRITEUP.md#cinematic-intro). The stream is planned and written by `tools/hwshow.py`; packed pictures go through [unpack.inc](unpack.inc.md).

## How it works

Three screens take turns: 0xC000, 0x4000 and 0x0000. The last is under the kernel's ROM; writes reach the RAM. The stream sends the bytes that change into a hidden screen ahead of time, then a later record shows it. Small changes go straight to the visible screen, ahead of the beam. The player knows nothing of this; the tool has planned what is written when.

Each frame has two halves. `show_head` runs directly below the picture and sets what is seen at once: inks, screen address, sprite size, mode. Then comes the music. `show_runs` copies the bytes, which may take longer.

Big pictures come packed. A record can start a job for the unpacker, give it a share of this frame's time, or draw lists that lie unpacked in a RAM bank (`show_more`). The music's first pattern is unpacked by the same way during the last pictures.

The runs are copied by unrolled code without a counter. The chain of 80 LDIs ends exactly at a page boundary. For n bytes the entry has the low byte -2n, so `neg` of twice the length *is* the address.

## Memory

| Symbol | Address | What |
|---|---|---|
| `S_LEFT` | 0x8B03 | records to go (word) |
| `S_PTR`, `S_PAGE` | 0x8B05, 0x8B07 | the stream: address at 0xC000, cart page |
| `S_NEXT` | 0x8B08 | the next entry of `show_pages` |
| `S_FLAG` | 0x8B0A | this record's flags; 0 after the end |
| `S_MODE` | 0x8B0B | the Gate Array's mode byte |
| 0x0000, 0x4000, 0xC000 | 16 KB each | the three screens |
| `ASIC_SPRRAM` | 0x4000 | sprite pixels, for runs with the ASIC page in |
| banks 0xC4-0xC7 | | pictures unpacked ahead |

`show_pages` is the list of the stream's cart pages, from the macro `SHOW_PAGES` in the generated `show_n.inc`.

## Data formats

**A record**: flags, then in this order what they announce:

| Flag | Follows |
|---|---|
| 0x01 | 64 bytes for `ASIC_PAL`: inks 0-15, border, sprite inks 1-15 |
| 0x02 | CRTC register 12: the screen |
| 0x04 | magnification of the `TEXT_N` text sprites (0 = off) |
| 0x20 | the Gate Array's mode byte |
| 0x08 | sprite runs (written with the ASIC page in) |
| 0x10 | screen runs (written with RAM at 0x4000) |
| 0x40 | more, see below |
| 0x80 | nothing; the next record is at the start of the next page |

**A run**: a length 1-80, 0 = the list ends. Then the distance from the end of the last run + 1; if this is 0, a two-byte address follows. Then the bytes. With bit 7 set in the length, one byte follows and is repeated.

**More**: a byte of flags, then in this order:

| Flag | Follows / does |
|---|---|
| 0x01 | number of lists, RAM configuration, address: draw run lists from a bank |
| 0x02 | a job for `up_start`: cart page, address, bank, rate |
| 0x08 | starts the job of the music's first pattern (`order`) |
| 0x10 | `mn_1` with the first entry of `order`: the first pattern is ready, the second job starts |
| 0x04 | unpack now: bytes / 8, or 0 = the whole job |

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `show_init` | ASIC page in | all | places the text sprites, plays the first `SHOW_PRE` records at once |
| `show_head` | ASIC page in | A, BC, DE, HL, IX | the visible part of the next record |
| `show_runs` | ASIC page in | all but IY and the second register set | its bytes; `show_more`; the page's end |
| `sr_page` | - | A, HL | the next cart page of the stream |
| `show_more` | HL = the record's rest | HL behind it | the record's last field |
| `runs` | HL = runs, DE = the end of the last one | HL behind the list, DE behind the last byte; A, BC, IX | copies a list of runs |

## Inner loop

The way into the chain (from `runs`):

```
run_1:  ld    a,c
        add   a,a
        jr    c,run_f
        neg
        ld    ixl,a
        ld    ixh,runs >> 8
        jp    (ix)
```

C is the length. Doubled it is the size of so many LDIs, 2 bytes each; bit 7 falls into carry and tells a repeated byte. `neg` gives the distance back from the page's end. The LDIs move HL and DE by themselves, and BC is not needed. `run_f` does the same in the next page with 80 x `ld (de),a` / `inc de`.

Cost from the source: 37 NOPs + 5 a byte; a repeated byte 42 + 4 a byte.

## Interrupts and timing

Interrupts are off. `show_head` must be done before the next picture starts. DETAILS.md gives at most 12,600 NOPs of picture bytes a frame, after about 75 lines of sound.

## Traps

- `runs` is page-aligned; its loop must stay below 96 bytes, and the chains start at + 96 of two pages following each other. The asserts and `ds` keep that.
- With RAM configuration 0xC1 the lists are at 0xC000 (bank 7) and the screen is the one at 0x4000. Then the upper ROM must be out: `show_more` tests bit 7 of the list's address for it.
- `show_runs` switches the ASIC page out and in without setting `R_CUR`. That is allowed only because no interrupt can come here.
- A sprite run and a screen run may have the same address 0x4000-0x7FFF; only the flag tells them apart.
