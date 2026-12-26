#!/usr/bin/env python3
"""[hwlists]: the sound-DMA lists the cart built in konCePCja's RAM (saved by
tools/emuharness/hw_probe.py, MUSIC=1) = the ones the tools compiled for that
frame: the intro's levels (tools/hwintro.py), then the remix (hwmusic.py)."""
import glob
import json
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hwintro as I  # noqa: E402
import hwmusic as H  # noqa: E402

level = (I.OUT / "intro_levels.bin").read_bytes()
INTRO = len(level) // I.N
od = H.order()
regs, sid, lists, pages, kept, clips, where, stats, start, units = H.compile_all(od)
want = {k: (w0, s, w2) for k, w0, s, w2 in lists}
seq = [units[p][0] + 2 * i for p in od for i in range(units[p][3])]


def words(b):
    out = []
    for i in range(0, len(b), 2):
        w = b[i] | b[i + 1] << 8
        if w == 0x4020:
            break
        out.append(w)
    return out


def intro(f):
    lv = level[f * I.N:(f + 1) * I.N]
    return ([w for s in lv for w in (0x800 | s // 2, 0xA00 | s // 2)],
            [w for s in lv for w in (0x900 | (s + 1) // 2, 0x73F)])


def remix(f):
    w0, s, w2 = want[seq[f % len(seq)]]
    return w0, H.levels(s, kept), w2


bad, n, shift = 0, [0, 0], {}
files = sorted(glob.glob(str(H.OUT / "shots/lists_*.json")))
for fn in files:
    m = re.search(r"lists_m(\d+)_", fn)       # a music-only build: from order entry N, after 2 frames
    skip = 2 if "lists_b_" in fn else INTRO if not m else 2 - sum(units[p][3] for p in od[:int(m[1])])    # (b: the cart without the intro)
    for g, *pairs in json.load(open(fn)):
        got = []
        for b in pairs:
            b = [bytes.fromhex(x) for x in b]
            if len(b) == 2:
                f, ref = g, intro; got.append((words(b[0]), words(b[1])))
            else:
                f, ref = g - skip, remix; got.append((words(b[0]), list(b[1][0:624:2]), words(b[2])))
        # the finished one of the two pairs: this frame's or the last one's
        hit = next((d for d in (-1, 0) if f + d >= 0 and (len(b) == 3 or f + d < INTRO) and ref(f + d) in got), None)
        n[len(b) - 2] += 1
        bad += hit is None
        shift[hit] = shift.get(hit, 0) + 1
print(f"  {n[0]} intro + {n[1]} remix frames from {len(files)} places compared, {bad} differ (offsets {shift})")
print("[hwlists] VERIFIED" if all(n) and not bad else "[hwlists] DIVERGED")
sys.exit(0 if all(n) and not bad else 1)
