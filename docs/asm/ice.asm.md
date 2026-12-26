# ice.asm - the vector ice: main program and frame work

A blue plane flies in and fills a field. A caption appears, and the letters TSL, seen through layers of glass, rise out of the field, turn faster and faster and sink. This file is the frame around it: it starts the part, decides which picture is calculated when, shows the pictures at their times and sets the inks. The work is in three includes: [iceplane.inc](iceplane.inc.md) draws the plane, [icecalc.inc](icecalc.inc.md) calculates a picture of the letters, [icerec.inc](icerec.inc.md) records its changes and replays them. See [Vector ice](../WRITEUP.md#vector-ice); data and model: [hwice.py](../../tools/hwice.py).

## How it works

A picture of the letters is about 13 frames of work, but at the end one is shown in every frame. So calculating and showing are separate:

1. **Ahead.** The main program calculates the pictures in order. After each one, the bytes that changed go into a stream in spare RAM (up to 57 KB).
2. **Replay.** The frame's work after the music (`i_work`) plays the next picture from the stream when its time has come.
3. **Loop.** A turn is 30 pictures, because the letters look the same upside down. The first turn is recorded while it is shown. All later turns replay the same part of the stream: at the end of a turn the read place is set back to `I_LA`, `I_LP`. This works because the first picture of a turn is stored as a change from the last one of the rise, which looks like the last one of a turn.

The pictures by number (`I_JOB` when calculated, `I_POS` when shown):

| Number | What | Step of the turn | Height of the walls |
|---|---|---|---|
| 0-10 | the rise | 45 | 1-11 |
| 11-40 | a turn, shown `ICE_TURNS` times | 16-45 | 11 |
| 41-51 | the sinking | 45 | 10-0 (0: an empty field) |

The rise comes packed from the cart. The recorder made that data too. This gives the calculation of the first turn a lead. Picture 10 is calculated all the same, because `I_PIC` must hold it before picture 11 can be compared with it; its stream bytes are dropped.

The stream's memory is a ring, so the writer has to wait for the reader in two places: from picture 34 on it writes over the rise, so the first turn must have begun (`I_POS` at least 12). From picture 41 on it writes on behind the turn, so the last turn must be running (`I_TURN` = 1) and be 8 pictures on (`I_POS` at least 20).

**The screen.** The picture is at 0xC000, in the RAM under this cart page: the CPU can write it but reads the cart there. So nothing in the part reads the screen. While the plane flies, mode 1 shows it. When it fills the field, the event list changes: the caption in mode 1 at the top, the letters' field in mode 0 below, reached by a split at line 120. The plane's bytes 0xF0 (pen 1 in mode 1) are pen 5 in mode 0; pen 5 is blue until `i_clr` has cleared the field to pen 0, which is blue too. So the change cannot be seen.

## Memory

| Address / symbol | Size | What |
|---|---|---|
| 0xC000 (reads) | - | code and data, cart page 77 (`ICE_PAGE`) |
| `I_BASE` = 0xC000 (writes) | 16 KB | the screen |
| `I_CAPA` = `I_BASE` + 1204 | | the caption's place |
| `I_OUTL` = 0x6000 | 2 KB | the plane's lines, two sets of 4 pages |
| `I_CAP` = 0x6800 | 78 x 71 | the caption, unpacked, until it is on the screen |
| 0x4000-0x5FFF | | columns and squares of `icecalc.inc`, a small piece of the stream |
| 0x8C00-0x8FFF, 0x9500-0x958F | | tables, points, variables of the includes |
| `I_RAM` = 0x9600 | at most a page | raster events, the way into `i_work`, variables (`ir_c` to `ir_e`) |
| `I_PIC` = 0x9FD0 | 52 x 112 | the picture that was calculated last |
| `I_CHG` = 0xBC00 | 0x370 | map of the changed bytes |
| banks 0xC6, 0xC7; 0x6000-0x7FFF of 0xC4, 0xC5, 0xC0 | | the stream |
| 0x9DFE | | top of the main program's stack |

Variables in `I_RAM`:

| Name | What |
|---|---|
| `I_RDY` | the memory is ready, `i_work` may run |
| `I_PH` | 0: the start, 1: the plane, 2: the letters |
| `I_BUSY` | `i_work` is running: it is not entered twice |
| `I_CLR`, `I_CPY`, `I_FAD` | steps of the field's clearing, caption lines copied, the caption's brightness 0-16 |
| `I_JOB`, `I_DONE` | the picture being calculated; how many are ready |
| `I_POS`, `I_NEW` | the next picture to show |
| `I_LATE` | counts frames in which a picture was not ready; only written |
| `I_TURN` | turns left |
| `I_LA`, `I_LP` | piece and address in the stream where the turn begins |
| `I_NXT`, `I_DUR`, `I_ONES` | time of the next picture, place in `i_dur`, how many one-frame steps are left |
| `I_QP` .. `I_QIX` | the plane's, see [iceplane.inc](iceplane.inc.md) |

## Data formats

- **`i_dur`**, frames from picture to picture, a byte each. 0 is followed by a word n: n steps of one frame. 255: the last picture has been shown.
- **An event** (`i_evq`: the plane, `i_evl`: the letters): 2, low byte of its entry in `I_RAM`, 0, 0, 0, line of the next event; 0 after the one for line 255.
- **An entry** (`I_K0` .. `I_K4`): 0x80 + mode, four inks (pens 0-3; pen 0 is the border too), 1 = pens 4-15 all get the field's blue.
- **`i_fade`**: 9 brightness steps of 3 inks. **`i_inks`**: the 16 shades.

## Routines

### In the page

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `i_go` | - | - | Entry from hand.asm at 0xC000. Hooks, clearing, caption, tables, the rise; then the loop `ia_1` over the pictures 10-51 |
| `i_end` | - | - | Waits for time 17515 and starts page 78 (cubes.asm) |
| `i_zero` | HL = address, DE = bytes, a multiple of 8 | A, BC, DE, HL | Clears memory |
| `i_fr` | frame interrupt, line 255, ASIC at 0x4000, interrupts off | A, BC, DE, HL | Inks, mode, the change from the plane to the letters |
| `if_cr` | HL = CRTC start address | BC | Writes R12, R13 |
| `i_work` | from `i_stub`, interrupts on | all | The frame's work after the music, guarded by `I_BUSY` |
| `iw_0` | - | all | What `i_work` calls: the plane, or clearing, or the caption, or the next picture |
| `i_clr` | A = `I_CLR` | A, BC, DE, HL | Two steps of clearing the field: 120 bytes in each of the 8 line blocks a step, 10 steps |
| `i_cpy` | `I_CPY` | A, BC, DE, HL | 13 lines of the caption a frame, 78 in all; also clears the plane's bytes at both sides |

### In RAM (`I_RAM`)

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `i_ev` | HL behind the event's type | to `bi_out` | Raster event: mode, border, pens 0-3, perhaps pens 4-15 |
| `i_stub` | the hook after the music | to `i_work` | Clears `W_MB`: from here on the next frame may interrupt this one. Maps this page |
| `i_out` | | | The end of the interrupts: SP from `G_ISP`, `pop af`, `ei`, `ret` |

## Interrupts and timing

- **Three levels.** The main program calculates. The frame interrupt interrupts it, makes the music and then runs `i_work` with interrupts on. Raster events interrupt both. If `i_work` takes too long, the next frame's interrupt comes on top; `I_BUSY` then keeps the second `i_work` out.
- **Events with the plane:** black until line 30, the plane to 231, black to 255. `i_fr` changes two bytes in the list. From time 16027 on the third event shows the plane too. From `ICE_TF` - 7 on the plane's first line is 118.
- **Events with the letters:** black to 22, caption to 103, black to 118, the field in mode 0 to 235, then plain blue.
- The split's line is 119, its start address is 0x3000 (0xC000): set once in `E_BUF` + 1 and `bi_sh` + 1.
- `i_ev` waits a little before it writes the inks, so that they change where no line is shown.
- The change to the letters needs both: time `ICE_TF`, and the plane's last picture completely drawn.
- If a picture is due but not ready, nothing is shown, `I_LATE` counts, and the next frame tries again.

## Self-modifying code

| Operand | Patched by | With |
|---|---|---|
| `bi_top` (bobs.asm) | `i_go` | `jp i_ev`; cubes.asm and light.asm later change only the address |
| `bi_sh` + 1 | `i_go` | 0x30, the split's address, high byte |
| `wf_pg`, `wf_nc`, `wf_wc`, `w_out` + 1 (twist.asm) | `i_go` | page 77, `i_fr`, `i_stub`, `i_out` |
| `I_K1` + 3 | `i_go` | the plane's ink, when the memory is clear |
| `I_K2` + 3 | `i_fr` | the caption's three inks |
| `E_BUF` + 7, `E_BUF` + 15 | `i_fr` | the events' line and kind |

## Traps

- The hooks and `w_out` must be this part's own *before* memory is cleared: the last part's way out lies where `I_PIC` goes.
- Never read the screen: 0xC000 reads the cart. With `I_TEST` defined, `I_BASE` is 0 so that a test can look at it.
- `bank_in` is always preceded by a write to `S_CFG`, or the frame interrupt puts back the wrong bank.
- Events and entries are found by low bytes: all of `I_RAM` must fit into a page (`assert`).
- `i_zero` counts in eights: another length would not end.
- `I_CLRN` must be even, because `i_clr` does two steps a call.
- The cubes' table lies in this cart page from offset 0x3B70 on (`CUB_S`), so the code and data here must end below it.
