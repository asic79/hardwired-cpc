# icerec.inc - the vector ice as a stream of changes

It writes what changed from one picture to the next into spare RAM, and plays it back onto the screen fast enough for 50 pictures a second. [icecalc.inc](icecalc.inc.md) makes the picture and the map of changed bytes; [ice.asm](ice.asm.md) calls `i_scan` after each picture and `i_play` from the frame's work. See [Vector ice](../WRITEUP.md#vector-ice) and [hwice.py](../../tools/hwice.py).

## How it works

**The stream is made of jumps.** The player's code lies in one page (`il_page`): 52 `LDI` in a row and behind them the small command routines. A command byte is simply the low byte of an address in that page. The player loads it into IXL and does `jp (ix)`. To copy n bytes it enters the row of `LDI` n instructions before its end, which then falls through into fetching the next command. So the copy has no loop and no counter, and a command needs no decoding.

**Writing** (`i_scan`). For each row, the 7 map bytes are combined with OR; an empty row costs little. In the other rows the changed bytes are joined into runs. A new run costs 2 bytes, so a gap of one unchanged byte is copied along. The table `I_RUN` gives the first and last changed bit of a map byte at once; only map bytes with a larger gap (bit 7 set) are taken bit by bit (`ix_gap`).

**Short addresses.** A run stores only the low byte of its screen address. The high byte stays in D. If a row directly follows the last one within a character row, `il_n` adds 8 to D and also saves a byte. Otherwise `il_d` sets D.

**Pieces of RAM.** The stream runs through six pieces (`i_ram`), in a ring. When a piece's last page is nearly full, `il_j` sends the player on to the next one.

## Memory

| Piece | Bank | Pages |
|---|---|---|
| 0 | 0xC6 | 0x40-0x7F |
| 1 | 0xC7 | 0x40-0x7F |
| 2 | 0xC4 | 0x60-0x7F |
| 3 | 0xC5 | 0x60-0x7F |
| 4 | 0xC0 (standard RAM) | 0x60-0x7F |
| 5 | 0xC0 | 0x5A-0x5B |

| Symbol | What |
|---|---|
| `I_SCR` = `I_BASE` + 14 | the field's first byte on the screen; row 0 is the fourth line of a character row |
| `i_wa`, `i_wp`, `i_wl` | the writer: piece, address, the piece's last page |
| `i_ra`, `i_rp` | the reader: piece, address |
| `i_hi`, `i_lo`, `i_phi` | in `i_scan`: the row's high byte on the screen, its place in the map, its high byte in the picture |
| `i_was` | the row that would follow the last one written; 255: none |
| `i_flg` | 1: the next run begins its row with `il_n` |

## Data formats

| Bytes | Meaning |
|---|---|
| 104 - 2n, low byte, n bytes | copy n bytes (1-52) to D : low byte |
| `il_d`, high byte, then a run as above | D = high byte |
| `il_n`, low byte, 104 - 2n, n bytes | D = D + 8 (a line down), then a run |
| `il_j`, (not used) | go on at the start of the next piece |
| `il_end`, (not used) | the picture is complete |

The names stand for their low bytes. The player always reads the byte behind a command into E, so `il_j` and `il_end` have a byte that means nothing.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `i_ent` | A = piece | A = bank, HL = its two page bytes | Looks it up in `i_ram` |
| `i_seg` | A = piece | the bank at 0x4000, HL as above, DE kept | For the writer; also registers the bank in `S_CFG`, so that it is there again after an interrupt |
| `i_rseg` | A = piece | the bank at 0x4000, HL as above | For the player. It changes `S_CFG` too; the frame code (twist.asm) saves and restores that around the work after the music |
| `i_play` | `i_ra`, `i_rp` | both behind the picture; A, BC, DE, HL, IX | Replays one picture onto the screen |
| `i_scan` | `I_CHG`, `I_PIC`, `i_r0`, `i_r8` | the stream, `i_wa`, `i_wp`; the map is 0 again; all | Records one picture |
| `ix_put` | D = first column, E = last + 2, IXL and `i_phi` = the row in the picture, IYL = its low byte on the screen | the run in the stream; A, the other set | Writes one run. A run behind a page border gets its own `il_d` (`ix_far`) |
| `ix_j` | other set in, DE = the stream | DE = start of the next piece; A | Writes `il_j` and changes the piece |

## Inner loop

```
il_page:
        DUP   ICE_COLS
        ldi
        EDUP
il_next:
        ld    a,(hl)
        inc   hl
        ld    e,(hl)
        inc   hl
        ld    ixl,a
        jp    (ix)
```

HL = the stream, D = the high byte of the screen address, E = the low byte, IXH = the page of this code. A byte costs 5 NOPs (`ldi`). A run's start costs 12: 2 for each of the six instructions. BC is counted down by `ldi` and means nothing.

In `i_scan` the main set holds the scan (HL = map, B = rows left, C = row or column, D and E = the open run) and the other set the stream (DE').

## Interrupts and timing

The writer runs in the main program, the player in the frame's work on top of it. The writer must never overtake the reader in the ring; the waits for that are in `ice.asm` (`ia_1` to `ia_2n`).

## Traps

- Everything from `il_page` to `il_end` must stay in one page (`align 256` and an `assert`). `i_ram` must not cross a page (`assert`).
- The room is checked only once a row, and only in the piece's last page: from low byte 160 on the writer changes the piece. A wider field or more bytes a run would need a new limit.
- The player writes to the screen under the cart page and reads the stream at 0x4000. The stream can be in any bank, but not above 0x7FFF.
- The packed rise in the cart is this format with real low bytes of `il_page`. After a change of the commands' places it must be made again ([test_hwice_z80.py](../../tools/test_hwice_z80.py) compares it and can write it).
- Piece 4 lies over the plane's lines and the caption, piece 5 behind the columns of marks. They are free only because the stream gets there late.
