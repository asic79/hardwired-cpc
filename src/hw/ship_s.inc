; ship_s.inc - where the ship's drawing (cubedraw.inc with LIGHT, SHIP) has its things.  The RAM under the kernel's ROM shows lines 200-255 of two pictures in turn in the first 0x460 bytes
; of every 0x800; the rest is free: the code, what is only read there (the ROMs are off then; writes always get to the RAM)
SH_C1   equ   0x0460              ; c_tabs, c_shape, the edges
SH_C2   equ   0x0C60              ; the runs
SH_T    equ   0x1500              ; c_lut, c_nul: a page each
C_ADR   equ   0x1D00              ; the pairs' addresses: a page low, a page high
C_PTP   equ   0x1F                ; the new shape's points and edges
C_TAB   equ   0xA000              ; three sets of 7 pages: the new shape's, what buffer 0 and buffer 1 show; they change roles
C_PTS   equ   0xBF00              ; the points
C_BUF   equ   0x9FD0              ; 0, 1
C_SN    equ   0x9FD1              ; the sets' pages: the new one's
C_Y0    equ   0x9FD2              ; the run: first pair, behind the last
C_Y1    equ   0x9FD3
C_PN    equ   0x9FD4              ; the next bands of both
C_PO    equ   0x9FD6
C_SO    equ   0x9FDA              ; the buffer's old set
C_SB    equ   0x9FDC              ; buffer 0's, buffer 1's (even)
C_LN    equ   0x9FDE              ; the next edges of the new and old order
C_LO    equ   0x9FE0
C_RN    equ   0x9FE2              ; and how many come after them
C_RO    equ   0x9FE3
C_PGN   equ   0x9FE4              ; the bands' pages: the new shape's, the buffer's old one's, buffer 0's, buffer 1's
C_PGO   equ   0x9FE5
C_PGB   equ   0x9FE6
C_ED    equ   0x9FE8              ; where the edges are in their page
C_PG0   equ   0xBC                ; the three pages
