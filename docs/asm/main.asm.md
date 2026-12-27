# main.asm - the kernel: start, interrupt, frame, paging

The program at 0x0000 in cart pages 0, 32 and 64. It starts the machine, runs the cinematic intro frame by frame, then goes to the credits, and it stays mapped to the end of the demo. All later parts call its routines for music, unpacking and paging. It includes the whole kernel: [music.inc](music.inc.md), [intro.inc](intro.inc.md), [show.inc](show.inc.md), [unpack.inc](unpack.inc.md), [credits.inc](credits.inc.md) and [plus_lib.inc](plus_lib.inc.md). Background: [Foundations](../WRITEUP.md#3-foundations). `tools/mkxpr.py` puts the page into the image.

## How it works

**Start.** The CPU begins at 0x0000: interrupts off, IM 1, SP = `STACK`, jump to `start`. That sets the CRTC, selects mode 0 with both ROMs readable, unlocks the ASIC, clears the RAM, and turns off sprites, split, scroll, the sound DMA and all inks. RAM is cleared because it holds anything at power-on. The loops write zeros "through" the ROMs: a write always reaches the RAM underneath. The normal build then waits 150 frames in black, so that a video scaler has the picture before the demo starts. It calls `show_init` (the pictures that must be ready before the first frame) and `mus_init`. The last step enables interrupts for one `halt`: an interrupt left over from before must not start the first frame.

**A frame of the intro.** `frame` sets the raster interrupt to line 223 (`L_FRAME`), just below the 200-line picture, and halts. Interrupts are off for the rest of the frame. The order is fixed:

1. `mus_go`: start the sound lists that were built in the last frame.
2. `show_head`: inks, screen address, sprites, mode - what the next picture needs, while nothing is shown.
3. `mus_build`: build the lists for the next frame.
4. `show_runs`: send the picture bytes that change.
5. `up_step`, only when the intro's sound is over (`I_LEFT` = 0): unpack a little of the next music pattern.
6. Count `FRAME`. When `I_LEFT` is 0, jump to `cred_start`, which never returns.

The sound comes first because the DMA runs by itself: a varying start is heard as clicks. `show_head` takes 384 NOPs longer when it copies new colours; when it came first, one start in five was 1 to 7 lines late.

**The kernel in three copies.** The cartridge has 96 pages in three blocks of 32, and only one block is mapped at a time. The CPU's code must be there in each of them, so the same 16 KB is stored as pages 0, 32 and 64. `map_page` can then switch blocks from inside the kernel: the next instruction is the same byte in the new block. Only the unused part, from 0x2500 to 0x3D00, differs: each copy has other drum data there.

**The interrupt dispatch.** The routine at 0x0038 is shared by all parts and looks at the byte `C_ON`:

| `C_ON` | Set by | What happens |
|---|---|---|
| 0 | the RAM clearing at `start`; `zoom` | POP AF, EI, RET: the interrupt only wakes a `halt` |
| bit 7 set (0xB8) | `cred_start` | jump to `cr_int`: the credits' split events |
| 1 | `bob` in [bobs.asm](bobs.asm.md) | jump to `OVL_INT` (0x9C03), the second `jp` of the bobs' overlay, which leads to `b_int` |

Both handlers are entered with AF on the stack and must pop it themselves. From the B-splines on the machine is in IM 2, because the lower ROM goes out while drawing and 0x0038 is then screen RAM. This routine is not used any more; [spl.asm](spl.asm.md) has an entry that leads to the same `b_int`.

**How overlays get the kernel's addresses.** The page is full after the credits, so each later part is a program of its own, copied from its cart page into RAM. It cannot be assembled together with the kernel. `build_hw.sh` does this:

1. It assembles `main.asm` and writes the symbols to `build/hw.sym`.
2. Its function `overlay` picks the lines that overlays need with `grep` and writes them to `build/kern.inc`. They have the form `name: EQU value`, so the file is valid source. Exported are the `ASIC_`, `GA_` and `RMR2_` constants, the routines `rm_set`, `crtc`, `cr_clr`, `next_f`, `mus_go`, `mus_build`, `up_start`, `up_step`, `up_gam`, `up_bit`, `map_page`, `bank_in`, `bank_out`, and the variables `R_CUR`, `C_ON`, `C_CLR`, `U_PH`, `U_PAGE`, `U_BANK`.
3. It assembles every part with `include "kern.inc"` at the top.
4. Parts export to later parts in the same way: `build/bobs_s.inc`, `build/spl_s.inc` and others.

The overlay of a part is loaded by the part before it. `cr_end` in [credits.inc](credits.inc.md) copies the first one, [zoom.asm](zoom.asm.md), to 0x9000 and jumps there. The test build (`TESTS=`) has another kernel with other addresses; the overlays are assembled again for it.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0x0000-0x3FFF | 16 KB | this page, as ROM; the RAM under it is a screen that can only be written |
| 0x0038 | | the interrupt |
| `nib_hi`, `nib_lo` | 256 each | byte -> high / low nibble, page-aligned; for the drums |
| `digi_t` | 157 + 157 | entry addresses into the drum loop, low bytes, then on the next page high bytes |
| `order` | | the music's order list (`build/order.bin`) |
| `IT_PAGE` << 8 = 0x3D00 | 512 | the intro's level tables (`introlev.bin`) |
| 0x3FFD-0x3FFF | 3 | a read here switches the cartridge block |
| 0x4000, 0xC000 | 16 KB each | two more screens |
| 0x8000-0x8971 | | the sound lists ([music.inc](music.inc.md)) |
| 0x8A00 | | the music's variables |
| `V` = 0x8B00 | 67 | variables: `FRAME` (word) at + 0, then those of show, unpack, credits |
| 0x8C00 | | `E_BUF`, the credits' events |
| 0x9000-0xB0FF | | the intro's sound buffers; after the intro, overlays |
| `STACK` = 0xBFF0 | | the stack, downwards |
| banks 0xC4-0xC7 | 16 KB each | packed-ahead pictures in the intro; later music patterns, strips, code |

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| 0x0038 | - | see the table above | the raster interrupt; saves AF, then dispatches on `C_ON` |
| `start` | - | falls into `frame` | sets up the machine |
| `frame` | ASIC page in | loops; leaves to `cred_start` | one frame of the intro |
| `clear` | HL = from, BC = bytes | A, BC = 0, HL behind | writes zeros |
| `map_page` | A = cart page 0-95 | A, BC; HL and DE are kept | puts the page at 0xC000 |

`map_page` first reads 0x3FFF, 0x3FFE or 0x3FFD for block 0, 1 or 2. The low byte is the inverted block number: `rlca` three times, `and 3`, `cpl`. Then it sends 0x80 + (page & 31) to the upper-ROM port.

## Interrupts and timing

- Line 223 is `L_FRAME`. The credits change the frame to 256 visible lines and move the sync down 32 lines, so their line 255 is the same moment.
- `ASIC_PRI` is written at the top of every `frame`, before the `halt`.
- The start-up delay loop is 2852 turns of 7 NOPs, a frame each, 150 times.

## Traps

- `map_page` needs the lower ROM in: the block switch is a read of the *cartridge* at 0x3FFD-0x3FFF. A part that has taken the lower ROM out must put it back first.
- The code must not reach those addresses, nor `IT_PAGE`: two asserts check it. `tools/hwmusic.py` also puts drum data into 0x2500-0x3CFF of the three copies, so code that grows past 0x2500 collides, and `tools/mkxpr.py` then refuses to build.
- Any change here moves the exported addresses: rebuild all overlays, never one alone.
- RAM under the ROMs at 0x0000 and 0xC000 cannot be read back, so the stack must not be there while interrupts can come.
- Only the names in the `grep` of `build_hw.sh` reach the overlays. `FRAME` is not among them; [spl.asm](spl.asm.md) has the address 0x8B00 written out.
- `START_ORD` builds the test kernel: no intro sound pages, no `show_init`, the music from another entry. `NO_CRED` leaves out the jump to the credits, so `frame` runs for ever.
