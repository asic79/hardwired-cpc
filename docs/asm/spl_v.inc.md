# spl_v.inc - variables of the B-splines and the parts after them

RAM addresses that [spl.asm](spl.asm.md) and [splbank.asm](splbank.asm.md) share, although they are assembled apart. No code. The later parts include it as well, for the double buffer's variables. The area was the bobs' tables and code before.

## Memory

| Symbol | Address | Size | What |
|---|---|---|---|
| `S_REC` | 0x9700 | up to 192 | the picture's record (format in [splbank.asm](splbank.asm.md)) |
| `S_V` | 0x97C0 | 48 | the variables below |
| `S_ENDS` | + 0 | 8 | ends of the notes: screen 0 steep, flat, screen 1 steep, flat |
| `S_TS`, `S_TF` | + 8, + 10 | 2 each | the notes being written, steep and flat |
| `S_DRAW` | + 12 | 1 | spl.asm uses it as `S_CFG`: the RAM configuration that is in, 0 = none |
| `S_CNT` | + 13 | 1 | frames until the next picture is due; may go below 0 |
| `S_RDY` | + 14 | 1 | 1 = the next picture is drawn; the interrupt clears it when it shows it |
| `S_NEXT` | + 15 | 7 | that picture's frames, then three inks |
| `S_SCR` | + 23 | 1 | the screen that is drawn on, 0 = 0xC000, 1 = 0x0000 |
| `S_PTR` | + 24 | 2 | the script |
| `S_LATE` | + 26 | 1 | pictures shown late |
| `S_SP` | + 28 | 2 | room for SP |
| `TR_S0`, `TR_F0` | 0x9AFE, 0xA910 | | screen 0's notes, steep and flat: they start here and grow downwards |
| `TR_S1`, `TR_F1` | 0xB690, 0xB3F0 | | the same for screen 1 |

spl.asm adds `S_ROMS`, `S_PAGE` and `S_SW` at + 30, + 31 and + 32.

## Traps

- An interrupt may use the 80 bytes below the end of a list of notes.
- `S_RDY` and `S_SCR` are a protocol. The program sets `S_RDY` when a picture is done, waits until it is 0, and only then changes `S_SCR`; the interrupt reads `S_SCR` to know which screen to show.
