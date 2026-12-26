# cubes.asm - the green glass cubes

Two transparent cubes of jelly bounce on a blue floor, first a small one, then a big one. The shape is drawn live by [cubedraw.inc](cubedraw.inc.md) and is new every few frames. Its place on the screen changes 50 times a second, by hardware only. This file holds the main program, the frame's work and the raster events. See [Glass cubes](../WRITEUP.md#glass-cubes); the data and the timeline come from [hwcubes.py](../../tools/hwcubes.py). The part before is [ice.asm](ice.asm.md), the next one [light.asm](light.asm.md).

## How it works

1. **Two speeds.** The main program draws a shape into the hidden buffer, sets `CU_RDY` and waits. The frame interrupt shows it when its time (`CU_NXT`) has come. Meanwhile the interrupt moves the shown picture in every frame.
2. **A buffer is a ring.** The picture is 32 characters (64 bytes) wide: R1 = 32. 32 rows of 32 characters are 1024 characters, just what the CRTC's address counter has before it wraps. So 256 lines show a buffer exactly once, from any start. A shape is always drawn from the buffer's first line on. To show it at screen line p, the picture has to begin at the ring's line -p: its row goes to R12/R13, its lowest three bits go to the ASIC's soft scroll.
3. **Hiding the wrap.** The rows of a low cube that fall off the bottom appear at the top. There pens 1-5 are black until a raster event switches the greens on, at line 26, or at 60 for a place of 64 or more. If the lower part's place is negative, its first rows would come again at the bottom; event `ck_4` gives the greens the floor's colour there.
4. **Two places for the big cube.** A shape stays for several frames while the jelly goes on moving, the top face one way and the bottom face another. The tool therefore gives the big cube two places a frame and a line where only the upright edges are. The ASIC's split screen starts the lower part there. It leaves out or repeats a few lines, which upright edges do not show.
5. **The floor.** Pen 0 is the background and the border. In one line, 35 NOPs outside the visible cube, event `ck_2` changes pen 0, the border and the five greens. It points SP behind pen 5 and pushes the inks, 2 bytes an instruction.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000 | - | this code and its data: cart page 78 (`CUB_PAGE`) |
| 0xC000 RAM / 0x4000 in configuration 0xC3 | 16 KB | buffer 0 |
| 0x4000 in configuration 0xC0 | 16 KB | buffer 1 |
| `CU_ST` = 0x5400 in bank 0xC4 | | all shapes, unpacked from `cu_dat` |
| 0xA000-0xB493 | | the work area of `cubedraw.inc` |
| `CU_IN` = 0xB4A0 | 48 | the current shape's data |
| `CU_RAM` = 0xB500 | at most a page | raster events, helpers, variables (`cr_c` to `cr_e`, copied from the page) |
| `CUB_S` in page `CUB_SP` (77) | 2 a frame | the big cube's lower parts |
| `E_BUF` | | the display's event list, owned by [bobs.asm](bobs.asm.md) |
| 0x9DFE | | top of the main program's stack |

Variables in `CU_RAM`: `CU_PH` (1: the picture is this part's), `CU_SHW` (high byte of the shown buffer: 0x10 or 0x30), `CU_RDY` (a shape waits), `CU_LAT` (the most frames a shape came too late; only written), `CU_NEG`, `CU_SC2` (the lower part's scroll), `CU_NXT`, `CU_PTR`, `CU_CNT` (next time, data, shapes left).

## Data formats

- **A shape** at `CU_PTR`: frames until the next one; then 16 bytes of corners and the bands as [cubedraw.inc](cubedraw.inc.md#data-formats) reads them, ending with 0. The records have no length: `c_shape` returns HL behind the data. At most 48 bytes are copied.
- **`cu_y`**: for each frame from `CUB_T0` to `CUB_TE` one byte: the first line's place + 64.
- **`CUB_S`**: for each of `CUB_SN` frames from `CUB_T2` on: the lower part's place + 64; its first line on the screen, 0 = no lower part.
- **An event** (`cu_evs`): 2, low byte of the handler in `CU_RAM`, 0, 0, 0, line of the next event. After the one for line 255 comes 0.

## Routines

### In the page

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `c_go` | - | - | Entry from ice.asm at 0xC000. Installs the RAM code and the frame hooks, clears both buffers, unpacks the shapes, calls `c_tabs` |
| `c_1` | - | - | The main loop, one round a shape |
| `c_end` | - | - | Maps page 79 and starts it at 0xC000 |
| `c_cfg` | A = RAM configuration | as `bank_in` | Registers the configuration in `S_CFG`, so that the frame interrupt can put it back, and selects it |
| `c_zero` | the RAM at 0x4000 | HL, BC, F | Clears 16 KB |
| `c_fr` | from the frame interrupt, line 255, ASIC at 0x4000, interrupts off | all | The frame's work: see below |
| `c_ring` | A = a line of the ring | HL = CRTC start address of its row; A | Row x 32 + `CU_SHW` in the high byte |
| `c_five` | HL = an ink | - | Pens 1-5 all get it |

### In RAM (`CU_RAM`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `c_ev` | HL behind the event's type | jumps to a handler | The raster event dispatcher. `bi_top` in bobs.asm jumps here |
| `ck_0` | HL and DE on the stack | to `bi_out` | Nothing more; the common way out |
| `ck_1` | | | Switches the greens on (`c_up`), then `ck_0` |
| `ck_2` | | | Floor, border and the darker greens in one line |
| `ck_3` | | | The lower part's soft scroll, written in the border before the split's line |
| `ck_4` | | | If `CU_NEG`: pens 1-5 become the floor's colour |
| `cu_get` | HL = frame of the big cube | E = place + 64, D = first line; A, HL, C | Reads `CUB_S`. In RAM because it maps another page and then this one again |
| `c_up` | | HL | The five greens above the floor |
| `c_wk` | | | The hook for work after the music: a `ret` |
| `c_out` | | | The end of every interrupt of this part: SP from `G_ISP`, `pop af`, `ei`, `ret` |

## What c_fr does

1. The first time (`CU_PH` = 0): copy the event list, point `bi_top` at `c_ev`, no split, R1 = 32.
2. Mode 0; pen 0 and the border black.
3. If `CU_RDY` is set and `G_T` has reached `CU_NXT`: clear `CU_RDY` and flip `CU_SHW`. The main program sees that and adds the shape's frames to `CU_NXT`.
4. C = the place + 64 from `cu_y`, or 64 outside the table. For the big cube E and D come from `cu_get`.
5. Pens 1-5: black if the place is 40 or more, else the greens.
6. Build the event list. The split needs an extra event (`cu_ev3`) 4 lines above its first line. The loop `cv_1` copies the fixed events and inserts it where it belongs by line.
7. Write the split's line and address (`ASIC_SPLT`, `ASIC_SSA`), keep its scroll in `CU_SC2`.
8. Write the main scroll (`ASIC_SSCR`) and R12, R13.

## Interrupts and timing

| Line | Event | What |
|---|---|---|
| 255 | `c_fr` | everything for the next picture |
| 1 | `ck_0` | nothing |
| 26 (60 for a very low cube) | `ck_1` | greens on |
| 117 | `ck_2` | floor and darker greens |
| 222 | `ck_4` | hide rows of the ring that come again |
| split - 4 | `ck_3` | only with a lower part |

- `ck_2` waits `CK_DLY` = 13 rounds of `djnz`, so that its 35 NOPs of ink writes fall between the cube's right end and its left end in the next line. The floor's ink is in the middle of them.
- `ck_3` waits 25 rounds, so that the scroll is written in the border.
- The tool allows split lines only where the other events have their time (`SEAMS`: 7-25, 32-116, 126-221, 228-253).
- The tool plans with 11600 NOPs a frame for the drawing. A shape takes 2 frames (small cube) or 3-6 (big cube).
- A shape that is late is shown late; the places go on at the right time.

## Self-modifying code

| Operand | Patched by | With |
|---|---|---|
| `ck_sp` + 1 | `ck_2` | SP, put back after the pushes |
| `wf_pg`, `wf_nc`, `wf_wc` (twist.asm's frame code) | `c_go` | this page, `c_fr`, `c_wk` |
| `w_out` + 1 | `c_go` | `c_out` |
| `bi_top` + 1 (bobs.asm) | `c_fr` | `c_ev`; ice.asm has put the jump's opcode there |
| `E_BUF` + 7 | `c_fr` | line of the event `ck_1` |

## Traps

- `c_go` copies the RAM code *before* it sets the hooks: interrupts leave through `c_out`.
- The handlers are found by their low byte, so all of `CU_RAM` must fit into one page (`assert`).
- While `ck_2` has SP in the palette, no interrupt may come. Interrupts are off in the handlers.
- Buffer 0 is drawn at 0x4000 in configuration 0xC3, because at 0xC000 the CPU reads the cart page.
- R1 stays 32 at the end. The light cubes want that; a part that needs 80 bytes a row must set 40 again.
- `c_end` jumps with interrupts off. The next page's first instructions must set up and enable them.
- The end credits' data uses this cart page from offset 0x2B00 on, so the code cannot grow beyond that.
- `CU_NEG` is made from E in `cf_6`: the big cube's lower part if `cu_get` was called, otherwise the small cube's first line + 64 (`ld e,a` before the jump). Below 64 the shape begins above the screen, so its first rows come again at the bottom, and `ck_4` hides them from line 222 on.
- `CK_DLY` can be set from outside for tests; the value depends on every instruction between the interrupt and `ck_2`.
