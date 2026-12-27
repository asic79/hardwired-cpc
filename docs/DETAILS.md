# Details, part by part

The working notes behind [WRITEUP.md](WRITEUP.md): numbers, addresses, the order things
were tried in.  Terse, and in the order of the demo.  "Frame" numbers are the
Amiga original's; t is that less 4303.  NOPs: microseconds, 19,968 a frame.
Tests in brackets are the names the tools print.

The cinematic intro: every 50 Hz frame of it (the fly's walk
at 25 Hz): `tools/amiga/intro_frames.py`
(lossless, = FS-UAE's screenshots) -> `tools/hwshow.py` -> `src/hw/show.inc`:
mode 0, the Amiga's own 16 colours, no dithering, three screens (one under the
kernel's ROM at 0x0000), changed bytes only; the alert's text is sprites, the logo screens are mode 1.  Its
sound = the Amiga's own (`tools/amiga/intro_audio.py`, `src/hw/intro.inc`,
2691 frames).  The soundtrack after it
(`src/hw/music.inc`) follows the module 1:1 (but for one pattern: `remix.txt`): `src/hw/remix.txt` = the demo's
own order table, the 19 patterns data/cpc lacks rebuilt note by note from the
converted ones (`tools/hwmod.py`), their drums single shots at the full rate, one a
step: all that sounds from one hit to the next is one clip, reused (half-rate mixes were dull; one sample at a time + PSG noise hats
stuttered and put a false snare on the beat, two hats in one tick = noise on
both voices).  The module's sample names mislead: 17 kick, 3 / 15 snares, 18 /
28 closed hats, 4 open hat.  Balance fitted to the Amiga recording.  Patterns are packed and unpack a frame's worth at a time into
RAM banks 0xC4 / 0xC5 (`src/hw/unpack.inc`); 0xC6 / 0xC7 are the credits'.  A frame starts at line 223: inks, sound
(~75 lines in the intro), then at most 12600 NOPs of picture bytes.

The credits: every 50 Hz frame and position of the original
(`tools/amiga/credits_frames.py` -> `tools/hwcred.py` -> `src/hw/credits.inc`):
mode 1, 256 lines, each line of text a strip placed by a raster interrupt with
the split screen + the vertical soft scroll, up to 6 a frame.  Not 1:1: 3 shades
instead of 7, and the gleam (it moves with the height) has 2-4 looks a line.

Pages: pictures 20 (1-12, 20-27), intro sound 7 (13-19), drums and patterns 30
(33-62), credits 3 (82-84), zoom logos, box and bobs 9 (85-93), B-splines
94, glenz vectors 95, kernel 3 (0, 32, 64); elastic spline 28 (behind it the bubbles' code), bubbles 29;
the toilet 4 (30, 31, 68, 69); twist scroller and dot torus 71; the cube 70; the motion blur 72, 73; the stars 74; the chequered valley with the hand 75; the ball of dots 76; the vector ice 77; the glass cubes 78; the light cubes 79, 80; SPACE and the ship's pictures 63, 65-67, 81; the big logo 62 (from 0x1000), 81; the end credits 78 (from 0x2B00)
and the ends of 69-78, 83, 93, 94, 28 (`tools/hwend.py`: HOLES); no free page, about 9 KB of holes left.
Repacked, the same pictures and sound: the intro's
big stills are packed and unpack ahead into banks 0xC4-0xC7 (27 -> 20 pages);
its sound is runs of 1-8 differences from a dictionary of 256 (13 -> 7).
Fixed with it: the first frame was torn (an interrupt from before the start).
What tools/zxpack.py would still give: stills about 35-40 % in column order
(use it for the later parts' stills, 25-30 frames each to unpack), the fly 27 %,
drums and intro sound about 40 % at a steady cost in CPU.
Music repacked, the same bytes to the sound DMA: a drum
frame is put together from pieces stored once (`tools/hwmusic.py`, at most 4; 1 from
the zooming logos to the glass cubes, TIGHT: they have no time to spare), and part of it fills holes: the three
kernel copies from 0x2500, pages 84 and 95 (HOLES, LISTS; `tools/mkxpr.py` checks).
34 -> 30 pages; 60-100 NOPs a frame less than before in those scenes.  In reserve: the toilet, the bubbles .. packed, ~58 KB at most.

The zooming logos (`tools/amiga/zoom_frames.py` -> `tools/hwzoom.py` ->
`src/hw/zoom.asm`): mode 1, 320x200 (the middle of the Amiga's 342x280), white
border while the picture is mostly white.  The slides are 1:1 at 50 Hz (hardware
scroll); the zooms have every line twice and a new picture every 2-6 frames, 3 on
average (solid and coarser rather than sharp and slower).
Only the runs of bytes that change are drawn (50 NOPs + 6 a byte, both lines);
their lists are written ahead, during the slides, into banks 0xC6, 0xC7, 0xC0
from a code of 53 % (zxpack: 80 %, and 3 times the CPU).  Splits would not help
there: 107-160 of 200 lines differ, hardly any is there again.
The kernel page is full: this part's code is an overlay, copied to 0x9000 from
its cart page (0x9000-0xBE00 is free after the intro); it gets the kernel's
addresses from `build/kern.inc`.  Do the same for the next parts.
The hand-over: the pens stay black until the first picture (lists are written
to the page then shown); the overlay's copy and its tables take two frames.

The wire box (`tools/amiga/bobs_frames.py` -> `data/bobs/bobs.xz` ->
`tools/hwzoom.py`, class Box): the zooms' drawing with other byte tables, in the
credits' 256 lines; 25 Hz, the last two pictures 3 and 4 frames; 14K of lists' code.
It starts at Amiga frame 6187, not 6178 (a dot by then: the zooms' last clearing
and the change to 256 lines come first).

The shade bobs (`tools/hwbobs.py` -> `src/hw/bobs.asm`, an overlay at 0x9C00
which the box's script copies): the positions are the original's own tables and
steps, exact for all four rounds; mode 0, 16 levels for its 32, half the discs
as whole ones (each disc on every other line is nearer on average, but striped);
unrolled code, 1750-1950 NOPs a disc, 4-5 a frame.  At most 3 % fewer discs than
the original at the end of a round.  The text in mode 1 below, the blue border
and the slide down are `b_int`'s: up to 5 raster interrupts a frame.  The kernel's
interrupt goes to 0x9C03 when C_ON is positive (negative: the credits').
Never clear with the stack while interrupts are on: 0x0000 and 0xC000 are under
ROMs, the return address cannot be read back.
Fixed after that: never `di` while a split / scroll interrupt may be due (b_rom:
a stray rule line for a frame), and leave 1000 NOPs when clearing in the slides
(a frame that ended late showed the slide two lines off).

The bouncing B-splines (`tools/amiga/spline_frames.py` -> `data/spline/spline.xz`
-> `tools/hwspline.py` -> `src/hw/spl.asm`, `splbank.asm`): full size, lines drawn live, 25 Hz while two frames are enough and
3 frames a picture (17 Hz) while the cube is large: 52 / 122 pictures; the
largest take 44900 NOPs, two frames leave about 31000.  Stored: 8 corners and
the curve's points a picture, the original's own numbers.  The edges are the
blitter's pixels; the curve has fewer points (at most .75 pixel off); where
edges and curve cross the pixel is the curve's colour; for 18 frames the lowest
corner is a line higher.  The cube starts 13 frames late (the code is unpacked
first), its fade-in with it.
The music runs in the frame's interrupt there (IM 2: the lower ROM is out while
drawing); the drawing code is in bank 0xC6, the notes of what to erase at
0x9800-0xB690.  After the script's end the field stays empty, IM 2 stays on.

The glenz vectors (`tools/amiga/glenz_data.py` -> `data/glenz` ->
`tools/hwglenz.py` -> `src/hw/glenz.asm`, `glzcalc.asm`, `glzdraw.asm`): the
titles frame for frame (48 is 2 lines higher), the object live, nothing recorded:
the original's springs, turns, 26 corners, 48 faces, 72 edges, in 8-bit maths
(products by quarter squares, slopes and front / back by logarithms).  Mode 0, cells
of 2 x 2 lines, about 130 of the Amiga's 160 pixels across; a picture is 43000 NOPs
in the middle, 2.97 frames on average (17 Hz; the original: 50), in step with the
original's time.  Corners and edge marks (bank 0xC7, 0xC6) are made while the
picture before waits for its frame; the fill (POP, XOR down the column) writes both
lines straight to the hidden screen.  One cart page (9.5K).
SP is in the marks (0x4000-0x7FFF) while filling: the interrupt must change SP
before it lets the ASIC page in (its pushes went to the sprites: a frame lost a
picture).  `build_hw.sh TESTS=` hid a failed assembly: the test carts were old
ones for a while (from the sound's repacking on); it stops now.

The elastic vector spline (`tools/amiga/elastic_data.py` -> `data/elastic` ->
`tools/hwelastic.py` -> `src/hw/elastic.asm`, `elaedge.inc`, `elarows.inc`), page 28:
stored are only the moves of the original's three points (6 bytes a frame) and the
text; live the closed cubic through them (24 points, 12 when it is small), its left
and right edge, the shade, the triangle.  The curve in rows of two lines (the zooms'
rule: solid and coarser rather than sharp and slower), the triangle in every line.
The original's first two seconds go over both white rules; here the curve is made
smaller and stays between them (`fit` in the tool): rules and the
lines beyond them are there once, and redrawn while shown they flickered.
About 47000 NOPs a picture with the triangle, 58000 before it: 3.4 and 4.1 frames a
picture (the original: 50 Hz), in step with its time.  Only bytes at old and new
edges are written.  Lines 208-215, which it crosses at its end, are drawn in the
frame's interrupt as the picture changes.
0x4000's unseen parts (0x280-0x7FF of every 0x800) are free RAM: its notes.
Popping data with interrupts on: they push TWO words there (AF too), so four slots
are kept (`e_sav`); the harness must write junk of that size to find such faults.

The bubbles (`tools/amiga/bubbles_data.py` -> `data/bubbles` -> `tools/hwbubbles.py` ->
`src/hw/bubbles.asm`), page 29 the tables: the original's own rule and 120 of its 121
points, rounded to 4 (x, y) and 8 (z) so that a frame's low bits pick a table's page;
products by logarithms.  The 16 nearest are hardware sprites, 50 Hz: exact every second
frame, halfway in between for the other, all in the frame's interrupt.  The far ones
(5, 3, 1 pixels) are drawn, a picture in two frames, and stay off the text's lines while
a text is on.  They have 50 Hz too: drawn halfway from the picture before, in a picture's
second frame the interrupt puts them in their place on the screen that is shown (`bub_r.asm`,
in the tables' page; ~1900 NOPs); a guess ahead made slow ones go back and forth.  First only
the dots had this: the 3 and 5 pixel balls jumped 3 pixels at 25 Hz ("jittery").
Sprites and small balls must be of the SAME moment and change hands without a gap: a picture
is begun only after the interrupt with u_mid (V.PH = 0), for the next frame, and a far sprite
that ends goes on halfway to where its point is then, noted for the small balls' next picture (um_st).  Before ("shimmering") the small
ones were 1-2 frames ahead and 13 balls a second were missing for a moment.  Only
the nearest 13 of the 15 groups of points are drawn (GROUPS): with more a picture took three
frames in the dense stretches, and an uneven pace is seen as jitter.  The rules hide balls: up to 6 sprites are switched on after line 3 and off
before 217 (line 216 has none).
All this takes nearly every NOP (a picture that misses its frame takes 4, not 2; [hwframe] counts them: 5 of 258, 3 before): each size
has its own copy code for a new sprite picture (`copies()`), and a picture not ready at the frame interrupt has until line 3: the interrupt's long part waits
for it (V.LATE; the screen's address is read in line 7).  Only while line 3 is still to come: else nobody begins that part and a frame's music is lost.
A frame too full for u_spr shows what is complete (U_MID) and makes the missed step up at once (V.MISS).
How many are far ones depends on what the interrupt last made: when it has no time they
can be more than their list holds, which then ran into the dots' and lost its end (a crash
in `hw_frame.py`'s overrun test only; a normal run fills 20 of 42).  Every list made
while drawing needs its limit in the code; `hwbubbles.py check` tests this one full.
Sprite memory holds ANYTHING at power-on: AceDL shows it, konCePCja starts with zeros.
A part that writes only its pictures' own pixels must clear the 4 KB first.
The frame interrupt starts the music FIRST, then does what takes a varying time: the
sound DMA runs on by itself, a late start is heard as scratches
(`hw_frame.py` measures the line now).  And it may interrupt itself at any
place: it looks where SP was, not at a flag that is off a few instructions too early
(that froze it).
A display list (E_BUF) may only be replaced when the raster interrupt is through with it.

The raytraced toilet (`tools/amiga/toilet_data.py` -> `data/toilet` -> `tools/hwtoilet.py`
-> `src/hw/toilet.asm`), 4 pages: a turn of 36 pictures, mode 0, 86 x 70, every line twice,
three frames each as the original.  Stored as differences from the picture two before and
NOT packed, written straight from the cart page: packed it was 42 KB (3 pages) but up to 73000
NOPs a picture; packed with long matches only, 41800 and it slipped (three frames leave
~38000); now 25200 at most.  LDIR over 0xC000 reads the ROM, not the screen: fill with LD (HL).
Clearing the screens by PUSH with interrupts on needs the ROMs out (return addresses there).

The twist scroller (`tools/amiga/twist_data.py` -> `data/twist` -> `tools/hwtwist.py` ->
`src/hw/twist.asm`), 1 page, 50 Hz, nothing is drawn.  All a line shows follows from its phase and the letters' row: 386
different lines, each in RAM once, their black ends shared.  In every line the split screen
registers get the next line's address and the soft scroll its raster: a loop of 64 NOPs a line,
200 lines, from the raster interrupt at line 1.  The scroll is written in the border.
The statue: a line comes whole from one address, so it cannot be behind; it is the 16 hardware
sprites, pixels 2 x 4, and those are always in FRONT: the twister goes behind it (all in the centre; it hides about half of the letters, 70 % of the plain
ribbon).  So that the twister is seen all the way: only every other pixel of it, and the
sprites move a pixel to the right in every other frame, into their own gaps: half transparent; each pixel blinks at 25 Hz, the inks are brighter for it.
It fades in 59 frames earlier than the original's, before the ribbons.
The field takes 2/3 of a frame.  What may take longer than the rest (the music's unpacking, the
captions) runs outside the interrupt and catches up, so it never delays the music; `hw_frame.py`
measures how far it falls behind.  Patterns are unpacked
ahead here (`hwmusic.py`: tight()): two in each bank and 0xC6, none while the captions change;
with one in each bank the captions came up to a second late.  A nested frame interrupt must put the view of 0x4000 back
(R_CUR), or what it interrupted reads the ASIC's registers.
The version before (drawn over the statue, 16.7 / 25 Hz, 2 pages) was replaced.
The original pushes a caption out downwards in 8 frames; written letter by letter that left text
nobody could read, the Amiga's dot number among it: here its rows are wiped,
one after the other, and nothing is written (`hwtwist.py`: leave()).  The same in the shade bobs,
the B-splines and the elastic (`hwbobs.py`: leave()); [hwcaps] watches all nine captions.
Not yet seen on a GX4000: 200 splits a frame.

The dot torus (`tools/hwtorus.py` -> `src/hw/torus.asm`), no page of its own (the last 4 KB of
the twist scroller's), 25 Hz.  The original turns nothing: dot i of frame n is at (x(n + i),
y(2n + i)), two curves of two sines each, and its last five frames stay on in bitplanes.  Here
the curves are made when the part starts (1179 bytes of numbers, 14 KB of RAM), 80 % of the
size; 704 new dots a picture and the last four pictures stay on, one bitplane of mode 0 each,
darker by inks alone: 2816 dots, the original's 2820 of one frame (live, fewer dots, a trail; 80 %; 25 Hz; the caption tells our number, 704 X 4 (2816)).
The original's last ~160 frames change its curves while they are used; ours stay a torus.

The cube that sprays the logo (`tools/hwcube.py` -> `src/hw/cube.asm`), page 70, full size, 25 Hz, 255
holes (every fifth of the original's), a dot a frame at 50 Hz, all live.  The
corners of its 45 poses are data; the edges' steps (354) and the holes' places are worked out in the pause
before.  Every line is drawn once across all faces, the holes are AND with the masks POPped from a list
(an interrupt's push over the list is mended at its end, c_out), three screens.  A frame's interrupt takes
8800 NOPs (music 5000, dots 3400, sprites 400), a picture 20600, up to 23400 where the holes are most and no dot flies: nothing else fits.
The dots are drawn in the strip (lines 8-103) only; before that, from the cube's face on, each is one of the 16 sprites, 1 pixel (a test on the
real machine: they came from a point above the cube).  After 16 frames a dot's sprite is a younger one's: a few miss their last 1-5 frames below the strip.  So
the music's two 8.8 KB patterns, played from 10412 on, are unpacked before 10028, behind the small ones in
banks 0xC4 / 0xC5 (`hwmusic.py`: early(); a job's bank byte says where in the bank, in 2K).
Tests: [hwcube] the model against the Amiga, [hwcubez] the code in the z80 module, [hwcubed] screenshots.
Sprites hide what is behind them in the background's colour too: switch them off (magnify 0).

The motion-blur vectors (Amiga 15310-16660: logo, box, ship, star, fan, cylinder; the last five pictures
added, 50 Hz): thin lines in mode 1, the last two pictures, 25 Hz.
 box 12 and ship 32 lines as they are, 90 % of the size; star 16 lines (two edges a
spike + the cross), fan 17 (9 spokes), both 90 %; cylinder 24 (8 sides, straight), 80 %.
The original's code: records at $C793D4 (34 bytes: frames, object, its last angles, next object, its first
angles, first angles, steps a frame), objects (points, then lines; 8000 ends each) box $C794A4 8 points 12
lines, ship $C798A0 19 / 32, star $C79508 22 / 40, fan $C79630 26 / 45, cylinder $C79784 20 / 40.  Turned
round x, y, z (sine table $C52F9A), x * 800 / (800 - z) / 4, centre (164, 110) of our picture.  A cycle is 251
frames: 50 of a morph (dot by dot, drawn beforehand), 200 of the object from Amiga frame 15360 + 251 n on.
Simpler shapes (star 16 lines, fan 17, cylinder 24).
`tools/hwblur.py` -> `src/hw/blur.asm`, pages 72 and 73, 677 pictures at 25 Hz, none late.  Three screens; picture p
goes into screens p (pixel bit 0) and p + 1 (bit 1) at once: one line routine a pair of screens, 18-20 NOPs a pixel for both.
Its corners are stored for every second picture (8.5 KB), the lines are worked out live.  What is wiped (words, a row
at a time, from a list in page 73) goes with PUSH; an interrupt in between leaves 8 bytes below SP: that row's left
end is wiped again if the event pointer moved.  Sizes are what 27,300 NOPs a picture allow (two frames less the music): box
77 %, ship 73 %, star 86 %, fan 78 %, cylinder 61 % of the original's - less than the 90 / 80 % planned, whose estimate left
out the setup of lines and most of the wiping.  Morphs: 224 dots (1335), straight, live.
A split's address counts from the line AFTER its own.  LDIR to clear a screen under the ROM reads the ROM.
Tests: [hwblur] the model against the Amiga's numbers, [hwblurz] every picture in the z80 module (`time`: the NOPs), [hwblurd] screenshots.

The stars (Amiga 16665-17535: 50 stars go sideways; the camera turns, they are in a box; a white flash, 177 others).
`tools/hwstars.py` -> `src/hw/stars.asm`, `stars3.inc`, page 74 (14.7 KB), 563 pictures, none late: A 50 Hz (t 12386-12662), B 25 Hz
(12663-12807), C 25 Hz (12814-13230), all of the original's stars, all live.  B's star places (turned, in perspective)
are reckoned while A is on, in what its frames leave (~8000 NOPs each), into bank 6: 150 bytes a picture; drawing one then takes
17,000 NOPs, 20,200 at most.  Only the box's edges are stored (2.6 KB: cut to the screen, hidden ones left out).
C: 110 NOPs a star (the near ones have their own table of squares: with products "x 4" they moved in steps of 4 pixels), code in RAM; a star writes a whole byte, so the ROMs may stay.  Its fade (a step darker every 32 lines,
a line higher a frame) is raster interrupts, the inks written in the blank.  A star is 0.9 (A, B) and 1.3 (C) pixels off the
original's on average.  A begins 14 frames after the original's: clearing the screens, unpacking.
The original: $C6C1D4 / $C6BD48; the third field's move: 5, 60 a frame, from the 100th on slower by 1/2 a frame, y down to -2.
While there are rules the empty strips show screen 1's first rows: nothing may be drawn there then (B's first picture is on screen 0).
A new part must take over all four: wf_pg, wf_nc, wf_wc and the exit w_out + 1.
sjasmplus: a non-local label in a macro cuts off its local ones (they become 0, no error): MODULE + include instead.
Tests: [hwstars] the model against the original's formulas, [hwstarsz] every picture in the z80 module (`time`: the NOPs), [hwstarsd] screenshots.

The chequered valley (Amiga 17535-20340), so far: it rises, 32 metal balls bounce about.  `tools/hwvalley.py` -> `src/hw/valley.asm`,
page 75 (11.5 KB).  The picture: mode 1, 4 inks, its front edge and pillars dithered, 108 lines at 0x4580, 3.0 KB; it rises by a
screen split that goes up a line a frame + the vertical soft scroll (`stars.asm`: x_val), nothing is redrawn; `stars.asm` puts its rows there in
what C's pictures leave.  The balls: 50 Hz, moved live (additions; 398 bounces from the original's memory), all on the 16 sprites, one to five
a sprite: who shares one is reckoned by the tool (balls that stay together longest; 98 % within 2 pixels), a new picture is made in RAM
and copied after line 255.  8 steps ahead, never fewer than 3 in konCePCja.

The ball of dots (Amiga 18446-19743): `tools/hwdots.py` -> `src/hw/dots.asm`, page 76.  All 179 dots of the original, turned, squashed on
the floor, blended into the cube live; 25 pictures a second (12 in the change, 0.9 s), moved at 50 Hz.  8 sprites at magnification 13 show it, the
other 8 are drawn on: the ASIC stays mapped, so no RAM bank may be registered in S_CFG meanwhile (bank_in would put it away each frame).
Tables of the sums by quarter squares read through IX: 13 NOPs a product.  About 25000 NOPs a picture, 26800 on the floor, 42400 in the change; 27000 is what two
frames leave (13 pictures were late at 27200: [hwframe] allows 3).
Tests: [hwdotsz] every frame's picture and the program with a clock, [hwdotsd] screenshots;  [hwstarsz] also the valley's rows, [hwvalleyz] every step in the z80 module, [hwstarsd] / [hwvalleyd] screenshots.

The hand with the sponge (Amiga 19746-20262): `tools/hwhand.py` -> `src/hw/hand.asm`, in the valley's page (14.3 KB in all).  One still picture on all
16 sprites, 14 inks: the hand at half, the arm at a quarter of the original's detail; the original's way, 50 Hz.  The valley goes in cells of 4 x 2
pixels (54 x 80), each at the time measured in the recording (`data/valley/hand.xz`); the program looks through the table again and again,
a cell goes 8 frames late at most.  Ends all black, sprites off.  Tests: [hwhandz] every frame in the z80 module, [hwhandd] screenshots.

The vector ice (Amiga 20280-21880): `tools/hwice.py` -> `src/hw/ice.asm` + `iceplane.inc`, `icecalc.inc`, `icerec.inc`, page 77 (14.1 KB).
The plane flies in at 50 Hz (mode 1; 1.1 KB of corners, the edges live, only the bytes that change; the last pictures, over 62 lines, in parts of 36
lines a frame: the frame's work must end within the frame or the music misses one).  The letters: 46 points turned, 24 shapes marked and summed
live, 13 layers of glass, mode 0, 104 x 112; a picture is about 13 frames' work, kept as a stream of its changes (57 KB: banks C6, C7, the upper halves
of C4, C5, 0x6000-7FFF) and replayed at up to 50 Hz.  The first turn shows a picture every 12.6 frames (the original: 10), the second catches up by Amiga frame
20997.  The rise's 11 pictures are in the cart (4.3 KB, `data/ice/rise.bin`, the recorder's own output; [hwicez] compares).
Each part's way out of the frame interrupt (`w_out`) must be its own before the RAM of the last part is cleared.
Tests: [hwicez] all pictures, the plane, the player in the z80 module; [hwice] screenshots.

The glass cubes (Amiga 21964-23011): `tools/hwcubes.py` -> `src/hw/cubes.asm` + `cubedraw.inc`, page 78 (10.9 KB).  The corners are fitted to the
recording (`data/ice/cubes.xz`); the faces are drawn live, mode 0, 2 x 2 pixels, two buffers: for each run of lines with the same order of edges the
buffer's old edges become the new ones, only what lies between is painted.  A shape takes 2 frames (small cube), 3-6 (big one): the tool gives each its
time from a cost formula ([hwcubez] checks it against the counted NOPs).  The cube's place changes at 50 Hz: 32 characters a row (R1 = 32; the next part
must set 40 again), a buffer is a ring as high as the screen, turned by the start address and the vertical soft scroll.  Pen 0 is the border too: the
blue floor reaches the picture's edges as on the Amiga; the greens change with it in the same line (the Amiga's 12 lines lower); the ice's field as well.
A shape stays for 3-6 frames while the jelly goes on, its top face one way and its bottom another; moved by the middle of both, the top's edges jumped 3.2
pixels at each new shape ("jittery").  So the big cube has two places a frame, top and bottom (1.5 pixels): an ASIC split between them, where
only the upright edges are, leaves out lines or shows some again (`moves()`; the table in page 77, read by RAM code; its scroll is written by ck_3).  The corners
are smoothed in time (`tools/amiga/cubes_smooth.py`), and a corner is rounded as in the shape before (`steady()`).
Tests: [hwcubez] every shape in the z80 module; [hwcubes] screenshots, the border with them.

The light cubes (Amiga 23055-25035): `tools/hwlight.py` -> `src/hw/light.asm` + `cubedraw.inc` (LIGHT), pages 79, 80.  Corners and the ball's way are
fitted to the recording (`data/light/light.xz`, `tools/amiga/light_data.py`).  490 shapes drawn live, mode 0, 2 x 2 pixels, about 14 a second; the edges
come from the cart as bands (a run of lines, its edges in order), unpacked a record at a time; the faces' colours change with the light, with every new shape.
The ball is 1 sprite at 50 Hz.  Where it is partly behind a cube (hwlight.py BEHIND) sprite 4 shows the rest of it, 13 rows a frame from the path's data
(l_cut), cut along the cubes as we draw them.  The scene drifts up to 27 pixels where a cube, or the ball beside the small one (LEFT), would leave the window.
The ball keeps its true place but for the last 22 pixels at the window's sides (moved inwards it came out of the small cube's face).
A part's way out (`w_out + 1`) may be set only when its RAM code is there: the raster interrupts leave there too.
The narrow pictures (light cubes, logo) are centred with R2 = 42; the way there and back is `hs_mv` (bobs.asm), never R2 alone: an OSSC (video scaler)
lost the picture at each of the four changes (CPC-PLUS-NOTES.md).  The cart starts with 3 seconds of black for it (main.asm).
Tests: [hwlightz] every shape and record in the z80 module; [hwlight] screenshots.

SPACE, hangar, planet, castle, machine, doors (Amiga 25050-28600): `tools/hwship.py` -> `src/hw/ship.asm` + `ship_s.inc`, `cubedraw.inc` (LIGHT, SHIP), pages
63, 65-67, 81.  Pictures: mode 0, 160 x 256, 16 colours (`data/ship/pics.xz`), a second palette below a line in hangar and castle.  Lines 0-199 in two
buffers + clean in bank 7, lines 200-255 by the split screen from the RAM under the kernel's ROM, where the drawing code is too.  The ship: the
original's 33 corners and faces (`data/ship/ship.xz`), 324 shapes drawn live over the picture, 2 x 2 pixels, 12-16 a second, 5-7 where it is huge.
The man: 2 sets of 8 sprites.  Fades are made live, a frame ahead.  The doors: both edges on 16 sprites at 50 Hz, what is behind them moves
2 pixels every 2 frames (first the panel stuck out behind the edge, then its picture jittered against it): `tools/hwdoors.py` makes the code,
a buffer always holds the picture moved by 4 q (or 4 q + 2) pixels, so only bytes that differ from their neighbour are written; at most 25.6k NOPs a step, 26-27k
are there until frame 24026 (the music unpacks its patterns), 30k then.  38 KB of code: buffer 1's in bank 7 and at 0xA200, buffer 0's in banks 6 and 5; packed as
phrases (`phrases`, 16 NOPs a byte; zxpack's 36 were too slow for the 68 frames there are) in the holes of 12 pages (`hwship.HOLES`); buffer 0's first piece
comes during the machine's flight, once the ship is small.  Lost for it: five shades, single pixels in the rings at the lower left; the doors are shown 9 frames later than the original's; the light is one pen.
Traps: the kernel's up_start / up_step belong to the music (it starts jobs all the time): a part that unpacks meanwhile needs its own (s_bg).  The music's
pieces fill banks C4, C5 from 0x4000 on, up to 0x5FE6 at frames 23660-24300.  No RAM bank may be registered (S_CFG) while the program has the ASIC
mapped.  The kernel's interrupt sets mode 1 every frame.
Tests: [hwshipz] every shape, record, the program with its banks, the doors in the z80 module; [hwship] screenshots, every pixel.

The big logo with the ship (Amiga 28603-30930): `tools/hwlogo.py` -> `src/hw/logo.asm` + `ship_m.inc`, with ship.asm's code in RAM; `data/logo/logo.xz`
(`tools/amiga/logo_data.py`).  256 x 250 in mode 1 as it rises (a line every 4 frames, a ring of 256 lines, soft scroll), as it stands and while the
ship is in front of it (200 shapes): ink 1 is the ship's blue alone, ink 2 the light grey of both, the logo has 3 greys, and no ink changes (the logo's edges turned blue with the ship); its other
colours two inks in a pattern; `logofill.inc` replaces the filling of ship.asm's code in RAM.  bobs.asm's bi_fr clears the soft scroll in every frame: who scrolls sets it again (O_FIN).
Tests: [hwlogoz] the whole program with its banks in the z80 module; [hwlogo] screenshots, every pixel.

The end credits (Amiga 30951-33936): `tools/hwend.py` -> `src/hw/end.asm`, `data/end/end.xz` (`tools/amiga/end_data.py`).  17 texts: 1-bit letters cut out of one
pattern; 16 pictures of 160 pixels in mode 0 over the text in mode 1; two pages in turns.  A text comes apart into the next one: 112 lines with their own
split address and soft scroll (twist.asm's loop), 20 frames.  THE END; HARDWIRED is the intro's picture out of its pages (hwshow.py again():
build/show_hw.json).  After it, where the original stays black, THE END in the
letters of the intro's title (hwend.py final(), mode 1) comes and stays; the music goes on for 12 seconds, fades (e_end), and the machine halts.  It must not loop: the order's
first pattern would be in the other bank (hwmusic.py plan(), the byte after the 0xFF).
Tests: [hwendz] ways, tables, texts in the z80 module; [hwend] screenshots, every pixel.
