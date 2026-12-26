#!/usr/bin/env python3
"""The Amiga original's credits, straight from the emulator's frame buffer ->
data/credits/credits.xz for tools/hwcred.py: where every line of text is in
every 50 Hz frame, and how it looks there (its gleam is a texture that stays
still on the screen, so the look depends only on the height).  Every frame is
put together again from that and compared.  Needs puae.py's core and numpy.
    credits_frames.py DISK1.adf DISK2.adf

file: "HWC1", then per group (coders, graphics, music): frames before the
first (from the music's start), frames, colours, lines; the colours; per line
height, left, images; per image its y and its pens (304 wide); then the frames,
an int16 y a line (0 = the top of the 256 lines shown, 999 = not there)."""
import ctypes as C
import lzma
import struct
import sys
import numpy as np
from puae import Amiga, ROOT

TOP, BOT, X0, W = 18, 274, 28, 304     # the picture in the emulator's frame
MUSIC = 37                             # frames from the music's start to the first pixel
GONE = 999


def grab():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled", puae_crop="disabled"),
              work=str(ROOT / "cache/puae/run_credits"))
    L = a.lib
    L.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)      # to the intro, as intro_frames.py
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    out, black = [], 0
    for f in range(9000):
        a.run(1)
        if f < 2600:
            continue
        p = (a.rgb()[..., :3] >> 4).astype(np.uint16); p = p[..., 0] << 8 | p[..., 1] << 4 | p[..., 2]
        if not p.any():
            black += 1
            if out:
                out.append(p)
        elif out or black > 500:
            if not out:
                print("first line in frame", f)
            out.append(p)
        if len(out) >= 960:
            return out
    raise SystemExit("credits_frames: no credits seen")


def main():
    fr = grab()
    full = [p.any() for p in fr]
    groups, a = [], None
    for f, v in enumerate(full + [False]):
        if v and a is None:
            a = f
        elif not v and a is not None:
            groups.append((a, f)); a = None
    if len(groups) != 3:
        raise SystemExit(f"credits_frames: groups {groups}")
    blob = b"HWC1"
    for a, b in groups:
        n = {}
        for f in range(a, b):              # the settled picture: the one that stays longest
            n.setdefault(fr[f].tobytes(), []).append(f)
        ref = fr[max(n.values(), key=len)[0]]
        r = np.where(ref.any(1))[0]; cut = np.where(np.diff(r) > 1)[0]
        seg = list(zip([r[0], *r[cut + 1]], [*r[cut], r[-1]]))
        pal = np.unique(np.concatenate([np.unique(fr[f]) for f in range(a, b)]))
        assert pal[0] == 0 and len(pal) == 8
        M = [ref[y:z + 1] != 0 for y, z in seg]
        looks, pos = [{} for _ in M], {}
        order = [max(n.values(), key=len)[0]]
        s = order[0]
        for f in list(range(s, b)) + list(range(s - 1, a - 1, -1)):
            m = fr[f] != 0; left = m.copy(); row = []
            before = pos.get(f - 1 if f > s else f + 1, [int(y) for y, _ in seg])
            before2 = pos.get(f - 2 if f > s else f + 2, before)
            for k, t in enumerate(M):
                h, cand = len(t), []
                for y in range(TOP - h + 1, BOT):
                    y0, y1 = max(y, TOP), min(y + h, BOT)
                    if (m[y0:y1] == t[y0 - y:y1 - y]).all() and m[y0:y1].any():
                        cand.append(y)
                guess = 2 * before[k] - before2[k] if GONE not in (before[k], before2[k]) else GONE
                y = min(cand, key=lambda q: abs(q - guess)) if cand and guess != GONE else GONE
                if y != GONE:
                    y0, y1 = max(y, TOP), min(y + h, BOT); left[y0:y1] = False
                    if y0 == y and y1 == y + h:
                        im = np.searchsorted(pal, fr[f][y:y + h, X0:X0 + W]).astype(np.uint8)
                        old = looks[k].setdefault(y, im)
                        if (old != im).any():
                            raise SystemExit(f"credits_frames: line {k} looks different at {y} in frame {f}")
                row.append(y)
            if left.any():
                raise SystemExit(f"credits_frames: frame {f}: something else in rows {np.where(left.any(1))[0]} {row}")
            pos[f] = row
        blob += struct.pack("<HHBB", a + MUSIC, b - a, len(pal), len(M)) + pal.astype("<u2").tobytes()
        for k, t in enumerate(M):
            blob += struct.pack("<BB", len(t), len(looks[k]))
            for y in sorted(looks[k]):
                blob += struct.pack("<h", y - TOP) + looks[k][y].tobytes()
        for f in range(a, b):
            blob += struct.pack(f"<{len(M)}h", *(y - TOP if y != GONE else GONE for y in pos[f]))
        print(f"frames {a + MUSIC}-{b + MUSIC - 1}: {len(M)} lines, {[len(x) for x in looks]} looks")
    out = ROOT / "data/credits/credits.xz"
    out.write_bytes(lzma.compress(blob, preset=9 | lzma.PRESET_EXTREME))
    print(out.name, len(blob), "->", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
