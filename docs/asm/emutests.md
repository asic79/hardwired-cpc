# The hardware test carts (tools/emutests/)

Small programs that ask a GX4000 or 6128 Plus one question each. A photo of the screen, or a look into the memory of an emulator, is the answer. Build one with

    tools/build_emutest.sh sprite_test       # -> build/sprite_test.cpr

Each cart is one 16 KB page at 0x0000. All of them set up the CRTC themselves (50 Hz, 25 rows of 80 bytes), and all that use the ASIC send it the 17 unlock bytes and put its registers at 0x4000 (value 0xB8 to port 0x7Fxx). The facts that came out are in [CPC-PLUS-NOTES.md](../CPC-PLUS-NOTES.md). "No answer recorded" below means that neither that file nor the source gives one.

| Cart | Question | How to read it |
|---|---|---|
| `asic_ack_test.asm` | what the acknowledge does to the interrupt status | memory |
| `dma_step_photo.asm` | lines in one step of a DMA list | photo |
| `dma_timing_test.asm` | the same, through a PSG register | memory |
| `hscroll_test.asm`, `hscroll2_test.asm` | what the horizontal soft scroll shows at the left | photo |
| `ink_test.asm`, `ink_delay_test.asm`, `scroll_ink_test.asm` | where an ink change becomes visible | photo |
| `mode_latch_test.asm` | where a mode change becomes visible | photo |
| `poweron_ram.asm` | what is in the RAM at power-on | photo |
| `psg_latch_dma.asm` | whether the sound DMA disturbs a keyboard read | photo |
| `speed_test.asm` | CPU speed over 40 frames | memory |
| `split_line_photo.asm`, `split2_test.asm` | on which line a split starts; two splits a frame | photo |
| `sprite_test.asm` | sprite units and magnification | photo |
| `wp_test.asm` | an emulator's watchpoints | debugger |
| `z80_count.asm`, `z80_timing.asm` | instruction times | photo |

## asic_ack_test.asm

**Question:** what does DCSR (0x6C0F) hold when an interrupt handler starts, and who clears the DMA interrupt's bit?

**Set-up:** a raster interrupt at line 100, and a DMA list of a single word, INT + STOP. The handler's first action is to log DCSR; then, if one of the bits 4-6 is set, it writes them back to clear them. Three phases, each about 23 frames of waiting: raster interrupts only; one DMA interrupt with IVR (0x6805) bit 0 = 1; one DMA interrupt with IVR bit 0 = 0.

**Read:** nothing useful on the screen. Memory from 0x8000: a count, then one byte an entry. The bytes 0xA1, 0xA2, 0xA3 mark the start of a phase, the others are DCSR values.

**Meaning:** bit 7 stands for a raster interrupt (`dma_step_photo.asm` relies on it). In phase 2 the DMA interrupt's own bit should be there for the handler. In phase 3 it shows whether the acknowledge has already cleared it.

**Answer:** with IVR bit 0 = 0 the acknowledge clears DMA interrupts. The logged values themselves are not recorded.

## dma_step_photo.asm

**Question:** how many lines does one step LOAD, PAUSE 37, INT of a DMA list last?

**Set-up:** the first line of every character row is white: a ruler of 8 lines. The rest is pen 3. A raster interrupt at line 10 makes pen 3 blue and starts channel 0 on four such steps. Every DMA interrupt changes pen 3 between blue and red.

**Look at:** the height of the coloured bands, counted with the ruler.

**Meaning:** 37 lines: only the pause counts. 38: the LOAD has a line of its own. 39: the INT too.

**Answer:** 39 lines on a GX4000. (The file's header expects 37 or 38.)

## dma_timing_test.asm

**Question:** the timing of LOAD and PAUSE, read back through the sound chip.

**Set-up:** channel 0 runs 64 steps LOAD R0 (values 1, 5, 9, .. ), PAUSE 37, then STOP, once. In every frame a raster interrupt at line 50 reads PSG register 0 back through the PPI and writes it to 0x8000 + n.

**Read:** memory from 0x8000; n is at 0x80FF. The screen is not used.

**Meaning:** the values depend only on the DMA's timing. If a machine or an emulator needs a line more or less for a step, the row of values differs, and after more frames by more. The log is meant for comparing two machines or emulators.

**Notes:** 0x80FF is also the last place of the log, so read it before 255 frames have passed. No list of values is recorded.

## hscroll_test.asm

**Question:** what appears at the left when the picture is moved by the horizontal soft scroll, and what does "extend border" (bit 7 of 0x6804) cover?

**Set-up:** in every line byte 0 is green, bytes 1-78 blue, byte 79 white; ink 0 is black, the border magenta. Raster interrupts give bands: scroll 0 (lines 0-49), 4 (50-99), 8 (100-149), 15 (150-169), 8 with extended border (170-199).

**Look at:** the strip left of the green byte in each band, and where the green begins.

**Meaning:** a black strip would be ink 0; magenta the border; blue or another colour of the picture means that the screen's own bytes are shown there.

**Answer:** not ink 0: the strip shows the last character that the CRTC fetched before the display. The extended border covers 16 pixels. A scroll of 15 moves the picture 15 pixels.

## hscroll2_test.asm

**Question:** is the strip really the character fetched just before the display?

**Set-up:** as `hscroll_test.asm`, but bytes 46 and 47 of every row are white. The CRTC counts on through the border: the 64th character of a line, just before the next line's display, is byte 126 from the row's start, which is byte 46 of the row below. The bands are: scroll 0 (lines 0-39), 14 (40-79), 15 (80-119), 8 (120-159), 4 (160-199). The second half of the file's header still describes the first test's bands; `steps` has the real ones.

**Look at:** the colour of the strip at the left edge.

**Meaning:** white: it is that character. Black: ink 0. Magenta: border.

**Answer:** white, the last character fetched before the display.

## ink_test.asm

**Question:** in which line does an ink change made by a raster interrupt's handler become visible?

**Set-up:** the first line of each character row is white (the ruler), the others are blue and green stripes of one byte each. The interrupt at line 100 changes pen 3 from blue to red at once, the one at line 180 changes it back. There is no soft scroll; the header's sentence about 0x6804 belongs to `scroll_ink_test.asm`.

**Look at:** the first line in which the blue stripes are red, and whether the change happens inside a line.

**Meaning:** the row's white line 96 and the seven lines behind it tell the line number. A change in the middle of a line shows how far the handler has got by then.

**Answer:** the interrupt is raised at the start of the programmed line, and an ink written in the handler shows from the next line.

## ink_delay_test.asm

**Question:** the same as `ink_test.asm`, with the write put a good part of a line later.

**Set-up:** as there, but before the write at line 100 the handler waits in a `djnz` loop (B = 11, about 44 us by the source). The change back at line 180 has no wait.

**Look at:** the line and the place in it where blue turns red, next to a photo of `ink_test.asm`.

**Meaning:** `ink_test.asm` alone cannot tell where in the line the write falls if it falls in the border. The known delay moves it on; the place where red begins then dates the write.

**Answer:** none of its own recorded. The notes say that a palette write shows from the pixel it lands on.

## scroll_ink_test.asm

**Question:** does an ink change in the middle of the picture look the same with the soft scroll on?

**Set-up:** the stripes of `ink_test.asm` with 0x6804 = 0x34: vertical scroll 3, horizontal scroll 4, border not extended. One interrupt at line 100 changes pen 3 to red.

**Look at:** the frame of the change: where red begins. The handler returns without `ei`, so there is only one change after a start, and all later frames are red throughout. An emulator that can stop at a frame is needed; a photo shows only the scrolled stripes.

**Meaning:** compare with `ink_test.asm`: a different place would mean that the scroll delays inks or pixels.

**Answer:** none recorded.

## mode_latch_test.asm

**Question:** does a new screen mode count at once, or from the next line on?

**Set-up:** the screen is full of 0xFF: blue in mode 1 (pen 3), red in mode 0 (pen 15). An interrupt at line 100 writes mode 0 part of the way along the line, one at line 180 writes mode 1.

**Look at:** line 100 and the first red line.

**Meaning:** line 100 blue throughout and red from line 101 on: the mode is taken over at the line's sync. Line 100 turning red on its way: it counts at once.

**Answer:** none recorded.

## poweron_ram.asm

**Question:** what does the RAM hold at power-on?

**Set-up:** the program runs from the ROM and classifies each page of 256 bytes before anything is written to it: 0x4000-0xFFFF and the extra banks 4-7. The first two pages are done without RAM, in registers; then they hold results and stack. Switch the machine off and on before the test.

**Look at:** 14 rows of 32 squares, a page each, in the order of their addresses: rows 1-6 the base RAM, rows 7-14 the banks. Blue: all 0x00. White: all 0xFF. Green: only 0x00 and 0xFF, mixed. Red: other values. The four rows below show 8 raw bytes each as bits (white 1, blue 0, red between bytes), from 0x8000, 0xC000, 0x4000 and bank 4.

**Meaning:** anything but blue is RAM that a program must not take for zero.

**Answer:** the RAM is not zero: scattered set bits. Built with `TESTSTRIPE` defined, page 0x90 is striped first and must give one green square (row 3, column 16).

## psg_latch_dma.asm

**Question:** does a DMA write to the sound chip change the register that the CPU has selected? If so, a keyboard read could go wrong while music plays.

**Set-up:** channel 0 loads PSG register 8 in every line, 320 times a frame, restarted by a raster interrupt at line 1. The CPU reads keyboard row 0 (register 14) all the time. With no key pressed the result must be 0xFF. Do not touch keys or pads.

**Look at:** the colour. Green: no bad read so far. Red: there was one, and a white bar at the top gets 4 pixels longer with each.

**Meaning:** red would mean that the DMA's LOAD moved the selection between the CPU's select and its read.

**Answer:** it does not: a keyboard read during DMA music is safe.

## speed_test.asm

**Question:** how many turns of a loop of known length fit into 40 frames?

**Set-up:** interrupts off. The loop reads and writes a byte, counts DE and looks at the sync bit of the PPI: 14 us a turn, 12 us more at each frame's end. It starts and ends at the sync's rising edge.

**Read:** memory: 0x9000 = DE, 0x9002 = 0x5A when it is done. Nothing is shown.

**Meaning:** (40 x 19,968 - 40 x 12) / 14 = 57,017 is right for a frame of 312 lines of 64 us and the documented instruction times. More: the CPU is too fast for the frame. Less: too slow.

**Answer:** only this expected value is given.

## split2_test.asm

**Question:** can the split screen be used twice in a frame, if a raster interrupt sets it again?

**Set-up:** three blocks of one colour: 0xC000 blue, 0x4000 green, 0x8000 red. The split is at line 50, to 0x4000. An interrupt at line 60 sets it to line 100 and 0x8000; one at line 180 sets the first split again.

**Look at:** the bands from the top.

**Meaning:** blue, green, red (rows 0-49, 50-99, 100-199): the second split works. Only blue and green: the new line or address did not count in the same frame.

**Answer:** the header names three bands as the result expected on a GX4000. The demo's credits and later parts work with many splits a frame. For the exact line see `split_line_photo.asm`.

## split_line_photo.asm

**Question:** does the split take effect on the programmed line or on the one after it?

**Set-up:** no interrupts. The first line of every character row is white, the other seven are blue. The split is at line 96, which is a white line, and leads to an all red block.

**Look at:** the edge between blue and red.

**Meaning:** red directly under blue: the split is on line 96 itself. A thin white line between them: one line later.

**Answer:** on the line after the programmed one.

## sprite_test.asm

**Question:** in which units are sprite positions, and what do the two fields of the magnification byte mean?

**Set-up:** a pattern of 16 x 16 pixels (red hollow square, green diagonal, one white pixel at x 2, y 13) in four sprites: (100, 50) with 0x05, (200, 50) with 0x0A, (100, 120) with 0x0D, (300, 120) with 0x07. The screen is black, the border blue.

**Look at:** the places and the proportions of the four squares.

**Meaning:** the byte is (x << 2) | y with 1, 2, 3 = x1, x2, x4. Then the four are x1/y1, x2/y2, x4/y1 and x1/y4. The white pixel shows that the pattern is not mirrored.

**Answer:** as above. X counts mode 2 pixels (640 across), Y lines; at x2 a sprite pixel is as wide as a mode 1 pixel.

## wp_test.asm

**Question:** not one for the hardware: do write watchpoints in the emulator konCePCja work for every kind of store?

**Set-up:** in an endless loop six instructions write to `W` (0x9000), one kind each: 8-bit store, 16-bit store with `W` as low byte, the same with `W` as high byte, `push`, `ldir` across `W`, indexed store. The case number is written to `M` (0x9100) before each. Between them 256 other bytes are written elsewhere.

**Read:** set a write watchpoint on `W` in the debugger and let it run.

**Meaning:** at every stop the new value must be in memory and PC past the store; `M` tells the case. A case that never stops, or stops elsewhere, is a fault of the emulator.

## z80_count.asm

**Question:** are the CPC's documented instruction times right on a GX4000? Ten kinds of instruction are counted.

**Set-up:** from a `halt`, a raster interrupt at line 50 starts a loop: the instruction 8 times, then 10 us of counting and looking at a flag. The interrupt at line 250 sets the flag. That is 200 lines, 12,800 us. `mk_z80_count.py` writes this source.

**Look at:** ten rows of 16 squares: the counts in binary, highest bit left, white = 1.

**Meaning:** a count of 12,800 / (8 x time + 10) confirms the documented time.

| Row | Instruction | us | Expected | GX4000 |
|---|---|---|---|---|
| 0 | `nop` | 1 | 711 | 708 |
| 1 | `ld l,(ix+0)` | 5 | 256 | 255 |
| 2 | `ex (sp),hl` | 6 | 220 | 220 |
| 3 | `out (c),c` | 4 | 304 | 304 |
| 4 | `push bc` + `pop bc` | 7 | 193 | 193 |
| 5 | `exx` + `ldi` + `exx` | 7 | 193 | 193 |
| 6 | `inc (hl)` | 3 | 376 | 375 |
| 7 | `res 0,(ix+0)` | 7 | 193 | 193 |
| 8 | `add hl,hl` | 3 | 376 | 375 |
| 9 | `call` + `ret` | 8 | 172 | 173 |

## z80_timing.asm

**Question:** the same ten times, made visible as widths; and where on a line does a palette write show?

**Set-up:** ten bands, 20 lines apart, one for each instruction kind. In a band pen 0 is changed between red and green for about 17 lines; between two changes lie the `out` (4 us) and the instruction 6 times. Every other character is grey (pen 1) and does not change: a ruler of 1 us. `mk_z80_timing.py` writes this source.

**Look at:** the length of the red and green pieces in characters, and how their edges move from line to line.

**Meaning:** a period (red and green) lasts 2 x (4 + 6 x time) + 4 us; the header lists all ten, from 24 us (`nop`) to 108 us (`call` + `ret`). A period that is not a divisor of the line's 64 us moves the edges from line to line, so a wrong time shows as another slope. Edges inside a character, not only at its start, show that a write counts at once.

**Answer:** a palette write shows from the pixel it lands on, not from the next character. The times agree with the documented ones (`z80_count.asm`).
