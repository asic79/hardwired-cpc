# unzxp.inc - the reference decoder for the LZ format

Unpacks a whole stream of `tools/zxpack.py` at once. The demo itself does not include this file. It is the plain form of the decoder, tested alone by `tools/test_unzxp.py`. The demo uses two variants of it: `up_step` in [unpack.inc](unpack.inc.md), which can stop between two tokens, and `s_unz` in [spl.asm](spl.asm.md), which has fewer calls.

## How it works

A stream is a chain of three kinds of blocks:

1. **Literal**: a length, then so many bytes to copy from the stream.
2. **Repeat**: a length. Copy that many output bytes from the last offset.
3. **New offset**: the offset, then a length. Copy from there.

After a literal one bit tells what follows: 0 a repeat, 1 a new offset. After either copy: 0 a literal, 1 a new offset. The first block is a literal and has no such bit.

Bits and bytes come from one stream. A holds the bit buffer with a sentinel bit behind the last real bit: `add a,a` moves the next bit into carry, and A = 0 says that this bit was the sentinel. Then `uz_bit` reads a new byte and `rla` puts the sentinel (still in carry) in at the bottom. So no bit counter is needed.

The last offset is kept negated in IX. The source of a copy is then `IX + DE`, one 16-bit addition.

## Data formats

| Item | Coding |
|---|---|
| number v >= 1 | interlaced Elias gamma: v = 1; while the next bit is 0, shift one more bit into v; a 1 ends it |
| literal | gamma(n), n bytes |
| repeat | gamma(n) |
| new offset | gamma(msb + 1), a byte lsb, gamma(n - 1); the offset is msb x 256 + lsb + 1 |
| end | a new offset with msb + 1 = 256 |

The end is found by `dec b`: only 256 gives B = 1.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `unzxp` | HL = the stream, DE = where to | HL and DE behind the two; AF, BC change; IX is kept | unpacks everything |
| `uz_bit` | A = bit buffer, HL | carry = the next bit | reads a byte when the buffer is empty |
| `uz_gamma` | A = bit buffer, HL | BC = the number | reads a gamma number |

## Traps

- The code is ROM-safe: no patched operands, no variables. Only the stack is used.
- Copies read the output again, so the destination must be readable. A screen under a ROM is not, while that ROM is in.
- `uz_gamma` must keep A, the bit buffer. Where A is needed for the offset, the buffer waits in B.
