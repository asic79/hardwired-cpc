# ship_s.inc - where the ship's drawing keeps its things

Only constants, no code. They tell [cubedraw.inc](cubedraw.inc.md), assembled with `LIGHT` and `SHIP`, where its code, tables and variables are. [ship.asm](ship.asm.md), [logo.asm](logo.asm.md) and [ship_t.asm](ship_t.asm.md) include it.

## How it works

The RAM under the kernel's ROM shows lines 200-255 of two pictures. A 2 KB block holds one raster line of every row, and the two pictures use the first 0x460 bytes of it (2 x 7 rows x 80 bytes). The other 0x3A0 bytes of each block are free. Code and tables that are needed only while the ROMs are off go there. Writes always reach this RAM; reads need the lower ROM out.

## Memory

| Symbol | Address | What |
|---|---|---|
| `SH_C1` | 0x0460 | code: `c_tabs`, `c_shape`, the edges |
| `SH_C2` | 0x0C60 | code: the runs and the filling |
| `SH_T` | 0x1500 | `c_lut` (pen to screen byte) and `c_nul` (zeros), a page each |
| `C_ADR` | 0x1D00 | the screen address of every pair of lines: a page with the low bytes, a page with the high bytes |
| `C_PTP` | page 0x1F | the new shape's points and edges |
| `C_TAB` | 0xA000 | three sets of 7 pages of edge tables: the new shape's, buffer 0's, buffer 1's |
| `C_PTS` | 0xBF00 | the points, kept from shape to shape |
| `C_PG0` | page 0xBC | the first of three pages of bands |
| `C_BUF` | 0x9FD0 | the buffer to draw into, 0 or 1 |
| `C_SN` | 0x9FD1 | page of the new shape's set of tables |
| `C_Y0`, `C_Y1` | 0x9FD2, 0x9FD3 | the run: its first pair, the one behind its last |
| `C_PN`, `C_PO` | 0x9FD4, 0x9FD6 | the next band of the new and the old shape |
| `C_SO` | 0x9FDA | page of the buffer's old set |
| `C_SB` | 0x9FDC | pages of buffer 0's and buffer 1's set |
| `C_LN`, `C_LO` | 0x9FDE, 0x9FE0 | the next edge of the new and the old order |
| `C_RN`, `C_RO` | 0x9FE2, 0x9FE3 | how many edges come after them |
| `C_PGN`, `C_PGO`, `C_PGB` | 0x9FE4, 0x9FE5, 0x9FE6 | pages of bands: the new shape's, the buffer's old one's, both buffers' (2 bytes) |
| `C_ED` | 0x9FE8 | offset of the edges in page `C_PTP` |

## Traps

- The sets and the band pages change roles after every shape: the new one becomes the buffer's, the buffer's old one becomes free.
- `C_SB` must be even, and `C_SB` and `C_PGB` must be in one page: `cubedraw.inc` adds to the low byte only.
- logo.asm needs 128 bytes at `C_PTS` (64 points). ship.asm puts its lower palette (`SH_LP`) at 0xBF60 and has room for 48 points.
