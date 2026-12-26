#!/usr/bin/env python3
"""[hwintro]: data/intro/intro.wav (the Amiga intro's sound, 156 samples a
frame) -> build/intro.bin, the stream src/hw/intro.inc plays: 4-bit
differences drive a level 0-30, level n = volume n / 2 on A and C, (n + 1) / 2
on B.  Every channel carries the whole sound, so neither the mix (A + B left,
C + B right, B's weight unknown on real machines) nor C's one-line delay
matters.  (Trading volume between channels gives finer levels on paper and
noise in a real mix.)  The PSG's steps are fine only at low volumes: the
centre level follows the loudness, slowly enough not to be heard.
Packed without loss: a byte stands for a run of 1-8 differences, from one
dictionary of 256 (runs(): byte pairs joined, then the least useful dropped; every
frame is cut into the fewest runs).
  intro.bin: the dictionary, RAM IR on: the runs' addresses (low, high page), the
  same for the second table of differences, then the runs: the low byte of a
  place in the player's LDI chain, the differences.  Then the frames: how many bytes, the
  addresses' page, the bytes; a 0: the next page.
build/introlev.bin: level -> volume of A and C (256), of B (256).
build/intro_cost.bin: NOPs of a frame's unpacking (words), for hwshow.py."""
import array
import collections
import math
import pathlib
import struct
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "build"
VOL = [0, .0137, .0205, .0291, .0424, .0618, .0847, .1369, .1691, .2647, .3527, .4499,
       .5704, .6873, .8482, 1.0]       # the AY's volume curve
LEVELS = 31
D = [list(range(-8, 8)),
     [-14, -11, -8, -6, -4, -3, -2, -1, 0, 1, 2, 3, 5, 7, 10, 13]]
N, PAGE, BLOCK, BEAM = 156, 0x4000, 78, 5
IT_PAGE = 0x3D                         # introlev.bin's page in the kernel
IR, CHAIN, RUN = 0x9000, 32, 8         # the dictionary in RAM; the LDI chain's low byte (intro.inc), its length
# a speaker's sum by level
SUM = [(VOL[s // 2] + VOL[(s + 1) // 2]) / 2 for s in range(LEVELS)]


def targets():
    """(the sound scaled, the wanted output 0..1 with the sliding centre)"""
    w = wave.open(str(ROOT / "data/intro/intro.wav"))
    x = array.array("h", w.readframes(w.getnframes()))
    s = sorted(map(abs, x)); top = s[int(len(s) * .9998)]
    x = [v / top for v in x]
    pk = [max(max(-v, .6 * v) for v in x[i:i + BLOCK]) for i in range(0, len(x), BLOCK)]
    w1 = 5                             # +- 50 ms of peaks, then smoothed
    mx = [max(pk[max(0, i - w1):i + w1 + 1]) for i in range(len(pk))]
    h = [math.sin(math.pi * (i + 1) / (2 * w1 + 2)) ** 2 for i in range(2 * w1 + 1)]
    t = sum(h)
    sm = [max(.04, sum(h[j] * mx[min(len(mx) - 1, max(0, i + j - w1))] for j in range(2 * w1 + 1)) / t)
          for i in range(len(mx))] + [0]
    y = []
    for i, v in enumerate(x):
        b, f = divmod(i, BLOCK)
        y.append(sm[b] + (sm[b + 1] - sm[b]) * f / BLOCK + v)
    g = .95 / max(y); n = len(y); up, down = 2 * N, 4 * N
    for i in range(up):                # from and to silence without a click
        y[i] *= i / up
    for i in range(down):
        y[n - 1 - i] *= max(0, (i - N) / (down - N))
    return [v * g for v in x], [max(0, v * g) for v in y]


def encode():
    x, y = targets()
    data, state, used, out = [], 0, [0] * len(D), []
    for f in range(len(y) // N):
        best = None
        for g, d in enumerate(D):
            beam = [(0.0, state, None)]
            for t in y[f * N:(f + 1) * N]:
                new = {}
                for c, s, h in beam:
                    for k, v in enumerate(d):
                        z = s + v
                        if 0 <= z < LEVELS:
                            e = c + (SUM[z] - t) ** 2
                            if z not in new or e < new[z][0]:
                                new[z] = (e, z, (k, z, h))
                beam = sorted(new.values(), key=lambda q: q[0])[:BEAM]
                if best and beam[0][0] >= best[0]:
                    break
            else:
                best = (beam[0][0], g, beam[0][2])
        _, g, h = best
        q, tr = [], []
        while h:
            q.append(h[0]); tr.append(h[1]); h = h[2]
        q.reverse(); tr.reverse()
        state = tr[-1]; used[g] += 1; out += tr
        data.append((g, q))
    return x, y, out, data, used


# ---- the packing
def cut(q, words):
    """q as the fewest words."""
    n = len(q); best, to = [0] * (n + 1), [0] * n
    for i in range(n - 1, -1, -1):
        best[i], to[i] = min((1 + best[j], -j) for j in range(i + 1, min(n, i + RUN) + 1) if q[i:j] in words)
    out, i = [], 0
    while i < n:
        out.append(q[i:-to[i]]); i = -to[i]
    return out


def runs(frames, extra=130):
    """-> 256 runs that cut the frames into few."""
    x = [v for q in frames for v in (*q, -1)]; word = {i: bytes((i,)) for i in range(16)}
    after, before = list(range(1, len(x) + 1)), list(range(-1, len(x) - 1)); at = collections.defaultdict(set)
    for i in range(len(x) - 1):
        if x[i] >= 0 and x[i + 1] >= 0:
            at[x[i], x[i + 1]].add(i)
    while len(word) < 256 + extra:
        a, b = max((p for p in at if len(word[p[0]] + word[p[1]]) <= RUN), key=lambda p: (len(at[p]), p)); new = len(word)
        word[new] = word[a] + word[b]
        for i in sorted(at.pop((a, b))):
            j = after[i]
            if x[i] != a or j >= len(x) or x[j] != b:
                continue
            h, k = before[i], after[j]
            if h >= 0 and x[h] >= 0:
                at[x[h], a].discard(h); at[x[h], new].add(h)
            if k < len(x) and x[k] >= 0:
                at[b, x[k]].discard(j); at[new, x[k]].add(i)
            x[i], x[j] = new, -2; after[i] = k
            if k < len(x):
                before[k] = i
    words = set(word.values())
    while len(words) > 256:
        n = collections.Counter(w for q in frames for w in cut(q, words))
        words -= set(sorted((w for w in words if len(w) > 1), key=lambda w: (n[w] * (len(w) - 1), w))[:min(40, len(words) - 256)])
    return sorted(words)


def pack(frames):
    """[(table, 156 differences)] -> intro.bin, NOPs a frame."""
    w = runs([bytes(q) for _, q in frames]); no = {v: i for i, v in enumerate(w)}; words = set(w)
    ram, text = bytearray(1024), bytearray()
    for g, d in enumerate(D):
        for i, v in enumerate(w):
            a = IR + 1024 + len(text); ram[512 * g + i], ram[512 * g + 256 + i] = a & 255, a >> 8
            text += bytes((CHAIN + 2 * (RUN - len(v)),)) + bytes(d[k] & 255 for k in v)
    ram += text; out, cost = bytearray(ram), []
    for g, q in frames:
        c = cut(bytes(q), words); r = bytes((len(c), (IR >> 8) + 2 * g)) + bytes(no[v] for v in c)
        if len(out) % PAGE + len(r) + 1 > PAGE:
            out += bytes(-len(out) % PAGE)
        out += r; cost.append(60 + 28 * len(c) + 5 * N)
    return bytes(out), len(ram), cost, w


def unpack(data, first, n):
    """As intro.inc does it -> [156 differences] of n frames."""
    ram = data[:first]; p, out = first, []
    for _ in range(n):
        if p % PAGE == 0 or not data[p]:
            p = -(-p // PAGE) * PAGE
        c, page = data[p], (data[p + 1] << 8) - IR; q = bytearray()
        for v in data[p + 2:p + 2 + c]:
            a = (ram[page + v] | ram[page + 256 + v] << 8) - IR; l = RUN - (ram[a] - CHAIN) // 2; q += ram[a + 1:a + 1 + l]
        out.append([v - 256 if v > 127 else v for v in q]); p += 2 + c
    return out


def main():
    x, y, out, frames, used = encode()
    OUT.mkdir(exist_ok=True)
    data, first, cost, words = pack(frames)
    (OUT / "intro_cost.bin").write_bytes(struct.pack(f"<{len(cost)}H", *cost))
    same = unpack(data, first, len(frames)) == [[D[g][k] for k in q] for g, q in frames]
    assert first <= 0x1400 and len(words) == 256
    (OUT / "intro.bin").write_bytes(data)
    (OUT / "intro_levels.bin").write_bytes(bytes(out))
    lev = [min(s, LEVELS - 1) for s in range(256)]
    (OUT / "introlev.bin").write_bytes(
        bytes(s // 2 for s in lev) + bytes((s + 1) // 2 for s in lev))
    (OUT / "intro_n.inc").write_text(f"INTRO_N equ   {len(x) // N}\nIT_PAGE equ   {IT_PAGE}\nIR      equ   {IR}\nIR_N    equ   {first}\nI_CHAIN equ   {CHAIN}\n")
    r = []
    for i in range(4 * N, len(x) - 5 * N, 10 * N):   # by 0.2 s
        r.append(10 * math.log10(sum(v * v for v in x[i:i + 10 * N])
                                 / sum((SUM[s] - t) ** 2 for s, t in zip(out[i:i + 10 * N], y[i:]))))
    r.sort(); half, low = r[len(r) // 2], r[len(r) // 10]
    print(f"  intro: {len(x) // N} frames, {-(-len(data) // PAGE)} pages; frames by table {used}; "
          f"signal / noise by 0.2 s: median {half:.1f} dB, worst tenth {low:.1f} dB")
    print(f"  packed: {sum(map(len, frames and [q for _, q in frames])) // 2} -> {len(data)} bytes, the same back: {same}; {min(cost)}-{max(cost)} NOPs a frame, {sum(cost) // len(cost)} on average")
    ok = low > 12 and same
    print("[hwintro] VERIFIED" if ok else "[hwintro] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
