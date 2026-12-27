# Hardwired on the Amstrad Plus: how it was done

"Hardwired" (Crionics & The Silents, December 1991) is an eleven-minute Amiga
demo.  This is the story of its port to the Amstrad 6128 Plus and the GX4000
with 128 KB: one cartridge image of 1.5 MB, a 4 MHz Z80, no blitter, no
copper.  It goes through the machine, the foundations, the music and then every
part in the order of the demo: what the original does, why that is hard here,
what was tried, and what worked.

Contents: [the two machines](#1-the-two-machines) -
[method](#2-method) - [foundations](#3-foundations) - [music](#4-music) -
[the parts](#5-the-parts) - [recurring techniques](#6-recurring-techniques) -
[testing](#7-testing) - [traps](#8-traps-worth-knowing) -
[what differs from the original](#9-what-differs-from-the-original)

## 1. The two machines

| | Amiga 500 | Amstrad Plus |
|---|---|---|
| CPU | 68000, 7 MHz, 16/32 bit | Z80, 4 MHz, 8 bit |
| Drawing help | blitter (copies, lines, fills) | none |
| Per-line changes | copper | one programmable raster interrupt, one split-screen line, soft scroll |
| Picture memory | up to 6 bitplanes, any layout | 16 KB a screen, packed pixels, interleaved lines |
| Colours | 32 of 4096 | mode 0: 160 pixels, 16 of 4096; mode 1: 320 pixels, 4 of 4096 |
| Sprites | 8, 16 wide, 3 colours | 16, 16 x 16, 15 colours of their own, magnified x1, x2, x4 |
| Sound | 4 channels of 8-bit samples by DMA | the AY sound chip: 3 square waves; the ASIC's DMA writes its registers |
| Storage | two disks | the cartridge: any 16 KB page can be mapped at once |

**The budget.**  CPC timing is counted in NOPs, 1 microsecond each.  A frame is
312 lines of 64 NOPs: 19,968.  The music takes 3,000 to 5,000 of them, more
while it unpacks.  A picture that is new every second frame (25 Hz) therefore
has about 27,000 to 30,000 NOPs, and that number decides nearly everything
below.

The Plus gives back a little of what the Amiga has: a split screen whose start
address can be rewritten on *every* line, sprites that cost nothing once
loaded, 4096 colours, and sound that plays by itself from a list.

## 2. Method

1. **Take the original apart.**  The Amiga demo runs in an emulator driven from
   Python (`tools/amiga/puae.py`).  Frames are read from the emulator's frame
   buffer, never from a video: an early attempt with a 60 Hz capture had missing
   frames and compression noise, and was thrown away.  Memory is read too, so
   many effects are ported from their *rules* (points, angles, tables of
   motion) and not from their pictures.
2. **Write an exact model.**  For most parts a Python program (`tools/hw*.py`)
   holds a model of what the Z80 code has to show, to the pixel, and writes the
   data for the assembler.
3. **Write the Z80 code**, and run it as assembled against the model in a Z80
   emulator, counting its time.
4. **Compare in two CPC emulators**, screenshot by screenshot, then test on
   the real machine.

One rule decided how large each effect is: calculate live, squeeze the code,
avoid large tables, and *then* set the effect's size to what the machine can
do.  Where detail and speed competed, solid and coarser won over sharp and
slower.

## 3. Foundations

### The cartridge
An `.xpr` image holds 96 pages of 16 KB: three blocks of 32.  The CPU boots
from page 0 of the block that is mapped, so the kernel is stored three times
(pages 0, 32, 64) and is there whichever block is selected
(`tools/mkxpr.py`).  All 96 pages are used.  Near the end no page was free, so
the last parts live in *holes*: the unused ends of other parts' pages.  The
converters pack into a list of holes, and the image builder refuses to write
over anything.

### Memory
Three screens can exist at 0x0000, 0x4000 and 0xC000.  The one at 0x0000 lies
*under* the kernel's ROM: writes reach the RAM, reads see the ROM.  That is
free space with one rule attached - never read it back while the ROM is in.
The second 64 KB is banked in at 0x4000 and holds unpacked music, prepared
pictures, or code.

### A frame
A frame starts at line 223, just below the picture.  First inks and screen
address, then the sound, then whatever the part does.  The order matters: the
sound DMA runs on by itself, so if the code that hands it the next list starts
late by a varying amount, that is heard as scratching.  This was a real bug,
and one of the tests now measures the raster line on which the music starts.

### Parts as overlays
The kernel's page was full after the credits.  Every later part is an overlay:
a program copied from its page into RAM, with the kernel's addresses imported.
Hand-overs between parts are black for a frame or two, which hides the clearing
of the screens.

### Packing
Three packers, because one speed does not fit all:

- `zxpack`, in the style of ZX0: best ratio, about 36 NOPs a byte.
- A byte code for "what changes in this picture", per part.
- A phrase dictionary (doors, intro sound): worse ratio, 16 NOPs a byte.

More than once packing had to be *removed*, because reading unpacked data
straight from the cartridge was the only way to be on time.

## 4. Music

**Problem.**  The original is a four-channel sample module of 64 rows a
pattern.  The AY has three square-wave voices and no samples.

**Playing.**  The Plus ASIC can write the AY's registers from lists in memory.
Every frame the player builds three lists for the coming 312 lines
(`src/hw/music.inc`).  The middle channel plays the drums as samples: a volume
a line, 15.6 kHz, 4 bits.  The bass is a plain square wave of the chip.  The
melody has a changing pulse width, as on a SID: the list switches that channel's
volume on and off, line by line.

**Following the module.**  A first remix, arranged to fit the demo's
length, was wrong.  The demo's own order table was found in its memory, and the
port now follows it pattern for pattern, with one deliberate exception.  The
material to start from had 44 of the 63 patterns; the other 19 are rebuilt note
by note from converted ones (`tools/hwmod.py`).

**Drums.**  Three attempts:

1. Whole drum tracks at half rate: small, and dull.
2. One sample at a time, with the AY's noise for hi-hats: hats stuttered, and a
   false snare appeared on the beat.
3. What is used: everything that sounds between one hit and the next (kick
   plus hat, snare plus the ringing of the last cymbal) is *one* clip at the
   full rate, stored once and used wherever that step returns.

**The intro's sound** is one long sample on all three channels.  Volumes traded between the three channels give finer
steps on paper.  In a real mix, where left is A + B and right is C + B with
unknown weights, they give noise.  So each channel carries the whole signal, and
the centre level follows the loudness slowly, because the chip's steps are only
fine at low volumes.

**Size.**  Each 156-byte drum frame is put together from pieces stored once
anywhere in the cartridge.  Patterns are unpacked a little a frame into a RAM
bank while the previous one plays.  In the heaviest parts even that is too much,
so the patterns are unpacked ahead of time, during quieter stretches.

## 5. The parts

### Cinematic intro
*The original:* full-screen stills, fades, a fly that walks over an eye.
*Here:* mode 0 with the original's own 16 colours of each scene and no
dithering, because dithering looked noisy.  Only bytes that change are sent, and
they are sent ahead of time into three screens taken in turns; fades are ink
changes.  The planner in `tools/hwshow.py` knows what every frame costs and
spreads the work.  Large stills are unpacked ahead into the second 64 KB.  The
alert's text is sprites, so it can be sharp over a coarse picture.  The fly
walks at 25 Hz, everything else at 50.
The intro's sound is the original's, stored as runs of 4-bit differences in a
dictionary of 256.

### Credits
*The original:* large names float up and down independently, at 50 Hz.
*Here:* each line of text is a strip in screen memory, drawn once.  A raster
interrupt places it with the split screen, and the vertical soft scroll gives
it the exact line; up to six strips a frame.  Nothing is redrawn to move.

### Zooming logos
*The original:* huge logos slide and zoom.
*Here:* slides use the hardware scroll: every frame, every pixel.  Zooms cannot
use it, since most lines change.  They are drawn with every line doubled and a
new picture every 2 to 6 frames.  The work lists for the zooms are written into
RAM *during the slides*, when the CPU is idle.

### Shade bobs
*The original:* every pixel under a moving disc gets one shade brighter, about
nine discs a frame.
*Here:* the read, look up, write cycle for each byte is unrolled for every
position of the disc.  A disc costs 1,750 to 1,950 NOPs, so 4 to 5 fit in a
frame.  Mode 0 has 16 levels for the original's 32, so half the discs give
nearly the same picture.  All discs with every other line each measured closer
on average, but looked striped.

### Bouncing B-splines
Twelve edges of a cube and a curve inside, drawn as lines, live.  A line is a
chain of small pieces of code: each sets a pixel, steps down with an address bit
it already knows, and adds to the error.  25 Hz while two frames are enough, 17
Hz while the cube is large.  Pixels are only ever set, never cleared one by one:
the code keeps a list of what it wrote.

### Glenz vectors
*The original:* a transparent solid of 48 faces that wobbles between shapes, at
50 Hz.
*Here:* everything is live, down to the springs that change one shape into the
next.  Products use quarter squares (a*b from two table look-ups), slopes and
front/back tests use logarithms.  Filling is by XOR: each edge leaves a mark in
the column of bytes, and one pass down the column turns marks into areas, two
lines at a time, popping the marks from the stack.  About 43,000 NOPs a picture,
17 pictures a second, in step with the original's time.

### Elastic vector spline
Only three points a frame are stored.  The closed curve through them (24
points by forward differences), its shadow and the triangle are live, and only
bytes at the old and new edges are written.  The original's shape crosses the
white rules above and below the field.  Here those rules exist once, and
redrawing them while they were shown flickered - so the shape was made smaller
to stay between them.

### Bubbles
*The original:* 121 points in a swirl, balls of many sizes.
*Here:* 120.  The nearest 16 are hardware sprites at 50 Hz, the far ones are
drawn.  This part took the most rounds:

- Sprites and drawn balls must show the *same moment*, or balls vanish for an
  instant as they change from one kind to the other.
- An uneven pace is seen as jitter even if the average is right.  Fewer points
  at a steady rate looked better than more at a varying one.
- Small balls drawn at 25 Hz moved 3 pixels at a time and looked nervous on a
  real screen.  The interrupt now moves the shown ones halfway in the frame
  between.  *Halfway from the last picture*, never a guess ahead: guesses made
  slow balls go back and forth.

### Raytraced toilet
A film of 36 pictures at the original's three frames each, 86 x 70.  Packed it
was a page smaller, and too slow: up to 73,000 NOPs a picture, with 38,000
available.  Unpacked differences, copied straight from the cartridge, take
25,200 at most.

### Twist scroller
*First version:* drawn, 17 to 25 Hz, two pages of data.
*Now:* nothing is drawn.  Everything a line can show follows from its angle and
the row of the letters, and only 386 different lines exist.  They are in RAM
once, and for each of the 200 lines the split-screen registers get the address
of the right one: a loop of exactly 64 NOPs a line.  50 Hz, and most of it is
waiting.
The price: a line comes whole from one address, so nothing can be *behind* the
ribbon.  The statue became 16 hardware sprites in front of it.  To keep the
ribbon visible the statue shows every other pixel, and in every other frame the
sprites move one pixel into their own gaps.  The eye joins the two into a half
transparent picture.

### Dot torus
*The original:* 2,820 dots a frame from two sums of sines; its last five frames
stay on in bitplanes.
*Here:* 704 new dots a picture, and the last four pictures stay, each in its own
bit of a mode 0 pixel.  Old ones get darker by changing inks alone.  2,816 dots
are on the screen, and the caption says so.

### The cube that sprays the logo
A cube with holes, lit, hollow: a hole shows the wall behind it.  Every line is
drawn once across all faces, then the holes are cut with masks popped from a
list.  One dot leaves the cube every frame and flies to its place in the logo.
Near the cube dots are sprites, since drawing over the cube would damage it.
An early version began the dots above the cube; it took a test on the real
machine to see it.

### Motion-blur vectors
*The original:* thick wireframes, the last five pictures added.
*Here:* two pictures, one in each bit of a mode 1 pixel.  A picture is drawn into
two screens at once by one line routine, 18 to 20 NOPs a pixel for both.  Some
objects have fewer lines, and all are smaller: 61 to 86 % - exactly what 27,300
NOPs a picture allow.

### Stars
Three fields: sideways, a turning camera with a box around it, and a flight.
All of the original's stars are there.  The heavy second field is calculated
while the light first one is on, in the 8,000 NOPs its frames leave.  A star
costs 110 NOPs.

### Chequered valley, balls, dot ball, hand
The valley rises without being redrawn: a split line goes up by one a frame.
Thirty-two balls share 16 sprites; a tool works out who should share with whom,
so that partners stay close together for as long as possible.
The dot ball has all 179 dots of the original, turned, squashed on the floor
and blended into a cube live.  Eight magnified sprites show it while the next
picture is drawn into the other eight - a double buffer made of sprites.
The hand is 16 sprites.  The valley it wipes goes in small cells, each timed
from the original.

### Vector ice
Letters seen through thirteen layers of glass.  Marks at the edges of 24 shapes
in each layer are summed down the columns, so a pixel's shade is the number of
layers it lies under.  A picture is 13 frames of work.  So it is calculated once,
live, on the first turn, recorded in RAM as a stream of changes, and replayed at
up to 50 Hz.

### Glass cubes
Two buffers, and only what lies *between the old and the new edges* is painted.
A new shape takes 3 to 6 frames when the cube is large; its *place* changes at 50
Hz by hardware scrolling, in a screen that wraps round like a ring.
A shape that stays for several frames while the jelly goes on made the top edge
jump by up to 3 pixels.  The fix gives the cube two places in each frame, one
for its top and one for its bottom: the split falls where only upright edges are,
and leaves out or repeats a few lines there.

### Light cubes
A big cube, a small one that circles it and throws shadows, and a moving light.
490 shapes, drawn live, between old and new edges.  Lighting is mostly ink
changes.  The light is one sprite at 50 Hz.  Where it is partly behind a cube, a
second sprite shows only the rest of it, cut along the cube's edges as *we* draw
them.

### Space journey
A ship of 33 corners flies through six still pictures.  Two buffers and a clean
copy: where the ship leaves, the clean picture's bytes come back.  Man, light and
door edges are sprites.

**The doors** needed four versions:

1. The panel moved in blocks of 8 pixels while its edge, a sprite, moved 1: it
   stuck out behind the edge.
2. Smaller blocks, only those that change: the edge was right, but the panel's
   picture trembled against it.
3. The final idea: buffer 0 only ever holds the picture moved by 4q pixels,
   buffer 1 by 4q + 2.  Each buffer moves by whole bytes, so *what has to be
   written is the same in every step*: the bytes that differ from their
   neighbour.  That set is turned into ready-made code, 38 KB of it.  A step takes
   at most 25,600 NOPs, and the picture moves 2 pixels every 2 frames.
4. Unpacking 38 KB in the 68 frames before the doors open was too slow, hence
   the phrase packer - and a piece is loaded earlier, while the ship is small.

### Big logo
A logo of 256 x 250 rises a line every four frames, in a ring of 256 lines.  The
ship then flies *over* it, using the same drawing code.  Mode 1 has four inks.
An early version changed one to blue while the ship was there, and the logo's
edges turned blue with it.  Now one ink is the ship's alone, the light grey is
shared, and no ink ever changes.

### End credits
Each text comes apart line by line into the next.  It is the twist scroller's
loop again: 112 lines, each with an address and a scroll of its own.  The original
ends on black; this version leaves THE END on the screen, in the letters of its
title, fades the music after 12 seconds and stops.

## 6. Recurring techniques

- **Move the window, not the picture.**  Split screen, soft scroll and start
  address did the work in the credits, slides, valley, twister, cubes, logo and
  end credits.
- **Draw the difference.**  Between old and new edges, between a byte and its
  neighbour, between two pictures.
- **Code as data.**  Unrolled discs, line cells, the doors: when the work is the
  same every time, generate the instructions for it.
- **Products without multiplying.**  Quarter squares, ab = f(a+b) - f(a-b), when
  they must be exact; logarithms when they need not be.
- **Spend idle time early.**  Lists during slides, star fields during simpler
  ones, music patterns ahead of heavy parts.
- **Bits of a pixel as time.**  Trails by giving each older picture its own bit
  and darkening it with inks.
- **Sprites for what must be smooth,** the screen for what may be coarse.  But
  then both must show the same moment.
- **A steady pace beats a high one.**

## 7. Testing

- **Z80 tests** (`tools/test_hw*_z80.py`, `tools/hw*.py check`): the assembled
  code runs in a Z80 emulator, is compared with the model, and its time is
  counted.  That emulator does not know the CPC's rounding of every instruction
  to whole NOPs, so final timings come from a CPC emulator.
- **Screenshots** in two emulators, konCePCja and AceDL, compared with the model
  to the pixel; the test knows which frames the beam cuts in two.
- **Timing** (`tools/emuharness/hw_frame.py`): lost frames in 455 windows, the
  line on which the music starts, and an overrun test that makes frames too long
  on purpose, more and more, to prove that a part survives that.
- **Sound:** a model of the ASIC's DMA runs the lists and compares every line.
- **At most two emulators at once**: a third made everything slower on the
  4-core laptop used (`tools/emuharness/slots.py`).
- **Real hardware** last, and it still found things no emulator showed: a video
  scaler that lost sync, jitter that looked harmless in screenshots.

## 8. Traps worth knowing

- **A video scaler loses the picture when register 2 (sync position) changes
  on the fly**: one line gets a different length.  Lengthen a line by n through
  R0 behind its sync, then set R2 so that sync to sync stays 64.
- **Sprite memory holds anything at power-on.**  So does RAM.  Clear both.
- **Popping data with interrupts on**: the interrupt pushes over it.  Keep room
  below, or mend the list afterwards.
- **LDIR to clear a screen under a ROM** reads the ROM.
- **A split takes effect on the line after its own.**
- **Write the soft scroll in the border**: emulators disagree on when it counts
  inside a line.
- **Never replace a display list** before the raster interrupt is through
  with it.
- **An interrupt may interrupt itself.**  It should look where SP was, not at a
  flag that is set a few instructions too late.
- **Never disable interrupts while a split may be due.**
- **Saved emulator states contain old code.**  After a rebuild, make them again.

More hardware facts are in [CPC-PLUS-NOTES.md](CPC-PLUS-NOTES.md).

## 9. What differs from the original

| Part | Amiga | Here |
|---|---|---|
| Colours in the intro | 16 of 4096 | the same, half the pixels across |
| Zooms | 50 Hz | about 17 Hz, lines doubled |
| Shade bobs | 32 levels, 9 discs a frame | 16 levels, 4-5 |
| Glenz | 50 Hz | 17 Hz, 2 x 2 pixels |
| Elastic spline | 50 Hz | 12 to 15 Hz, smaller |
| Toilet | - | half the lines |
| Twister | behind and in front | behind the statue only |
| Torus | 2,820 dots a frame | 704 new + 2,112 as a trail, 80 % size |
| Spray cube | 1,335 holes | 255 |
| Motion blur | 5 pictures | 2, smaller, simpler shapes |
| Cubes and ship | 50 Hz shapes | 5 to 25 shapes a second, places at 50 Hz |
| Music | 4 sample channels | 2 tone voices and 4-bit drums |

## Credits

The original demo, its graphics and its music are the work of Crionics & The
Silents.  Code: The Spy, Deftronic, Murphy, Saxs, Guzzler.  Graphics: Mikael
Balle, Sionic, Zycho.  Music: Jesper Kyd.
