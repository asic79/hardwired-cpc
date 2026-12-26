# plus_lib.inc - ASIC unlock, paging writes, CRTC setup

The three helpers every Plus program needs. [main.asm](main.asm.md) includes the file in the kernel page and calls `crtc_init` and `asic_unlock` once at power-on. `rm_set` is used all the time, by the overlays too. Constants: [plus.inc](plus.inc.md).

## How it works

`asic_unlock` sends 17 bytes to the CRTC select port 0xBC00. After that sequence the ASIC accepts RMR2 values through the Gate Array port.

`rm_set` and `cfg_set` are two names for one routine, an `out` to 0x7F00. The value decides what it means: 0xA0-0xBF is RMR2, 0xC0-0xC7 a RAM configuration, 0x80-0x8F the mode and the ROMs. Two names only make the calls readable.

## Data formats

`ci_tab` holds CRTC registers 0 to 13: 63, 40, 46, 0x8E, 38, 0, 25, 30, 0, 7, 0, 0, 0x30, 0. That is 64 characters a line, 39 rows of 8 lines (312 lines), 25 rows seen, the sync at row 30, and the screen at 0xC000.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `asic_unlock` | - | A, E, HL; BC = 0xBC00 | sends the 17 bytes of `au_seq` |
| `rm_set`, `cfg_set` | A = the value | nothing (BC is saved) | writes A to 0x7F00 |
| `crtc_init` | - | A, BC, E, HL | writes the 14 registers of `ci_tab` (the loop is `ci_l`) |

## Traps

- `rm_set` uses the stack: SP must be in RAM that stays readable when the paging changes.
- With interrupts on, a program that changes RMR2 must store the value in `R_CUR` first. The raster interrupts put `R_CUR` back at their end ([unpack.inc](unpack.inc.md), `bank_in` and `bank_out`).
