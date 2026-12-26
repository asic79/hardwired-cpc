# glz_v.inc - variables of the glenz vectors

RAM addresses shared by glenz.asm (the frame), glzcalc.asm (corners and faces) and glzdraw.asm (drawing), which are assembled apart. No code. Many later parts include it too, for the frame number `G_T` and the interrupt stacks. Background: [Glenz vectors](../WRITEUP.md#glenz-vectors). See also [spl_v.inc](spl_v.inc.md), whose variables stay in use beside these.

## Memory

| Symbol | Address | Size | What |
|---|---|---|---|
| `G_XY` | 0x9700 | 52 | the 26 corners: x (pixels from the box's left), y (cells + 16) |
| `G_EV` | 0x9740 | 72 | a byte for each edge: the pen's bits, the outline flag, the direction |
| `G_V` | 0x9790 | | the variables below |
| `G_N` | + 0 | 2 | the picture's time: frames from the object's start |
| `G_SEG` | + 2 | 2 | the record of the shape it turns into |
| `G_LEFT` | + 4 | 1 | frames left of that |
| `G_R` | + 5 | 2 | how far away the last shape still is, 0x4000 = all of it |
| `G_VEL` | + 7 | 2 | the speed of that change (the spring) |
| `G_DIRTY` | + 10 | 1 | set by the interrupt: its return address may be in the edge marks |
| `G_T` | + 16 | 2 | the frame, counted through the whole demo after the intro |
| `G_CNT` | + 18 | 1 | frames since this title came on; negative before the first |
| `G_TN` | + 19 | 1 | titles to come, and the blank screen after them |
| `G_PREV` | + 20 | 2 | the time of the picture before |
| `G_ISP` | + 22 | 2 | SP when the interrupt came |
| `G_TSTK` | 0x9E00 | | where SP is between two columns |
| `G_XSTK` | 0x9E40 | | the stack of the raster interrupts |
| `G_ISTK` | 0x9F80 | | the stack of the frame interrupt |

All three stacks grow downwards from these addresses.

## Traps

- While glzdraw.asm fills, SP is in the marks at 0x4000-0x7FFF. The ASIC page covers that range, so an interrupt that pushed there with the page in would write into the sprites. The interrupt therefore changes to `G_XSTK` first; the frame interrupt goes on with `G_ISTK`, so that raster interrupts can come while the music is made.
- `G_XY` lies where the B-splines had `S_REC`, and `G_V` ends just below `S_V`. Do not let it grow over 0x97BF.
