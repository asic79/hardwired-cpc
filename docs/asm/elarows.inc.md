# elarows.inc - the elastic spline: drawing rows as differences

Part of [elastic.asm](elastic.asm.md). It brings a screen from the picture it has to a new one, given each row's left and right edge from [elaedge.inc](elaedge.inc.md). Only bytes at old and new edges are written. The shade is the same shape two pixels right and one row down, behind the curve. See [the write-up](../WRITEUP.md#elastic-vector-spline); model: `picture` in `tools/hwelastic.py`.

## How it works

A "line" here is a row of two screen lines, 0-127. For each row of each screen four bytes are noted: U the first byte that is not empty, L and R the curve's first and last byte, S the shade's last byte. Everything strictly between L and R is solid curve. So a new row needs only: the edge bytes, the bytes that were left free (clear) and the bytes newly covered (fill).

`e_rows` works in this order:

1. Rows that had something and will have nothing are cleared from U to S (`e_clr`).
2. Rows that are new get notes as if only the right edge had been there: U = L = R = S = its byte (`e_fresh`). The general code then draws them without a special case.
3. The curve's rows, bottom up: first all right edges (`e_right`), then all left ones (`e_left`). Both pop the edges from the buffer: this row's, and the one above it, which gives the shade.
4. Rows that need more go on lists and are done after: both edges in one byte (`Q_ODD`), a shade seen at the left (`Q_SH`), rows beside the screen (`Q_OUT`).
5. The last row, which has only shade.

**Right edge.** The shade ends 2 pixels right of the edge of the row above, or at this row's own edge if that is further right. If both ends are in one byte, one table value holds both. Otherwise there is a byte with the curve's end (`T_R`), whole shade bytes, and a byte with the shade's end (`T_S`). Old shade further right is cleared, a gap to the old curve on the left is filled.

**Left edge.** One byte from `T_L`. If the row began further left, that is cleared. If the curve began further right, the gap is filled, but not further than the new right edge. When the row above lies more than 2 pixels further left, its shade is seen: the row goes on `Q_SH`.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| `S_U0`, `S_U1`, `S_U2` = 0x4300, 0x4B00, 0x5300 | 4 pages each | notes U, L, R, S by row: screen 0xC000, 0x0000, the lines that are there once |
| `T_L`, `T_R`, `T_S` = 0x5B00 on | 256 each | an edge byte by the edge's low byte |
| `Q_SH` = 0x5E80 | 5 a row | shade on the left |
| `Q_ODD` = 0x7A80 | 9 a row | both edges in a byte |
| `Q_OUT` = 0x7F00 | 1 a row | rows beside the screen |
| `W_A`, `W_B` | words | the rows to draw: first, after the last |
| `W_NT`, `W_NB` | words | the new curve: first row, row after the last |
| `W_OT`, `W_OB` | words | the old one: first row, the shade's last |
| `W_L`, `W_R` | words | addresses of row 0's edges |
| `W_BASE`, `W_L0`, `W_PG` | 2, 1, 1 | address of row `W_L0`, that row, page of the notes |
| `E_OLD` | 3 x 4 | `W_OT`, `W_OB` of each screen; 1000 = nothing |
| `W_T`, `W_SAV` | 4, 10 | scratch; address and copy of 8 bytes of edges |

## Data formats

- `Q_ODD`: row, L, L of the row above, R, R above (words, 1/64 pixel).
- `Q_SH`: row, L, L above.
- An edge word: high byte = byte column, bits 7-6 of the low byte = pixel.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `e_with` | A = page of the notes, HL = entry in `E_OLD`, `E_NEW` | the variables from `W_NT` to `W_PG`, patched pages; the entry now holds the new picture | prepares a screen |
| `e_min`, `e_max` | HL, BC signed | HL = the smaller / greater; A | |
| `e_cut` | HL up to DE | cut to `W_A` - `W_B`; carry: nothing left; A, BC | |
| `e_addr` | L = row | DE = address; A, BC | 80 x (row / 4) + 0x1000 x (row and 3) |
| `e_rows` | all of the above | all | the picture's rows, see above |
| `e_shade` | DE, HL = from, to; IYL, IX | notes U, S; pixels | shade between two places of a row |
| `e_two` | HL | HL + 2 pixels, at most the last pixel; A, BC | |
| `e_xl`, `e_xr` | L = row | HL = left / right edge; A, DE | |
| `e_line` | L = row | IYL = row, IX = address; A, BC, DE | |
| `e_wipe` | IYL, IX | A, DE, HL | clears bytes U to S |
| `e_fz`, `e_fb` | HL = address, A = bytes | HL behind them; A | empties / fills bytes on both lines |
| `e_f0` | HL, A = byte to write, `e_f1` and `e_f2` patched | HL behind them | the unrolled fill on both lines, used by `e_fz`, `e_fb`, `e_run` |
| `e_clr` | HL up to DE | all | `e_wipe` for rows |
| `e_fresh` | HL up to DE, A = 2 or 0 | notes; all | L and R (with A = 2 also U and S) = the new right edge's byte |
| `e_run` | DE, HL = from, to; A = colour byte; IX | A, BC, DE, HL | a run of pixels on both lines |
| `en_3`, `en_4` | HL, C = pixels | A | those pixels in one byte, on both lines / on one |
| `e_odd`, `e_lsh`, `e_none` | the lists | all | the rows left over |
| `eo_get`, `eo_get2`, `eo_r` | HL in `Q_ODD` | | load a record into operands; draw its shade, then its curve |
| `eu_min`, `eu_max` | HL, BC unsigned | HL; A | |
| `e_from` | HL up to DE | IYL = last row, IYH = how many, IX, BC = 2 x row | start of a pass |
| `e_sav`, `e_rst` | HL = where SP will start | `W_SAV`; BC, DE; `e_sav` returns HL unchanged | keep and put back 8 bytes of edges |
| `e_left`, `e_right` | HL up to DE | all, EXX set too in `e_right` | the two passes |
| `er_clr`, `er_fil` | registers of `e_right` | | clear old shade, fill the curve |

## Inner loop

The usual way through `e_left`, with SP in the edges and B = `T_L`'s page:

```
el_a:   pop   de                  ; this line's
        pop   hl                  ; the one's above
        push  hl
        ld    a,l
        sub   e
        ld    l,a
        ld    a,h
        sbc   a,d
        jp    m,el_m              ; it is more to the left
el_b:   ld    c,e
        ld    a,(bc)
        ex    af,af'
        ld    a,iyl
        ld    l,a
el_u:   ld    h,0
        ld    e,(hl)
        ld    (hl),d
        inc   h
        ld    a,(hl)
        ld    (hl),d
```

- `POP DE`, `POP HL`, `PUSH HL` (10 NOPs): this row's edge, the one above; SP stays at the latter for the next turn.
- The difference is negative when the row above starts further left: `el_m` tests whether it is more than 2 pixels.
- `LD A,(BC)`: the byte for this pixel, kept in A'.
- At `el_u`, HL = the note U of this row: read the old one, write the new one; then the same for L.

After this the old values decide: clear (`el_c`), only write (`el_d`), or fill (`el_f`). A row that only writes its byte, inside a character row, takes 81 NOPs from `el_a` to `el_a`, counted from the listing.

## Interrupts and timing

Interrupts stay on while SP is in the edges, and the passes also use CALL there. All this writes below SP, onto edges just popped. For the pass itself that does no harm: this row's edge is in registers, and SP stays at the edge of the row above. But an edge that is needed later must not be read from the buffer again:

- Rows that need more work take copies of their edges to the lists.
- At the start of a pass the words below SP belong to rows further down, and the lowest row's edge is needed again for the shade's last row. `e_sav` keeps the four words at and below the start (two calls, a return address, AF), and `e_rst` puts them back.

## Self-modifying code

| Operand | Written by | Meaning |
|---|---|---|
| `el_u`, `el_r`, `er_l1`, `er_l2` | `e_with` | pages of the notes U, R, R, R |
| `ef_a` | `e_fresh` | 2: U and S too |
| `e_f1`, `e_f2`, `e_f3` | `e_fz`, `e_fb`, `e_run` | entry in `E_FILL`, the address for the second line |
| `en_c`, `en_l` | `e_run` | colour, the last byte's pixels |
| `el_q`, `er_q`, `er_z` | `e_rows`, the passes | ends of `Q_SH`, `Q_ODD`, number in `Q_OUT` |
| `el_w`, `el_s`, `er_s`, `er_i`, `er_k` | the passes | an edge, SP, byte counts |
| `eo_l`, `eo_l1`, `eo_r`, `eo_r1` | `eo_get`, `eo_get2` | the record in work |

## Traps

- `e_left` and `e_right` depend on their order: the left pass limits its filling by the note R, which the right pass has just written.
- `e_fz2` and `e_fb2` jump into `E_FILL` by its low byte: 2 bytes for each byte written. The whole of `E_FILL` must lie in one page.
- The tests of bit 3 of IXH ("a rule is an odd line") are left from drawing on single lines. With the bases in use (0xC000, 0x0000, 0x4000) the bit is never set.
- The address step upwards (`UPLINE`) relies on bits 4-5 of the high byte counting the four rows of a character line; bases must be multiples of 0x4000.
- The file reads and writes notes at 0x4000-0x7FFF: plain RAM must be in there, not the ASIC page.
