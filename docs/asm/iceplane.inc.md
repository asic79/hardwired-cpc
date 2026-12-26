# iceplane.inc - the plane that flies in

At the start of the vector ice a flat blue plane flies in and becomes the field of the letters. It is a polygon with 3-5 corners in mode 1, pen 1, new in every frame. This file calculates its outline live and writes only the bytes that differ from the last picture. [ice.asm](ice.asm.md) calls it once a frame; the corners come from [hwice.py](../../tools/hwice.py). See [Vector ice](../WRITEUP.md#vector-ice).

## How it works

1. **Corners.** The data has the corners of every frame. Records of frames that are already over are skipped. The last record is for frame `ICE_TF`, when the field is full.
2. **Edges to lines** (`i_qedg`). The plane is convex and its corners go one way round. So all edges that go up are on one side and all that go down on the other (`ICE_QUP`, `ICE_QDN`); no sorting is needed. Each edge is stepped line by line in x x 64. This scale is chosen so that the high byte is the byte column (4 mode 1 pixels a byte) and bits 7 and 6 of the low byte are the pixel in it: no shifts in the loop.
3. **Two sets.** The lines are kept for this picture and the last one. The sets change places every time (`I_QN`).
4. **Differences** (`i_qdrw`). In most lines both pictures have the plane and overlap. Then the middle is right already. Only the two ends change: a longer side gets full bytes, a shorter one empty bytes, and the end byte itself comes from a mask table. All other lines take a general path (`iq_gen`): the old bytes to 0, then the new ones.
5. **Parts.** The frame's work must end within the frame, or the music misses one. A picture of more than `I_QALL` = 62 lines takes one frame for its edges; its lines are then drawn in parts of `I_QPRT` = 36 a frame.

The screen is never read: it lies under the cart page. Every byte that is written is complete, which is why the masks are whole bytes with 0 as the other pixels.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `I_QC` = 0x9580 | 3 a corner | x low, x high, y; the first corner again behind the last |
| `I_OUTL` = 0x6000 | 2 x 4 pages | for each line: left column, left pixel, right column, right pixel, a page each. The second set is 4 pages on |
| `I_QP`, `I_QT` | 2, 2 | next record, and the frame it is for |
| `I_QN` | 1 | the newer set: 0 or 4 |
| `I_QY` | 4 | first and last line of the new picture, then of the old one (255, 0: none) |
| `I_QL`, `I_QE` | 1, 1 | lines still to draw: from, the end (0: nothing left) |
| `I_QIX` | 1 | keeps IXL in `i_qedg` |
| `i_qml`, `i_qmr` | a page each | bits 7, 6 = a pixel -> the byte of a left end, of a right end |

The variables are in the RAM page of `ice.asm`.

## Data formats

`i_qdat`, for each frame: a byte with the number of corners in bits 0-2 and bit 8 of the corners' x in bits 3, 4 ..; then x low, y for each corner.

A line that a picture does not have is stored as left column 80, right column 79 (`i_qsen`).

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `i_plane` | `G_T`, the standard RAM at 0x4000 | all | One frame's work: the rest of the last picture, or the next picture |
| `i_qedg` | IX = a corner, the next one behind it | the edge's lines in the new set, `I_QY` widened; IX kept | One edge. Level edges are skipped |
| `i_qdrw` | both sets | all | Finds the range of lines, fills in the missing ones, draws up to 62 |
| `i_qprt` | `I_QL`, `I_QE` | all | The next 36 lines of a large picture |
| `i_qsen` | H = page of a set, E and D = its first and last line, C and B = the range wanted (B: behind the last) | A, D, L; BC, E, H kept | Marks the lines outside as "none" |
| `iq_s2` | HL = first line, B = lines | HL behind them | Writes 80 and 79 |
| `i_qbig` | HL = address, A = the byte, B = 8 or more | B - 1 bytes written, B = 1; AF', flags | Jumps into 80 unrolled copies. The caller's `djnz` loop writes the last byte |

## The line loop

At `iq_l`, for each line: H walks through the pages of both sets, L = the line. D, E = the new left and right column, B, C = the old ones; B', C' = the new masks; DE' = the screen address of the line. IXL = the end of this part.

| Case | Test | What is written |
|---|---|---|
| general | the new one has fewer than two bytes, or the two do not overlap | `iq_gen` |
| left end moved left | old > new | mask, then full bytes up to the old column |
| left end moved right | old < new | empty bytes from the old column on, then the mask |
| left column the same | | the mask alone |
| right end | | the same, mirrored |

In `iq_gen` the edges can cross at a corner, with the right end left of the left end. Then one pixel is drawn, and the right column in the set is corrected, so that the next picture finds what is really on the screen.

## Inner loop

The stepping of an edge. HL = x x 64, DE = the step, C = the line, B = the page of the columns, IXH = lines left.

```
iq_a:   ld    a,h
        ld    (bc),a
        inc   b
        ld    a,l
        ld    (bc),a
        dec   b
        inc   c
        add   hl,de
        dec   ixh
        jp    nz,iq_a
```

It stores the column (3 NOPs), goes to the page of the pixels (1), stores the low byte (3), goes back and to the next line (2), adds the step (3) and loops (5): 17 NOPs a line.

`i_qbig` takes 4 NOPs a byte (`ld (hl),a`, `inc hl`); a `djnz` loop with the same two instructions takes 8.

## Self-modifying code

None. `i_qbig` enters its unrolled code through an address on the stack.

## Traps

- `I_OUTL` must be aligned to 0x800 (`assert`): sets and pages are changed with `xor 4`, `xor 6` and `xor 7` on H.
- The 80 copies in `i_qbig` are 160 bytes and `iq_be` must stay in the same page: only the low byte is calculated.
- The screen's rows do not begin at 0: line 0 is at 848 in its 2 KB block, and the address wraps from 0x7FF to 0 (`iq_n`).
- The range of lines is kept as "behind the last" in a byte, so line 255 cannot be used. The tool limits y to 254.
- `ice.asm` waits until `I_QE` is 0 before it changes to the letters' display.
