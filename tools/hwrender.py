"""Render the converted tune (data/cpc) offline, as audio stems per pattern:
A = PSG / SID bass, B = digidrums, C = SID melody.  An aid for comparing it
with the Amiga original by sound; needs numpy.
    stems(pattern) -> {"A": x, "B": x, "C": x} at RATE Hz"""
import bisect
import pathlib
import sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hwmusic as H  # noqa: E402

SUB = 8                                # 125 kHz = the PSG's clock / 8
RATE = 15625 * SUB // 5                # 25 kHz out
VOL = np.array([0, .0137, .0205, .0291, .0424, .0618, .0847, .1369, .1691, .2647, .3527, .4499,
                .5704, .6873, .8482, 1.0])
_n, _regs, _sid = H.load()
_clips = (H.D / "digi_clips.bin").read_bytes()
_trig = H.digi()
UNITS = H.units()


def _dec(x):                           # box filter x 2, then decimate by 5
    k = np.convolve(np.ones(5) / 5, np.ones(5) / 5)
    return np.convolve(x, k, "same")[::5]


def stems(p):
    k0, frames = UNITS[p]
    ticks = 2 * frames
    n = ticks * H.TICK * SUB
    tick = np.arange(n) // (H.TICK * SUB)
    out = {}
    noise = np.repeat(np.random.RandomState(1).randint(0, 2, n // 16 + 1), 16)[:n]
    r = [np.frombuffer(bytes(_regs[i][k0:k0 + ticks]), np.uint8).astype(int) for i in range(14)]
    for i, ch in enumerate("ABC"):
        per = np.maximum(1, r[2 * i] | (r[2 * i + 1] & 15) << 8)
        ph = np.cumsum(1.0 / per[tick]) / 2      # a tone period = 16 x per clocks
        tone = (ph % 1) < .5
        gate = (tone | ((r[7][tick] >> i & 1) == 1)) & ((noise == 1) | ((r[7][tick] >> (i + 3) & 1) == 1))
        lev = VOL[r[8 + i] & 15][tick] * gate
        line = np.zeros(ticks * H.TICK)
        if ch == "B":
            for l in range(len(line)):
                a, off, c = _trig[bisect.bisect_right(_trig, [k0 * H.TICK + l, 1 << 30, 0]) - 1]
                j = (k0 * H.TICK + l - a) // 2
                if j < c:
                    b = _clips[off + j]
                    line[l] = VOL[b >> 4 if (k0 * H.TICK + l - a) % 2 == 0 else b & 15]
            lev = np.repeat(line, SUB)
        elif any((k, ch) in _sid for k in range(k0, k0 + ticks)):
            ev = H.sid_events(k0, k0 + ticks, _sid, ch) + [(len(line), 0)]
            for (a, v), (b, _) in zip(ev, ev[1:]):
                line[a:b] = VOL[v]
            on = np.array([(k, ch) in _sid for k in range(k0, k0 + ticks)])
            lev = np.where(on[tick], np.repeat(line, SUB), lev)
        x = _dec(lev.astype(float))
        out[ch] = (x - np.convolve(x, np.ones(1251) / 1251, "same")).astype(np.float32)
    return out


if __name__ == "__main__":
    np.savez(sys.argv[1], **{f"{ch}{p}": x for p in map(int, sys.argv[2:]) for ch, x in stems(p).items()})
