#!/usr/bin/env python3
"""The Amiga original's twist scroller -> data/twist/twist.xz for tools/hwtwist.py.
Needs puae.py's core and numpy.
    twist_data.py DISK1.adf DISK2.adf

file: "HWS1"; the statue without the ribbons, 320 x 200 words 0xRGB; the sine, 512 words;
8 patterns x 719 phases x 32 pixels (0-2) of a ribbon's line; the 719 phases' four colours;
the text's lines, 3680 bytes (pattern, 255: a gap); the captions: a count, then each change:
frame (cart time), line, first byte, bytes, the 8 lines (mode 1's inks, 4 pixels a byte)."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

MUSIC = 36                                # cart time 0 is this after "first" in main() (a frame less than in the other parts: tools/hwtwist.py's times were read so)
SINE, FONT, COLS, TEXT = 0x57216, 0x7D308, 0x530C6, 0x6B2D9     # in the second memory, 0xC00000
STRIP = (0x79D6A, 0x70022, 0x75A02, 0x7707A, 0x7169A, 0x786F2, 0x7438A, 0x72D12)
T1, T2, JUMP = 6420, 8300, 6479
BELOW, CAP, CH = 219, (1, 13, 25), 9     # the captions: 40 cart lines from here on, three rows of 9 lines


def word(b, a): return b[a] << 8 | b[a + 1]
def long(b, a): return word(b, a) << 16 | word(b, a + 2)


def write(chip, slow, statue, below):
    """the two memories during the text; the statue; {cart time: 40 x 320 colours below the field, from cart line 219}"""
    o = bytearray(b"HWS1") + statue.astype("<u2").tobytes() + struct.pack("<512H", *(word(slow, SINE + 2 * i) for i in range(512)))
    for a in STRIP:
        for d in range(0, 719 * 8, 8):
            for k in (0, 4):
                p, q = word(chip, a + d + k), word(chip, a + d + k + 2); o += bytes((p >> 15 - i & 1) | (q >> 15 - i & 1) << 1 for i in range(16))
    o += struct.pack("<2876H", *(word(slow, COLS + 2 * i) for i in range(2876)))
    s = slow[TEXT:]; s = s[:s.index(b"\xff")]; rows = bytearray()
    for c in s:
        if c >= 32:
            rows += bytes(STRIP.index(p) if (p := long(slow, FONT + (c - 32) * 184 + 4 * i)) else 255 for i in range(46))
    o += rows; assert len(rows) == 3680
    ink = lambda q: np.select([(q >> 4 & 15) < 4, (q >> 4 & 15) < 9, (q >> 4 & 15) < 13], [0, 1, 2], 3).astype(np.uint8)
    ev = []; old = np.zeros((40, 320), np.uint8)
    for t in sorted(below):
        new = ink(below[t])
        if t < JUMP:                       # (the title is a line higher until it is all there)
            new = np.roll(new, 1, 0)
        for y in CAP:
            w = np.where((new[y:y + CH] != old[y:y + CH]).any(0))[0]
            if len(w):
                a, b = w[0] // 4, w[-1] // 4 + 1; ev.append(struct.pack("<HBBB", t, y + BELOW, a, b - a) + new[y:y + CH, 4 * a:4 * b].tobytes())
        old = new
    o += struct.pack("<H", len(ev)) + b"".join(ev)
    p = ROOT / "data/twist"; p.mkdir(exist_ok=True); (p / "twist.xz").write_bytes(lzma.compress(bytes(o), preset=9))
    print(f"data/twist/twist.xz: {len(ev)} changes of the captions, {len(o)} bytes, packed {(p / 'twist.xz').stat().st_size}")


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"), work=str(ROOT / "cache/puae/run_twist"))
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    a.run(2000); first, black, shots, below = None, 0, [], {}
    for f in range(2000, 16000):
        a.run(1)
        if first is None:                  # (as credits_frames.py: after a long black)
            if not a.rgb()[..., :3].any():
                black += 1
            elif black > 20 and f > 4000:
                first = f
            continue
        t = f - first + MUSIC
        if t < T1:
            continue
        im = (a.rgb()[..., :3] >> 4).astype(np.uint16); q = im[..., 0] << 8 | im[..., 1] << 4 | im[..., 2]
        below[t] = q[13 + BELOW:53 + BELOW, 20:340].copy()
        if t == 6697:
            (_, n, p), (_, m, q) = a.maps[:2]; chip, slow = C.string_at(p, n), C.string_at(q, m)
        if 6610 <= t < 8240 and t % 23 == 0:
            shots.append(q[21:221, 20:340].copy())
        if t == T2:
            break
    write(chip, slow, statue(np.array(shots)), below)


def statue(s):
    """The colour each pixel has most often"""
    best = s[0].copy(); n = np.zeros(best.shape, int)
    for x in s:
        c = (s == x).sum(0); m = c > n; best[m] = x[m]; n[m] = c[m]
    return best


if __name__ == "__main__":
    main()
