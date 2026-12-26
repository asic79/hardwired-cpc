# plus.inc - the CPC Plus / GX4000 constants

Names for the ports and registers the Plus adds to the CPC. No code and no RAM: only `equ` lines, included by [main.asm](main.asm.md). The later parts do not include it; they get the same names from `build/kern.inc` (see [main.asm](main.asm.md)). The helpers that use them are in [plus_lib.inc](plus_lib.inc.md); the hardware behind them is described in [CPC-PLUS-NOTES.md](../CPC-PLUS-NOTES.md).

## Ports and values

| Name | Value | What |
|---|---|---|
| `GA_PORT` | 0x7F00 | Gate Array: screen mode and ROMs, RAM configuration (0xC0 + n), and RMR2 once the ASIC is unlocked |
| `GA_MODE1_LO` | 0x89 | mode 1, lower ROM on, upper ROM off |
| `GA_MODE1_LOUP` | 0x81 | mode 1, both ROMs on. The code writes `GA_MODE1_LOUP - 1` (0x80) for mode 0 |
| `RMR2_P0_ASIC` | 0xB8 | cart page 0 at 0x0000, the ASIC register page at 0x4000-0x7FFF |
| `RMR2_P0` | 0xA0 | cart page 0 at 0x0000, RAM at 0x4000 |
| `UROM_PORT` | 0xDF00 | upper ROM select: 0x80 + cart page puts that page at 0xC000 (reads only) |

RMR2 is a byte `0b101LLPPP`: PPP is the cart page for the lower ROM, LL says where it goes. LL = 11 means 0x0000 with the ASIC page visible.

## Memory

The ASIC registers. They exist only while RMR2 has the ASIC page in.

| Name | Address | What |
|---|---|---|
| `ASIC_SPRRAM` | 0x4000 | 16 sprites x 256 bytes, one pixel a byte, low nibble only |
| `ASIC_SPR` | 0x6000 | sprite n at + 8n: X word, Y word, + 4 magnification (0 = off) |
| `ASIC_PAL` | 0x6400 | inks 0-15, 2 bytes each: red << 4 \| blue, then green |
| `ASIC_BORDER` | 0x6420 | the border's ink |
| `ASIC_SPRPAL` | 0x6422 | sprite pens 1-15 |
| `ASIC_PRI` | 0x6800 | line of the programmable raster interrupt, 0 = off |
| `ASIC_SPLT` | 0x6801 | split-screen line |
| `ASIC_SSA` | 0x6802 | the split's start address, **high byte first** |
| `ASIC_SSCR` | 0x6804 | soft scroll |
| `ASIC_IVR` | 0x6805 | interrupt vector |
| `ASIC_DMA0` | 0x6C00 | sound-DMA channel 0's list address (low, high), + 2 prescaler; channels 1 and 2 at + 4 and + 8 |
| `ASIC_DCSR` | 0x6C0F | DMA control / status; bits 0-2 start the channels |

The three palette blocks follow each other, so one 64-byte copy to `ASIC_PAL` sets everything ([show.inc](show.inc.md) does that).

## Data formats

The sprite magnification byte is `(X << 2) | Y`, each 1 = x1, 2 = x2, 3 = x4. X counts mode 2 pixels (640 across), Y lines. The combinations with a name: `SPR_X1Y1`, `SPR_X2Y1`, `SPR_X2Y2`, `SPR_X4Y1`, `SPR_X4Y2`.

## Traps

- The ASIC page covers the RAM at 0x4000-0x7FFF, also a bank that is switched in there. A write meant for RAM then lands in sprites or registers.
- `ASIC_SSA` is high byte first, `ASIC_DMA0` low byte first.
