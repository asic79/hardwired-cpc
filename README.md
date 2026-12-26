# An Amiga demo on the Amstrad Plus: code and method

All the code and tools of a port of "Hardwired" (Crionics & The Silents, Amiga,
1991) to the Amstrad 6128 Plus and the GX4000 with 128 KB: eleven minutes of
demo on a 4 MHz Z80, from one cartridge of 1.5 MB.  Published for learning.

**Start with [docs/WRITEUP.md](docs/WRITEUP.md)**: each effect, why it is hard on
this machine, what was tried and what worked.  Numbers and addresses are in
[docs/DETAILS.md](docs/DETAILS.md), the hardware's behaviour in
[docs/CPC-PLUS-NOTES.md](docs/CPC-PLUS-NOTES.md),
a page for every assembly source in [docs/asm/](docs/asm/README.md).

## This does not build the demo

The graphics, the music and everything else taken from the original belong to
their authors and are **not here**.  `data/` is empty but for
[a list of what is missing](data/README.md), so `build_hw.sh` stops at its first
converter.  The sources are complete otherwise.

What does run without the data:

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    tools/build_sjasmplus.sh                 # the assembler, from source (or SJASMPLUS=<path>)
    ./check.sh                               # the LZ packer against its Z80 decoder, every tool compiles
    tools/build_emutest.sh sprite_test       # -> build/sprite_test.cpr: a cart that asks the hardware a question

## Where to look

| Question | File |
|---|---|
| Samples and tones on the AY through the ASIC's DMA | `src/hw/music.inc`, `tools/hwmusic.py` |
| A split screen on every line, 50 Hz | `src/hw/twist.asm`, `src/hw/end.asm` |
| Text at any height without redrawing | `src/hw/credits.inc` |
| Transparent filled polygons | `src/hw/glzcalc.asm`, `src/hw/glzdraw.asm` |
| Polygons drawn as differences | `src/hw/cubedraw.inc` (glass cubes, light cubes, ship, logo) |
| Fast lines | `src/hw/splbank.asm`, `tools/hwblur.py` |
| Sprites and drawn balls in step | `src/hw/bubbles.asm`, `src/hw/bub_r.asm` |
| Sprites as a double buffer | `src/hw/dots.asm` |
| Code made by a program | `tools/hwdoors.py`, `tools/hwbobs.py` |
| An LZ packer and its Z80 decoder | `tools/zxpack.py`, `src/unzxp.inc` |
| A Z80 test against an exact model | `tools/test_hwship_z80.py`, `tools/hwglenz.py` |
| Emulators without a window, from Python | `tools/emuharness/` |
| Taking an Amiga demo apart | `tools/amiga/` |

Every tool is listed in [docs/TOOLS-INDEX.md](docs/TOOLS-INDEX.md).
`tools/amiga/research/` holds scripts written for single questions, as they were:
they expect recordings that are not here.

## Licence

MIT (see [LICENSE](LICENSE)), for the code, tools and documents here.  It does not
cover the original demo, its graphics or its music: they belong to their authors.

## Credits

Amstrad Plus version: ASiC, 2026.

Original demo - code: The Spy, Deftronic, Murphy, Saxs, Guzzler; graphics: Mikael
Balle, Sionic, Zycho; music: Jesper Kyd.  The assembler is
[sjasmplus](https://github.com/z00m128/sjasmplus), the emulators
[konCePCja](https://github.com/ikari-pl/konCePCja) and AceDL.
