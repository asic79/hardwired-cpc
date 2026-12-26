# The assembly sources, file by file

One page per source: how it works, its memory, data formats, routines (in, out, changed), the hot loops with their cost, and what to know before changing it.

Where to begin: [main.asm](main.asm.md) (the frame and how a part takes over), then [bobs.asm](bobs.asm.md) (the raster interrupt all later parts use) and [cubedraw.inc](cubedraw.inc.md) (shapes drawn as differences).

Costs are in NOPs, 1 NOP = 1 us = 4 T-states.  Figures given as counted come from adding up the instructions, not from a measurement.  `tools/check_asmdocs.py` checks that every source has its page and every called routine is in it.

## The kernel, page 0

| Source | What it is |
|---|---|
| [main.asm](main.asm.md) | the kernel: start, interrupt, frame, paging |
| [music.inc](music.inc.md) | the soundtrack: three sound-DMA lists a frame |
| [show.inc](show.inc.md) | the picture stream of the intro |
| [intro.inc](intro.inc.md) | the cinematic intro's sound |
| [unpack.inc](unpack.inc.md) | unpacking a little every frame |
| [credits.inc](credits.inc.md) | the credits: strips placed by raster interrupts |

## Shared

| Source | What it is |
|---|---|
| [plus.inc](plus.inc.md) | the CPC Plus / GX4000 constants |
| [plus_lib.inc](plus_lib.inc.md) | ASIC unlock, paging writes, CRTC setup |
| [unzxp.inc](unzxp.inc.md) | the reference decoder for the LZ format |
| [cubedraw.inc](cubedraw.inc.md) | polygon shapes drawn as differences |
| [spl_v.inc](spl_v.inc.md) | variables of the B-splines and the parts after them |
| [glz_v.inc](glz_v.inc.md) | variables of the glenz vectors |

## The parts, in the demo's order

| Source | What it is |
|---|---|
| [zoom.asm](zoom.asm.md) | the zooming logos and the wire box |
| [bobs.asm](bobs.asm.md) | the shade bobs, and the raster interrupt of all later parts |
| [spl.asm](spl.asm.md) | the bouncing B-splines: script and frame interrupt |
| [splbank.asm](splbank.asm.md) | the B-splines' line drawing |
| [glenz.asm](glenz.asm.md) | the glenz vectors: titles, main loop, frame interrupt |
| [glzcalc.asm](glzcalc.asm.md) | the glenz vectors: corners, faces, edge pens |
| [glzdraw.asm](glzdraw.asm.md) | the glenz vectors: edges and fill |
| [elastic.asm](elastic.asm.md) | the elastic vector spline: main loop, interrupt, setup |
| [elaedge.inc](elaedge.inc.md) | the elastic spline: curve, edges, triangle |
| [elarows.inc](elarows.inc.md) | the elastic spline: drawing rows as differences |
| [bubbles.asm](bubbles.asm.md) | the bubbles: 16 sprites, the small balls, a text |
| [bub_r.asm](bub_r.asm.md) | the bubbles' code that runs from the cartridge |
| [toilet.asm](toilet.asm.md) | the raytraced toilet: a film from the cartridge |
| [twist.asm](twist.asm.md) | the twist scroller: a new screen address in every line |
| [torus.asm](torus.asm.md) | the dot torus: 704 new dots a picture, 2816 on the screen |
| [cube.asm](cube.asm.md) | the cube that sprays the logo |
| [blur.asm](blur.asm.md) | the motion-blur vectors |
| [stars.asm](stars.asm.md) | three star fields, and the valley rising |
| [stars3.inc](stars3.inc.md) | the inner loop of the third star field |
| [valley.asm](valley.asm.md) | the chequered valley and its 32 balls |
| [dots.asm](dots.asm.md) | the ball of dots over the valley |
| [hand.asm](hand.asm.md) | the hand that wipes the valley away |
| [ice.asm](ice.asm.md) | the vector ice: main program and frame work |
| [icecalc.inc](icecalc.inc.md) | one picture of the vector ice |
| [iceplane.inc](iceplane.inc.md) | the plane that flies in |
| [icerec.inc](icerec.inc.md) | the vector ice as a stream of changes |
| [cubes.asm](cubes.asm.md) | the green glass cubes |
| [light.asm](light.asm.md) | the light cubes |
| [ship.asm](ship.asm.md) | the title SPACE, the ship in front of five pictures, the doors |
| [ship_s.inc](ship_s.inc.md) | where the ship's drawing keeps its things |
| [ship_m.inc](ship_m.inc.md) | getting and drawing one shape, for ship.asm and logo.asm |
| [logo.asm](logo.asm.md) | the big logo rises, the ship flies over it |
| [logofill.inc](logofill.inc.md) | the mode 1 filling for the ship over the logo |
| [end.asm](end.asm.md) | the end credits, THE END, HARDWIRED |

## For the tests

| Source | What it is |
|---|---|
| [cubes_t.asm](cubes_t.asm.md) | test wrapper for the glass cubes' drawing |
| [light_t.asm](light_t.asm.md) | test wrapper for the light cubes' drawing |
| [ship_t.asm](ship_t.asm.md) | the ship's renderer alone, for a test |

## The hardware test carts

[emutests.md](emutests.md): the 18 small carts in `tools/emutests/`, what each asks the hardware and the answer.
