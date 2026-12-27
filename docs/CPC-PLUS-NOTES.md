# CPC Plus / GX4000 hardware notes

Facts the code relies on, each settled on a real GX4000 (photos
of the test carts in `tools/emutests/`, built with
`tools/build_emutest.sh NAME`) or in the emulators where noted.  Real
hardware is the truth; when an emulator disagrees, write a test cart, take a
photo, and record the result here.

## Memory and paging

- **Cartridge**: up to 32 pages of 16 KB (`.cpr`: a RIFF "AMS!" file, one
  `cbNN` chunk a page - `tools/mkcpr.py`).  Page 0 boots at 0x0000.
- **ASIC unlock**: 17 bytes to port 0xBCxx (`asic_unlock`, `src/plus_lib.inc`).
- **RMR2** (written through the Gate Array port 0x7Fxx once unlocked):
  `0b101LLPPP` - PPP the cart page (0-7) for the lower ROM, LL where:
  00 = 0x0000, 01 = 0x4000, 10 = 0x8000, 11 = 0x0000 **and** the ASIC
  register page at 0x4000-0x7FFF.  `0xB8` = page 0 at 0x0000 + ASIC page.
- **Upper ROM**: port 0xDFxx, `0x80 + page` (0-31) selects any cart page for
  0xC000-0xFFFF while the Gate Array's upper ROM is enabled (mode byte bit 3
  clear, e.g. 0x81 for mode 1).  Reads only - writes land in the RAM under it.
- **RAM configurations** (128 KB machines): Gate Array `0xC0 + n`.  A stock
  GX4000 has 64 KB; a 6128 Plus 128 KB.
- **Power-on RAM is not zero**: scattered set bits.  Never read RAM you have
  not written (`poweron_ram.asm`; konCePCja `-O system.ram_fill=sparse:<seed>`
  models it).

## ASIC register page (at 0x4000 with RMR2 LL = 11)

| Address | What |
|---|---|
| 0x4000-0x4FFF | sprite pixels: 16 sprites x 16 x 16, one byte a pixel, only the low nibble kept (pen 0-15, 0 = transparent) |
| 0x6000 + 8n | sprite n: X word (mode-2 pixels, 640 across), Y word (scan lines), +4 magnification (0 = off) |
| 0x6400 | inks 0-15, 2 bytes each: low = red << 4 \| blue, high = green (12-bit) |
| 0x6420 | border ink |
| 0x6422 | sprite pens 1-15 |
| 0x6800 | PRI: the programmable raster interrupt line (0 = off: the Gate Array's 300 Hz interrupts) |
| 0x6801 | split-screen line; 0x6802-0x6803 the split's start address (high, low) |
| 0x6804 | soft scroll |
| 0x6805 | IVR; bit 0 = 0: DMA interrupts are cleared by the acknowledge |
| 0x6C00 / 04 / 08 | DMA channels 0-2: list address (low, high), +2 prescaler |
| 0x6C0F | DCSR: DMA control / status |

Sprite magnification byte: `(X << 2) | Y`, each 1 = x1, 2 = x2, 3 = x4
(`sprite_test.asm`).  At X x2 one sprite pixel is one mode-1 pixel.

## Timing (GX4000 photos)

- **Raster interrupt**: raised at the START of the programmed line; an ink
  written in the handler shows from the next line (`ink_test.asm`).
- **Split screen**: takes effect on the line AFTER the programmed one
  (`split_line_photo.asm`).
- **Many splits a frame + vertical soft scroll** (`src/hw/credits.inc`; exact
  on konCePCja and AceDL, not yet seen on a GX4000): the new strip starts at
  the split's address, showing raster (line + scroll) & 7 of it, so a strip can
  start at any line from one copy.  The scroll register written inside a line:
  AceDL uses it at once, konCePCja from the next line - write it in the border.
  Even a split on EVERY line works in both (`src/hw/twist.asm`): line, address and
  scroll rewritten each 64 NOPs, line and address before the display's end.
- **Soft scroll**: the strip uncovered at the left shows the last character
  the CRTC fetched before the display (not ink 0); "extend border" covers
  16 pixels; a scroll of 15 moves 15 pixels (`hscroll_test.asm`,
  `hscroll2_test.asm`).
- **A palette write** shows from the pixel it lands on, not from the next
  character (`z80_timing.asm`'s stepped edges).
- **DMA**: a LOAD + PAUSE 37 + INT step lasts 39 lines (`dma_step_photo.asm`).
  The sound DMA does **not** change the PSG register the CPU selected
  (`psg_latch_dma.asm`) - a keyboard read during DMA music is safe.
- **Z80 timing**: counted on a GX4000, 200 scan lines of each instruction
  kind gave 708, 255, 220, 304, 193, 193, 375, 193, 375, 173 - the
  documented CPC timings to within one (`z80_count.asm`).

- **R2 (the sync's place in a line) changed on the fly makes an OSSC lose the
  picture** (seen on hardware): one line is 60 or 68 characters from sync to
  sync.  To move the picture sideways without that: write R0 = 63 + n behind the
  line's sync, in the next line R0 = 63 and R2 = 46 - n (`hs_mv`,
  `src/hw/bobs.asm`); from sync to sync it stays 64.  Checked in konCePCja by
  the characters at which the writes fall, and on hardware: the OSSC keeps the
  picture.

## Input

PSG register 14 through the PPI (`psg_latch_dma.asm`), rows 0-9, active low.  A
GX4000 has no keyboard: pad 1 is row 9, pad 2 row 6 (bit 0 up, 1 down,
2 left, 3 right, 4 fire 2, 5 fire 1).

## Emulators

- **konCePCja, the fork asic79/konCePCja** (`tools/build_konCePCja.sh`; upstream
  since 6.10.0 has most of its fixes): the reference - every fact above holds on it.  Unpatched 6.6.0 differs:
  the split one line early, the soft-scroll strip ink 0, a palette write
  per character, a DMA pause one line long, the DMA moving the PSG
  selection.  Driven headless from Python: `tools/emuharness/kcrun.py`.
- **AceDL**: a good second opinion; its raster interrupt comes ~46 us late
  and its soft scroll of 15 moves 14 pixels.  Headless with
  `SDL_VIDEODRIVER=dummy` and `-enable_webapi` (`tools/emuharness/acerun.py`).
- **Samples on several PSG channels**: a speaker gets A + B or C + B, so a
  level table that trades volume between channels is fine on paper and noise
  in the mix (B's weight 0.85 instead of 1: 25 -> 8 dB, computed; heard as
  such in konCePCja's output).  Let each channel carry the whole signal.
- **MAME** (`tools/build_mame.sh`): logic regressions only - several Plus
  details differ from the hardware (it reports one interrupt cause at a
  time; reads through the upper ROM window can return screen RAM).
- **The PicoGX** (a GX4000 save device): needs time between commands -
  it loads its file at power-on and writes the SD card at a stop; never
  issue a command straight after another.
