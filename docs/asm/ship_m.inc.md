# ship_m.inc - getting and drawing one shape, for ship.asm and logo.asm

The part of the main program that [ship.asm](ship.asm.md) and [logo.asm](logo.asm.md) share: waiting for a frame, unpacking a shape's data into the form [cubedraw.inc](cubedraw.inc.md) wants, and drawing it into the hidden buffer. The data come from `record` in `tools/hwship.py`; the write-up has them under [Space journey](../WRITEUP.md#space-journey).

## How it works

A shape comes from two packed streams: the coordinates (`SH_SA`) and all the rest (`SH_SB`). They are separate because each kind packs better among its own. `m_rec` asks `s_dec` to unpack the next record of a stream, then builds three things:

1. The points. `C_PTS` keeps the last shape's points; the record has only the steps, one byte a point if both are small. The result is copied to page `C_PTP`, from byte 12 on.
2. The edges, behind the points in the same page. A count of 255 means "as in the shape before": the old ones still stand there.
3. The bands, in page (`C_PGN`). Their first pairs come from the first stream, their edge orders from the second. They are put together byte by byte.

`m_drw` then draws into the buffer that `C_BUF` names and flips `C_BUF`. Showing the buffer is the caller's business.

## Memory

| Symbol | What |
|---|---|
| `C_PTS` | x, y of all points, kept between shapes |
| `C_PTP` page | byte 11: number of edges; from 12: points; from (`C_ED`): edges. It is under the kernel's ROM: this code only writes there |
| (`C_PGN`) page | the bands |
| (`C_SN`) page | used for a moment for the bands' first pairs (`SHY_L` bytes) |
| `SH_AP` | where the first pairs are in the first stream's record |
| `SH_W` | the second record's first byte: frames until the next shape (logo.asm: two bits more) |

## Data formats

**First record, coordinates**

| Bytes | What |
|---|---|
| 1 | number of points |
| 1 or 3 a point | (dx + 8) << 4 \| (dy + 8), the step from the point of this number before; or 0, x, y |
| 1 a band | its first pair of lines |
| 1 | the pair behind the last one |

**Second record, the rest**

| Bytes | What |
|---|---|
| 1 | frames until the next shape; in logo.asm bits 6-7: lines the logo goes up with this shape |
| 1 | number of edges, or 255: as before |
| 3 an edge | offset of its first point in the page, offset of its second point, its table (bits 0-2: page in the set, bit 7: upper half) |
| 1 | number of bands |
| 1 + n a band | number of edges n, then for each: table (bits 7, 0-2) and pen (bits 3-6) |

**A page of bands, as built**: 1 (the offset of the first band); then for every band: first pair, number of edges, the edges; then the end pair, 0, 255.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `m_til` | HL frame | AF, DE; HL kept | Waits with `halt` until `G_T` >= HL |
| `m_drw` | `C_BUF`, the pages from `m_rec` | all; `C_BUF` flipped | RAM configuration 0xC3 (buffer 0) or 0xC1 (buffer 1), then `s_shp`. In both, the buffer is at 0x4000 and bank 7 at 0xC000 |
| `m_tab` | - | all | Lower ROM out, `c_tabs`: address table, all sets empty. `c_tabs` also sets `C_BUF` to 0 |
| `m_rec` | the two streams | all, also BC', DE', HL' | The next shape's data into the pages; both streams are moved on behind the records |

## Self-modifying code

None here.

## Traps

- After `m_tab` the drawing takes both buffers as free of a shape. They must hold the clean picture then.
- `s_dec` unpacks at least the longest record of its stream ((iy+15)). A wrong length gives half a record.
- The bands' first pairs are copied into page (`C_SN`) before the second `s_dec`, because that call puts another bank at 0x4000. This is allowed only because the set of tables is free until `m_drw`.
- `m_rec` moves the first stream's pointer (`SH_SA` + 12) only at its end, when the number of bands is known.
- The 8-bit offsets limit points and edges, and also the bands, to one page each. The converter checks that.
