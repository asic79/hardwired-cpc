# end.asm - the end credits, THE END, HARDWIRED

Seventeen texts, sixteen of them with a picture above. Each text comes apart line by line and turns into the next one while the old picture fades out and the new one in. Then THE END and HARDWIRED flash up in white and fade; last, THE END in the letters of the intro's title stays on the screen. This file is in cart page 78 from 0xEB00 on: a main program that prepares frames, and an interrupt part that shows them.

- The part in the write-up: [End credits](../WRITEUP.md#end-credits), notes in [DETAILS](../DETAILS.md)
- Converter: `tools/hwend.py`
- Siblings: [logo.asm](logo.asm.md) (before it), [ship.asm](ship.asm.md) (its unpacker and `s_cfg` are used here), [twist.asm](twist.asm.md) (the first program with this kind of line loop), [bobs.asm](bobs.asm.md) (the raster interrupt)

## How it works

**Two pages and a black one.** A page of 16 KB holds a picture (rows 0-13, mode 0) and a text (rows 15-24, mode 1). The two pages at 0xC000 and 0x0000 are used in turns: one is seen, the next one is made in the other. The block at 0x4000 stays black. The CRTC always starts there; a split screen brings in the page from line 16 on (THE END from line 40, HARDWIRED from line 32).

**A text that comes apart.** From line 136 on, 112 lines have an address and a soft scroll of their own. The raster interrupt writes them line by line in a loop of exactly 64 NOPs. A line of the screen can thus show any line of the text, from the old page or the new one, moved sideways by up to 15 pixels, or black. Nothing is drawn while a text changes.

**The ways.** The movement has 20 steps (`E_STP`) and a resting state 0. Every line has three random numbers from the converter (`e_rnd`): how far aside, how far up or down, and in which step it changes from the old text to the new. In step k the first two are multiplied by a / 10, where a goes 1, 2, .. 10, 10, .. 1. `e_ways` computes all 21 x 112 entries once, with ten small multiplication tables, and stores them in bank 7. They do not say which page is meant, only "old" or "new". `e_tab` fills that in for one step and writes the result into the table that is not in use.

**A frame at a time.** The main program puts all that changes into one block (`E_NP`: inks, text inks, split, table), sets `E_GO` and waits. The interrupt takes the block over at frame `E_NXT`. Loading, clearing, letters and unpacking are done between two pages, while the picture stands still.

**Fades.** One routine, `ep_1`, treats the three parts of every colour with a rule that `IY` points to: `en_min` (min(colour, level): up from black), `en_sub` (colour - level, not below 0: down to black), `en_max` (max(colour, level): down from white). Red, green and blue have their own levels, so THE END and HARDWIRED can lose one colour part a frame in turns (`e_steps`).

**The letters.** A text is a grid of 16 x 6 cells of 16 x 13 pixels. A letter is a 1-bit mask, cut out of a pattern that covers the whole text area. `e_cell` doubles each nibble of the mask into a mode 1 mask and combines it with the pattern's byte.

### Order of the main program

| Label | What |
|---|---|
| start | RAM part to `E_RAM`, variables cleared, texts unpacked into bank 7, `e_ways`; the logo is still on the screen |
| `eg_0` | wait for `END_T0` (all black), take over the interrupt |
| then | black page, first text, table 0 |
| `eg_3` | the first text's inks come, 15 frames |
| `eg_4` | for each of `END_N` pages: clear, text, picture, then 33 frames (`E_K` 0-32): 0-14 the old picture goes, from 15 on the split shows the new page and its picture comes; tables for steps 1-20 in frames 1-20, the resting state in frame 21 |
| `eg_10` | the last page fades, 15 frames |
| then | THE END: white two frames before `END_T1`, then 45 frames of `e_steps` |
| `eg_11` | HARDWIRED: the intro's own lists of runs, from bank 6, into the hidden page; `e_fix` corrects it |
| `eg_12` | THE END goes, 14 frames; then the white flash, 45 frames down from white, from `END_T4` on 45 frames to black |
| `eg_15` | the last picture, mode 1: 15 levels, `E_SLOW` frames each |
| `e_end` | THE END stays; the music goes on for 12 seconds (until `END_TF`), fades in 16 levels of 8 frames, and the machine halts (`ed_off`) with the picture on |

## Memory

| Address | What |
|---|---|
| 0xC000, 0x0000 | the two pages (written through the ROMs, never read back) |
| 0x4000 | the black page; only its first 6 rows are ever seen |
| bank 6 | a picture as it is unpacked; HARDWIRED's lists |
| bank 7: `E_PAT` 0x4000 | the letters' pattern, 78 lines of 64 bytes |
| bank 7: `E_GLY` 0x5380 | the letters' masks, 26 bytes each |
| bank 7: `E_CEL` 0x56C0 | 96 cells for each text |
| bank 7: `E_WAY` 0x6000 | the ways, 336 bytes a step |
| `E_MUL` 0xA000-0xAAFF | page a: v x a / 10, for v = -31 .. 31 (only `e_ways` needs it) |
| `E_TB` 0xB000-0xB2FF | the lines' tables: page 0 address high, page 1 address low, page 2 soft scroll; set 0 from 0 on, set 1 from 128 on |
| `E_RAM` 0xB300 | `e_ev`, the raster interrupt's part |
| `E_VAR` 0xB400 | variables |
| 0xB500 .. | ship.asm's RAM code: `s_cfg`, `s_dec`, `s_ret`, the stream `SH_SC` |
| `END_D` 0xF800 | in the cart page, behind the program: packed data; more in the unused ends of other pages (`HOLES` in `tools/hwend.py`) |

Variables:

| Symbol | Meaning |
|---|---|
| `E_PH` | 0 until the interrupt's first call |
| `E_GO`, `E_NXT`, `E_LAT` | a frame waits; when it is due; the most frames one came late |
| `E_H` | high byte of the hidden page: 0xC0 or 0 |
| `E_OLD`, `E_NEW` | the pages of the old and the new text as split address high bytes: 0x30 or 0 |
| `E_K`, `E_I` | counters; `E_I` also points to the next picture's inks |
| `E_PP`, `E_Q` | the next entry in `e_pgs`; a copy of its data |
| `E_PO`, `E_PN` | the old picture's inks, the new one's |
| `E_LV` | the levels: red, green, blue |
| `E_NP`, `E_NT`, `E_NR` | what waits: 16 inks and border, 3 text inks, five bytes: split line, split address (high), rows, text there?, table |
| `E_R` | the same five as they are on |
| `E_C0`, `E_CT` | inks 0-3 of the picture; the text's three |
| `E_MD` | the pictures' mode: 0, at the end 1 |
| `E_NUL` | 32 zeros: the inks of "no picture" |

## Data formats

**`e_pgs`**, 41 bytes a page: frame (2), cart page, address (2), place in the page (2), bytes a line, lines, 16 inks (2 each).

**A way**, 3 x 112 bytes: address high for each line (bits 0-1; + 0x40: the new text's page; 0x80: black), address low, soft scroll. The address counts words, as the CRTC does. The scroll byte: bit 7 the wider border, bits 4-6 the vertical scroll, bits 0-3 twice the pixels.

**`e_rnd`**: 112 bytes aside (signed), 112 up or down (signed; the last is 0), 112 step numbers.

**Runs** (`e_run`): length, distance from the last run's end + 1, bytes. Distance 0: an address (2 bytes) follows. Length + 0x80: one byte, repeated. Length 0 ends the list.

**`e_o1`, `e_o2`, `e_o3`**: the low addresses of three levels in the order they change, then the step (255 = -1, or 1).

**Events** (`e_evs`, to `E_BUF` + 1): split line; line 1: nothing; line 122: mode 1 and the text's inks; line 129 (`E_TOP` - 7): the lines. Without a text the first event leads straight to 255.

## Routines

| Routine | In | Out / changes | What it does |
|---|---|---|---|
| `END_ORG` (0xEB00) | jumped to by logo.asm, interrupts off | - | The main program |
| `e_steps` | HL inks, B frames, IX one of the `e_o1` lists, IY rule | all but HL | B frames; in each one of the three levels moves on by the step |
| `e_lev` | A | - | All three levels = A |
| `e_new` | - | A = `E_NEW` | `e_flip`; returns the split address of the page that was just made |
| `e_flip` | `E_H` | AF, C | The hidden page becomes `E_NEW`, the other one the hidden |
| `e_show` | what waits is complete | AF, HL | Sets `E_GO`, waits until the frame is taken, `E_NXT` + 1 |
| `e_clr` | H page | AF, B, HL | Clears 16 KB |
| `ed_v` | HL a sound list, C 0-17, D | AF, E, HL; D | Takes C off every volume of channels A and C in the list; D = the last one as it was |
| `ed_w` | HL, A volume, B register, C | A; HL - 2 | Writes the word before HL: that register = A - C |
| `e_unp` | A page, DE address, C bank | all | Unpacks a whole piece to 0x4000 of the bank with ship.asm's `s_dec` |
| `e_next` | `E_PP` | BC, DE, HL | Reads the next entry of `e_pgs` into `E_NXT`, `E_Q`, `E_I` |
| `e_get` | `E_Q`, `E_I` | all | Unpacks that picture and copies it, column by column, into the hidden page; `E_PN` = its inks |
| `e_down` | HL | HL, A | One line down in a page of 80 bytes a row |
| `e_run` | HL list | HL behind it | Draws a list of runs into the hidden page |
| `e_text` | A text number | all | Draws the text's letters into the hidden page |
| `e_cell` | A letter, DE pattern, HL screen | BC, DE, HL kept; IY | One letter, 4 bytes x 13 lines |
| `e_ways` | `e_rnd` | all | Makes the multiplication tables and all ways |
| `e_tab` | A step | all | That way into the table that is not in use; notes it in `E_NR` + 4 |
| `e_txi` | A level, IY rule | all; levels = A | The text's three inks to `E_NT` |
| `e_pal` | HL inks, IY rule, `E_LV` | all | 16 inks to `E_NP`, the border = ink 0 |
| `ep_1` | HL inks, DE output, B how many | HL, DE behind them | The colour loop |
| `en_do` | A colour part (low nibble), C level, IY | A | Jumps to the rule: `en_min`, `en_max`, `en_sub` |
| `e_fr` | every frame at line 255 (`wf_nc`), ASIC in, interrupts off | all | First time: black, events, 40 characters a row, register 2 = 46, start address = the black page. Then takes over what waits; in every frame the picture's inks 0-3, split, rows, mode |
| `e_ev` | raster event, HL behind its type | leaves by `bi_out` | 0: nothing; 1: `ev_md`, mode 1 and the text's inks; 2: the lines |

## Inner loop

The loop for one line, in RAM at `ev_1`. L is the index in the tables, H the page, C the lines left, E the line number for the split, D the scroll for the line that comes.

```
ev_1:   ld    b,3
        djnz  $
        ld    a,d
        ld    (ASIC_SSCR),a
        nop
        nop
        ld    a,e
        ld    (ASIC_SPLT),a
        inc   e
        ld    a,(hl)
        ld    (ASIC_SSA),a
        inc   h
        nop
        ld    a,(hl)
        ld    (ASIC_SSA + 1),a
        inc   h
        ld    d,(hl)
        dec   h
        dec   h
        inc   l
```

(the source's comments are left out)

| Instructions | NOPs | What |
|---|---|---|
| `ld b,3` / `djnz $` | 13 | wait |
| `ld a,d` / store | 5 | the scroll of the line that begins, written in the border just before it |
| 2 `nop` | 2 | place the next writes |
| `ld a,e` / store / `inc e` | 6 | the split's line |
| `ld a,(hl)` / store | 6 | address, high byte |
| `inc h` / `nop` | 2 | next page |
| `ld a,(hl)` / store | 6 | address, low byte |
| `inc h` / `ld d,(hl)` | 3 | the scroll, kept for the next turn |
| `dec h` twice / `inc l` | 3 | back to page 0, next line |
| 14 `nop`, `dec c`, `jp nz` | 18 | fill up |
| together | 64 | one line |

## The fade

When the main program wakes up after the frame's interrupt, the lists for the next frame are complete, and it has the rest of the frame to change them. It takes a level C from every volume: the 312 of the drums, and those of channels A and C where the lists set one. A steady note's volume is not in the lists again, for up to 69 frames. So the last volumes of A and C are kept (IXL, IXH), and the last two words of the drum list are replaced by a write of each. After 8 frames of silence the DMA is switched off, then `di` and `halt`. Nothing on this screen needs an interrupt.

## Interrupts and timing

- The line loop runs inside the raster interrupt, with interrupts off, for 112 lines (7,168 NOPs). The interrupt comes at line 129; the first line number is written in line 134, character 55. The wait before the loop (`ld b,51`) is counted for that.
- A split takes effect on the line after its number: E starts at `E_TOP` - 1. A line's address is written two lines before it, its scroll in the border just before it.
- The last of the 112 lines never moves and is black. Its split leads into the black page, which goes on to the end of the picture.
- `e_fr` writes inks 0-3 in every frame, because `ev_md` replaces inks 1-3 for the text.
- `e_tab` never touches the table that is being shown: it writes the other half of the pages, and `E_NR` + 4 switches with the frame.

## Self-modifying code

| Place | By | With |
|---|---|---|
| `wf_pg`, `wf_nc`, `wf_wc` (twist.asm) | main program | page 78, `e_fr`, `s_ret` |
| `bi_top` + 1 (bobs.asm) | `e_fr` | `e_ev` |
| `bi_sh` + 1 (bobs.asm) | `e_fr` | the split address for the frame |
| `sd_pg` + 1 (ship.asm's unpacker) | main program | page 78 |

## Traps

- `ev_1` is counted to the NOP. Any change must keep 64, and the place of the four writes in the line.
- `E_TOP` must be a multiple of 8: `e_ways` takes the raster of a screen line from its number in the table.
- `e_ways` runs while the logo is still on the screen. It may touch bank 7, `E_MUL` and the variables, not the buffers.
- The pages cannot be read back without switching ROMs off. All drawing here only writes.
- `E_MD` is not part of what waits: a change counts from the next frame on. The program changes it only while all is black.
- The bit pattern 0x80 / 0x40 in a way's high byte must be tested before it is used: `e_tab` shifts it left once and looks at carry and sign.
- Asserts: the RAM part ends at or below `E_VAR`, the program at or below `END_D`, the page at 0xFFFF.
