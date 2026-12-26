; plus.inc - CPC Plus / GX4000 constants; no code - the
; helpers are src/plus_lib.inc (include it where the code may go).
; Facts verified on a GX4000 and in konCePCja / AceDL / MAME in the project
; this code comes from; see docs/CPC-PLUS-NOTES.md.

; ---- Gate Array (port 0x7Fxx)
GA_PORT         equ   0x7F00
GA_MODE1_LO     equ   0x89        ; mode 1, lower ROM on, upper ROM off
GA_MODE1_LOUP   equ   0x81        ; mode 1, lower ROM on, upper ROM on
; RAM configuration (needs 128 KB): 0xC0 + n, e.g. 0xC4 = bank 4 at 0x4000

; ---- RMR2 (written through the Gate Array port, ASIC unlocked):
; 0b101LLPPP - PPP = the cart page (0-7) for the lower ROM, LL = where:
; 00 = 0x0000, 01 = 0x4000, 10 = 0x8000, 11 = 0x0000 AND the ASIC register
; page visible at 0x4000-0x7FFF.
RMR2_P0_ASIC    equ   0xB8        ; cart page 0 at 0x0000, ASIC page at 0x4000
RMR2_P0         equ   0xA0        ; cart page 0 at 0x0000, RAM at 0x4000

; ---- Upper ROM select (port 0xDFxx): 0x80 + cart page (0-31) puts that
; page at 0xC000 when the Gate Array's upper ROM is enabled (reads only -
; writes go to the RAM underneath).
UROM_PORT       equ   0xDF00

; ---- ASIC register page (visible at 0x4000 with RMR2 LL = 11)
ASIC_SPRRAM     equ   0x4000      ; 16 sprites x 256 bytes, one pixel a byte
                                  ; (only the low nibble is kept: pen 0-15)
ASIC_SPR        equ   0x6000      ; sprite n at 0x6000 + 8n: X word, Y word,
                                  ; +4 magnification (0 = off)
ASIC_PAL        equ   0x6400      ; inks 0-15, 2 bytes each: lo = red<<4 |
                                  ; blue, hi = green (12-bit colour)
ASIC_BORDER     equ   0x6420      ; the border ink (2 bytes)
ASIC_SPRPAL     equ   0x6422      ; sprite pens 1-15 (pen 0 is transparent)
ASIC_PRI        equ   0x6800      ; programmable raster interrupt line (0 =
                                  ; off: the Gate Array's 300 Hz interrupts)
ASIC_SPLT       equ   0x6801      ; split-screen line
ASIC_SSA        equ   0x6802      ; split start address (hi, lo)
ASIC_SSCR       equ   0x6804      ; soft scroll
ASIC_IVR        equ   0x6805      ; interrupt vector; bit 0 = 0: DMA
                                  ; interrupts cleared by the acknowledge
ASIC_DMA0       equ   0x6C00      ; DMA channel 0 list address (lo, hi),
                                  ; +2 prescaler; channels 1 / 2 at +4 / +8
ASIC_DCSR       equ   0x6C0F      ; DMA control / status

; sprite magnification byte: (X << 2) | Y, each 1 = x1, 2 = x2, 3 = x4.
; X counts mode-2 pixels (640 across), Y scan lines; e.g. 0x09 = X x2 Y x1
SPR_X1Y1        equ   0x05
SPR_X2Y1        equ   0x09
SPR_X2Y2        equ   0x0A
SPR_X4Y1        equ   0x0D
SPR_X4Y2        equ   0x0E

