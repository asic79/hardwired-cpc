# stars3.inc - the inner loop of the third star field

Moves, projects and plots the stars that fly towards the viewer. [stars.asm](stars.asm.md) includes it twice in `xk_pic`, once for the stars left of the middle and once for those on the right, so that no sign of x has to be looked at. It runs in RAM at `X_KRN`. See also: [the write-up](../WRITEUP.md#stars), `tools/hwstars.py` (function `cstar` is the model).

## How it works

Three names are defined before each include: `COUNT` the number of stars, `TAB` the page of the x table (`T_XP` or `T_XN`), `LIM` the first distance that is off the screen (160 or 161). Each copy is in its own MODULE (`xk1`, `xk2`), so its labels are separate.

For each star:

1. Depth: the stored byte plus the flight so far (`zlab`), modulo 256. It gives the reciprocal C and a mask for the shade.
2. Y: the stored byte plus the flight (`ylab`), read as a signed number.
3. Both products use quarter squares: a * c = f(a + c) - f(|a - c|). The table already contains the division, so the difference is the result in pixels.
4. The line is 129 minus or plus the y product. The x product goes through `TAB`, which mirrors it around the middle and gives byte and bits.
5. The whole byte is written, not OR-ed. The screen is never read, so a ROM may lie over it. The address is PUSHed for the next wiping.

Far stars (depth byte 128 and more) use `T_S`, n * n / 1024. Their reciprocal is at least 128 and y at most 128, so C - B needs no sign test. Near stars use `T_F`, n * n / 256, with four times the precision. That table holds low bytes only, so `s_near` first compares y and x / 2 with a limit, kept in IYL.

## Data formats

A star in `T_REC3`, 4 bytes: depth / 8, y / 2 + 128, |x| from the middle, unused.

| Table | Contents |
|---|---|
| `T_R` | depth -> reciprocal; 0 = behind the viewer or too near |
| `T_R` + 1 page | from 128 on: mask 0xF0 (pen 1), 0x0F (pen 2), 0xFF (pen 3); below 128: the limit for y and x / 2 |
| `T_S`, `T_F` | 512 entries each |
| `TAB`, `TAB` + 1 | distance -> byte in the line, bits for both planes |

## Registers

| Register | What |
|---|---|
| DE | the star's record |
| IXL | stars left |
| C | the reciprocal, then the byte to write |
| IYL | the shade's mask, for a near star first the limit |
| IYH | the line; in `s_near` first y with its sign |
| SP | the list of addresses, growing downwards |

## Routines

All labels are local steps of one loop; the code is entered at the top and falls out at `s_done`.

| Label | What it does |
|---|---|
| `star` | next record: depth, reciprocal, shade, y |
| `s_up` | y negative: the star is below the middle |
| `s_x` | stores the line; x product |
| `s_plot` | byte, bits, address, write, push |
| `s_next` | counts; back to `star` |
| `s_near` | the finer products for near stars |
| `s_off` | skips the rest of a near star's record |

## Inner loop

The y product of a far star that is not below the middle:

```
        ld    b,a                 ; C >= B here
        add   a,c
        ld    l,a
        ld    h,T_S / 2
        rl    h
        ld    a,c
        sub   b
        ld    b,(hl)
        ld    l,a
        ld    h,T_S
        ld    a,b
        sub   (hl)
```

`rl h` takes the carry of the sum as the ninth bit of the table index: H becomes `T_S` or `T_S` + 1. The first lookup is the square of the sum, the second that of the difference. 17 NOPs for a product with its division.

A far star that is plotted takes 121 NOPs on the straight way (y not negative, x not larger than C), one that is off at the side 90. The notes give 110 a star.

## Self-modifying code

`xk_pic` writes the operands of `zlab` (depth), `ylab` (y) and `plab` (the page of low bytes of this screen's line table) in both copies before it enters them.

## Traps

- `bit 7,l` sets the flag for the `jp z,s_near` two instructions later; only the flag-neutral `ld h,0` may stand between.
- `T_S` and `T_F` must start on an even page, since the index is built with `rl h`.
- `inc e` is used within a record, `inc de` only at its end: records must be 4-aligned.
- Near stars are off until stars.asm has copied their tables: the limits are 0 before.
- SP is in the list. Interrupts may push there; a CALL would leave its return address in the list.
