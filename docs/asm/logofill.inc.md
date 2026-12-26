# logofill.inc - the mode 1 filling for the ship over the logo

[logo.asm](logo.asm.md) copies this code over the last part of [cubedraw.inc](cubedraw.inc.md), from `ci_0` on. It fills the piece of a line pair between an edge's old and new place, in mode 1 instead of mode 0. The colours are made by `pen` in `tools/hwlogo.py`; the part in the write-up is [Big logo](../WRITEUP.md#big-logo).

## How it works

A pixel of a shape is 2 x 2 pixels of the mode 1 screen, so a byte still holds two shape pixels, as in mode 0. That is why only the filling has to change. What differs:

- The masks. The left shape pixel is the bits 0xCC of a byte, the right one 0x33 (mode 0: 0xAA and 0x55).
- Colours between the four inks are two inks side by side. In the second line of the pair they change places, which gives a chequered pattern. D is the first line's byte; E is made from it by exchanging each screen pixel with its neighbour: (D >> 1 xor D) and 0x55 marks the bits that differ, the same mask doubled and xored into D swaps them.
- Colour 0 means "nothing": the bytes come from the clean picture (bank 7 at 0xC000, the same address with bit 7 of H set).

E arrives as the pair's number. It is saved in the operand at `lf_e` and loaded back before the jump to `cu_4s`, which counts on.

Registers on entry (the alternate set of `cubedraw.inc`): D the first line's byte, or 0; E the pair; B the first shape pixel, C the one behind the last; HL the start of the row's first line in the buffer at 0x4000. The second line of the pair is at HL + 0x800: `set 3,h`.

## Routines

| Label | In | Out / changes | What it does |
|---|---|---|---|
| `sf_` (runs at `ci_0`) | as above | jumps to `cu_4s` with E = the pair | Entry. D = 0 goes to `lc_0` |
| `lf_odd` | B odd | - | First the right pixel of the first byte, in both lines |
| `lf_w`, `lf_p` | A whole bytes (`lf_p`: still less B) | - | Whole bytes; with one more left pixel behind them |
| `lf_m` | A bytes (at least 1), HL, D, E | HL behind them; A, B | The whole bytes: one, two, then groups of four |
| `lc_0` | D = 0, B, C, HL | jumps to `cu_4s`; DE kept | The clean picture's pixels: the odd ones with `LCLEAN`, whole bytes by `ldir` in the first line and `lddr` back in the second |
| `LCLEAN` | macro, `KEEP` = the bits that stay | A | One shape pixel of the clean byte, both lines |

## Inner loop

```
lf_2:   ld    b,a
lf_3:   DUP   2
        ld    (hl),d
        set   3,h
        ld    (hl),e
        inc   hl
        ld    (hl),e
        res   3,h
        ld    (hl),d
        inc   hl
        EDUP
        djnz  lf_3
        ret
```

HL goes down from the first to the second line, one byte right, up again, one byte right. So there is one `set` or `res` for two bytes written. Each of the eight instructions between `DUP` and `EDUP` takes 2 NOPs: 16 NOPs for two bytes in two lines. The loop body is there twice: 32 NOPs and 4 for `djnz`, for 4 bytes in two lines (8 shape pixels).

## Self-modifying code

The operand of `ld e,0` at `lf_e`: the pair's number, written at the entry.

## Traps

- The code is assembled with `disp ci_0` and must end within the 2 KB block of `SH_C2` (assert), below 0x1000: there the next block of picture memory begins.
- It runs only from RAM, with both ROMs out, and with bank 7 at 0xC000.
- H must come back with bit 3 clear between the steps, since the next access takes the first line.
- `lf_m` relies on the zero flag of `srl a` staying as it is through `ld`, `set`, `res` and `inc hl`.
