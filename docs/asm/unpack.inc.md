# unpack.inc - unpacking a little every frame

The LZ decoder of [unzxp.inc](unzxp.inc.md) as a job that can be stopped and resumed. It unpacks from a cart page into one of the extra RAM banks while something else is on the screen: the intro's stills, the next music pattern, the credits' strips. Part of the kernel ([main.asm](main.asm.md)); the later parts call it too. It also holds `bank_in` and `bank_out`, the paging used everywhere. Background: [Packing](../WRITEUP.md#packing); the packer is `tools/zxpack.py`.

## How it works

A stream is a chain of literals and copies. Between two of them the whole state of the decoder is small: the two pointers, the last offset, the bit buffer, and what kind of block was last. `up_step` loads this state, works until at least `U_RATE` bytes are written, and stores it again. It stops only between two blocks, so a call may write more than asked. The packers keep the blocks short to limit that.

The test for "enough" compares DE with `U_LIM`, the address at which to stop, once a block.

What the next call must do is in `U_PH`:

| `U_PH` | State | Goes on at |
|---|---|---|
| 0 | idle: no job, or it is finished | returns |
| 1 | a literal is next (a new job) | `up_lit` |
| 2 | after a literal: a bit tells repeat or new offset | `up_al` |
| 3 | after a copy: a bit tells literal or new offset | `up_am` |

## Memory

| Symbol | Address | What |
|---|---|---|
| `U_PH` | 0x8B10 | the state above |
| `U_PAGE`, `U_HL` | 0x8B11, 0x8B14 | the packed data: cart page, address |
| `U_BANK`, `U_DE` | 0x8B12, 0x8B16 | the output: bank 0xC4-0xC7, address at 0x4000-0x7FFF |
| `U_RATE` | 0x8B13 | bytes a call |
| `U_IX` | 0x8B18 | the last offset, negated |
| `U_BITS` | 0x8B1A | the bit buffer |
| `U_LIM` | 0x8B1C | where this call may stop |
| `R_CUR` | 0x8B1E | the RMR2 value the program wants now; interrupts restore it |

The 14 bytes from `U_PH` to `U_LIM` are one job. The credits have a second set and swap the two (`up_swap` in [credits.inc](credits.inc.md)).

## Data formats

A job is 5 bytes: cart page, address (low, high), bank, rate. In the bank byte bits 3-5 say where in the bank the output starts, in steps of 2 KB. The stream's format is in [unzxp.inc](unzxp.inc.md).

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `up_start` | HL = a job | HL behind it; A, DE | stores the job; nothing is unpacked yet |
| `up_bnk` | HL = a bank byte | A = the bank, DE = the address, HL + 1 | splits the byte |
| `up_all` | - | AF, BC, DE, HL, IX | calls `up_step` until the job is finished |
| `up_step` | - | the same | at least `U_RATE` bytes |
| `up_n` | BC = bytes | the same | at least BC bytes |
| `bank_out` | - | A | RAM configuration 0xC0 and the ASIC page in |
| `bank_in` | A = 0xC4-0xC7 | A | that bank at 0x4000, the ASIC page out |
| `up_bit` | A = bit buffer, HL = stream | carry = the bit | a bit |
| `up_gam` | the same | BC = the number | an Elias gamma number, with the bit reading inline |

## Inner loop

`up_gam` reads two bits a turn; the second half of the turn:

```
up_g2:  ret   c
        add   a,a
        jr    nz,up_g3
        ld    a,(hl)
        inc   hl
        rla
up_g3:  rl    c
        rl    b
        jr    up_g1
```

`ret c`: a 1 ends the number. Else `add a,a` brings the next data bit into carry. If A is now 0, that bit was the sentinel: load a byte, and `rla` gives its top bit and puts the sentinel in at the bottom. `rl c`, `rl b` shift the bit into BC.

[WRITEUP.md](../WRITEUP.md#packing) gives about 36 NOPs an unpacked byte for the format.

## Interrupts and timing

`up_step` may be interrupted when the handler saves what it uses and writes `R_CUR` to RMR2 at its end. So `bank_in` and `bank_out` store the new value in `R_CUR` *before* they write the port: an interrupt between the two then sets the new state early, which does no harm. The other order would leave the old state.

## Traps

- On return the ASIC page is in and RAM configuration 0xC0 is set, whatever was there before. A part that keeps another bank in must put it back.
- The cart page at 0xC000 is changed.
- With a job idle, `up_n` returns at once and leaves the paging alone.
- The data of a job must not go over the end of its cart page: only one page is mapped.
- A variable added between `U_PH` and `U_LIM` breaks `up_swap`, which moves exactly 14 bytes.
