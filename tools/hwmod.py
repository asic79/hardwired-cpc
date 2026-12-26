#!/usr/bin/env python3
"""The Amiga module "global trash 3 v2" as the demo plays it, for hwmusic.py:
the 19 patterns the conversion (data/cpc) has no entry for are rebuilt note by
note out of the converted ones, so the cart plays the demo's own order 1:1.
 - A melodic note = the same note (instrument, period) of a converted pattern,
   tick by tick (pitch, level, SID duty); see VOICES for who plays it.
 - The drums are single shots at the full rate, one a step: whatever sounds
   from one hit to the next (kick + hat, snare + hat + what still rings) is
   one clip, used again wherever that step comes back; the delivered clip where
   the tune has the very same.  No sample is left out, cut or put on the PSG.
   (The names mislead: 17 is the kick, 3 and 15 snares, 18 and 28 closed hats,
   4 the open hat; 8, 9, 13, 30 low, long cymbals.)
module: data/amiga/global_trash_3_v2.mod (dumped from the running demo)."""
import collections
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOD = (ROOT / "data/amiga/global_trash_3_v2.mod").read_bytes()
NP = 64
DRUMS = {3, 4, 5, 6, 7, 8, 9, 12, 13, 15, 16, 17, 18, 28, 30}
PAULA = 3546895
VOL = [0, .0137, .0205, .0291, .0424, .0618, .0847, .1369, .1691, .2647, .3527, .4499, .5704, .6873, .8482, 1.0]
# Hz x period / 1000 a converted instrument may have (its octaves)
RATIO = {1: (112, 56, 28, 14), 22: (28, 14, 56, 112), 23: (24.9, 12.45), 24: (49.8, 24.9, 12.45), 25: (12, 56, 141)}
# pattern: (channel of voice A, of voice C, converted patterns whose sound to prefer)
VOICES = {1: (0, 3, (53, 54)), 2: (1, None, (61, 0)), 3: (0, None, (53, 54)), 4: (0, 3, (59, 0)), 5: (None, 2, (52, 54)),
          8: (0, None, (53, 54)), 9: (0, 2, (0, 59)), 19: (0, 2, (23, 24)), 26: (0, 2, (25, 23)), 28: (0, 2, (23, 24)),
          34: (None, 2, (52, 54)), 35: (None, 2, (52, 54)), 36: (None, 2, (52, 54)), 43: (1, 2, (61,)),
          46: (0, 2, (40, 27)), 47: (3, 0, (57, 27)), 48: (0, None, (53, 0)), 49: (0, None, (53, 0)), 50: (3, 0, (57, 27))}


def cell(p, y, k):
    x = MOD[1084 + p * 1024 + y * 16 + k * 4:][:4]
    return (x[0] & 0xF0) | (x[2] >> 4), ((x[0] & 15) << 8) | x[1], x[2] & 15, x[3]


def samples():
    s, off = {}, 1084 + NP * 1024
    for i in range(31):
        b = MOD[20 + 30 * i:50 + 30 * i]
        n = int.from_bytes(b[22:24], "big") * 2
        s[i + 1] = (MOD[off:off + n], b[25], int.from_bytes(b[26:28], "big") * 2, int.from_bytes(b[28:30], "big") * 2)
        off += n
    return s


SMP = samples()


def walk(patterns, speed=2):
    """The player, by 100 Hz ticks: [(index in patterns, row, 4 x (instrument,
    period, arpeggio, volume, ticks since the note))]."""
    ch = [(0, 0, 0, 0, 0)] * 4
    out = []
    for n, p in enumerate(patterns):
        for y in range(64):
            row = [cell(p, y, k) for k in range(4)]
            for i, per, fx, a in row:
                if fx == 15 and 0 < a < 32:
                    speed = a
            for k, (i, per, fx, a) in enumerate(row):
                ci, cp, _, cv, age = ch[k]
                if i:
                    cv = SMP[i][1] if i in SMP else 0
                if per and fx not in (3, 5):
                    ci, cp, age = i or ci, per, 0
                if fx == 12:
                    cv = min(a, 64)
                ch[k] = (ci, cp, a if fx == 0 else 0, cv, age)
            for _ in range(2 * speed):
                out.append((n, y, tuple(ch)))
                ch = [(i, q, r, v, a + 1) for i, q, r, v, a in ch]
            if any(c[2] in (11, 13) for c in row):
                break
    return out


def ringing(c):
    """A drum channel's state, None when it is silent."""
    i, per, _, v, age = c
    if i not in DRUMS or not per or not v or not SMP[i][0]:
        return None
    d, _, _, ll = SMP[i]
    if ll <= 2 and age * PAULA / per / 100 >= len(d):
        return None
    return i, per, v, age


def drums(c4):
    return tuple(sorted(x for x in map(ringing, c4) if x))


LOOP = 4                               # rows after which a long loop starts again
GAIN = {8: .25, 9: .25, 13: .5, 30: .45, 6: .6, 7: .6, 16: .6, 17: .9, 3: .65, 15: .65, 4: .9, 5: .9, 18: .9, 28: .7}


def loudness():
    """{instrument: rms of its sample, by 64 bytes}"""
    out = {}
    for i in DRUMS:
        d = [b - 256 if b > 127 else b for b in SMP[i][0]]
        out[i] = [math.sqrt(sum(x * x for x in d[a:a + 64]) / len(d[a:a + 64])) / 128 for a in range(0, len(d), 64)]
    return out


def fits(hz, i, per, arp):
    for K in RATIO.get(i, ()):
        d = 12 * math.log2(hz * per / 1000 / K)
        for s in {0, arp >> 4, arp & 15}:
            if abs(d - s) < .3:
                return K
    return None


class Extended:
    """regs, sid, clips, drum triggers and units of the tune + the 19."""

    def __init__(self, n, regs, sid, clips, trig, units, module, tick=156):
        self.tick = tick
        self.regs = [bytearray(r[:n]) for r in regs]
        self.sid, self.clips, self.trig, self.units = dict(sid), bytearray(clips), [list(t) for t in trig], dict(units)
        self.n = n
        self.W = walk(module)
        assert len(self.W) == n, (len(self.W), n)
        self.module = module
        self.cells = {}                    # a step's sounds -> [ticks, clip offset]
        self.loud = loudness()
        self.notes = self._notes()
        self.by_drums = collections.defaultdict(list)
        self.sig = [drums(c) for _, _, c in self.W]
        for t, s in enumerate(self.sig):
            self.by_drums[s].append(t)
        self.report = {}
        for p in VOICES:
            self._add(p)
        self._finish()

    # ---- what a voice does at a tick: ("S", (lines, level, duty)) / ("P", (period, level, mixer bits, noise))
    def state(self, t, v):
        if (t, v) in self.sid:
            return "S", self.sid[t, v]
        r, l, b = (0, 8, 0) if v == "A" else (4, 10, 2)
        lev = self.regs[l][t] & 15
        if not lev:
            return None
        return "P", (self.regs[r][t] | (self.regs[r + 1][t] & 15) << 8, lev, self.regs[7][t] >> b & 9, self.regs[6][t])

    @staticmethod
    def hz(s):
        return 15625 / s[1][0] if s[0] == "S" else 62500 / max(1, s[1][0])

    def _notes(self):
        """{(instrument, period): [(pattern, voice, ratio, [(state, volume)], struck)]}"""
        out = collections.defaultdict(list)
        for k in range(4):
            t = 0
            while t < self.n:
                i, per, _, _, age = self.W[t][2][k]
                e = t + 1
                while e < self.n and self.W[e][2][k][4]:
                    e += 1
                if age == 0 and i in RATIO:
                    for v in "AC":
                        st = [self.state(q, v) for q in range(t, e)]
                        ok = [fits(self.hz(s), i, per, self.W[t + q][2][k][2]) if s else None for q, s in enumerate(st)]
                        good = [x for x in ok if x]
                        if good and len(good) >= .75 * min(len(ok), 16) and ok[0]:
                            # does the voice strike here?  (two channels may play one line a row apart)
                            was = self.state(t - 1, v) if t else None
                            hit = not was or st[0][1][1] > was[1][1] or abs(math.log2(self.hz(st[0]) / self.hz(was))) > .04
                            out[i, per].append((self.module[self.W[t][0]], v, good[0],
                                                [(s, self.W[t + q][2][k][3]) for q, s in enumerate(st)], hit))
                t = e
        return out

    def _donor(self, i, per, v, prefer, need):
        """The best converted instance of a note for voice V: + its pitch factor."""
        q, f = per, 1.0
        if (i, per) not in self.notes:     # a pitch the tune does not have: the nearest
            q = min((p for j, p in self.notes if j == i), key=lambda p: abs(math.log(p / per)))
            f = per / q

        def rank(d):
            kind = [s[0] for s, _ in d[3][:1]]
            return (not d[4], d[0] not in prefer, d[1] != v, prefer.index(d[0]) if d[0] in prefer else 0,
                    i == 1 and kind != ["S"], -min(len(d[3]), need))
        return min(self.notes[i, q], key=rank), f

    def _add(self, p):
        W = walk([p], 3 if p in (46, 47, 48, 49, 50) else 2)
        k0 = self.n
        va, vc, prefer = VOICES[p]
        made = 0
        for r in range(14):
            self.regs[r] += bytes([0x3F if r == 7 else 0xFF if r == 13 else 0]) * len(W)
        for v, k in (("A", va), ("C", vc)):
            if k is None:
                continue
            r0, lr, b = (0, 8, 0) if v == "A" else (4, 10, 2)
            t = 0
            while t < len(W):
                i, per, _, _, age = W[t][2][k]
                e = t + 1
                while e < len(W) and W[e][2][k][4]:
                    e += 1
                if age == 0 and i in RATIO and per:
                    (dp, dv, K, st, _), f = self._donor(i, per, v, prefer, e - t)
                    made += 1
                    for q in range(e - t):
                        s, dvol = st[min(q, len(st) - 1)]
                        if not s:
                            continue
                        vol = W[t + q][2][k][3]
                        if not vol:
                            continue
                        x = s[1]
                        lev = max(1, min(15, x[1] + round(2.2 * math.log2(vol / max(1, dvol)))))
                        at = k0 + t + q
                        if s[0] == "S":
                            self.sid[at, v] = (x[0] * f, lev, x[2])
                        else:
                            per_ = round(x[0] * f)
                            self.regs[r0][at] = per_ & 255; self.regs[r0 + 1][at] = per_ >> 8
                            self.regs[lr][at] = lev
                            self.regs[7][at] = self.regs[7][at] & ~(9 << b) | x[2] << b
                            if not x[2] & 8:
                                self.regs[6][at] = x[3]
                t = e
        self.n += len(W)
        new = self._drums(k0, W)
        self.units[p] = (k0, len(W) // 2)
        self.report[p] = (len(W) // 2, made, new)

    def _clip(self, t, line):
        """The delivered clip byte that sounds LINE lines into the tune's tick t."""
        import bisect
        at = t * self.tick + line
        j = bisect.bisect_right(self.starts, at) - 1
        a, off, c = self.trig[j]
        o = (at - a) // 2
        nxt = self.starts[j + 1] if j + 1 < len(self.starts) else 1 << 60
        return (off + o, min(c - o, (nxt - at) // 2)) if o < c else (None, (nxt - at) // 2)

    def _drums(self, k0, W):
        if not hasattr(self, "starts"):
            self.starts = [t[0] for t in self.trig]
            self.tune, self.n0, self.todo = len(self.trig), self.n - len(W), []
        steps, quiet = self._steps(W), True
        new = 0
        for t, e, true, key in steps:
            have = None
            for T in self.by_drums.get(true, ()) if true else ():
                if all(self.sig[T + n] == drums(W[t + n][2]) for n in range(e - t) if T + n < self.n0) and T + e - t <= self.n0:
                    have = T; break
            if have is not None:
                ln, end = 0, (e - t) * self.tick
                while ln < end:
                    off, c = self._clip(have + ln // self.tick, ln % self.tick)
                    c = max(1, min(c, (end - ln) // 2))
                    if off is not None:
                        self.trig.append([(k0 + t) * self.tick + ln, off, c])
                    ln += 2 * c
                quiet = False
            elif key:
                self.todo.append((k0 + t, e - t, key + (quiet,)))
                cell = self.cells.setdefault(key + (quiet,), [0, None]); cell[0] = max(cell[0], e - t)
                quiet = self._length(key) < (e - t) * self.tick
            else:
                quiet = True
        return new

    def _finish(self):
        """Render, then silence where nothing rings: every gap closed with an empty trigger."""
        self.render()
        out = self.trig[:self.tune]
        at = self.n0 * self.tick
        for a, off, c in sorted(self.trig[self.tune:]):
            if a > at:
                out.append([at, 0, 0])
            out.append([a, off, c]); at = a + 2 * c
        if at < self.n * self.tick:
            out.append([at, 0, 0])
        self.trig = out

    def _steps(self, W):
        """The drums from hit to hit: [(tick, end, all that rings, its clip's key)]."""
        cut = [t for t, (_, _, c4) in enumerate(W) if t == 0 or any(
            (x := ringing(c)) and (x[3] == 0 or not (b := ringing(W[t - 1][2][k])) or b[2] != x[2])
            for k, c in enumerate(c4))]
        out = []
        for t, e in zip(cut, cut[1:] + [len(W)]):
            true, key = drums(W[t][2]), []
            for i, per, vol, age in true:
                _, _, ls, ll = SMP[i]
                if ll > 2 and age * PAULA / per / 100 >= ls:
                    # the long loops start again at the same place every LOOP rows: steps come back
                    row = next(y for _, y, _ in W[t:t + 1])
                    age = math.ceil(ls * per * 100 / PAULA) + sum(1 for q in W[max(0, t - 64):t] if q[1] // LOOP == row // LOOP)
                elif self._left(i, per, vol, age) < .03:
                    continue
                key.append((i, per, vol, age))
            out.append((t, e, true, tuple(key)))
        return out

    def _left(self, i, per, vol, age):
        e = self.loud[i]
        return max(e[int(age * PAULA / per / 100 / 64):], default=0) * vol / 64

    @staticmethod
    def _length(key):
        """Lines until the last of a step's sounds has ended."""
        return max(1 << 30 if SMP[i][3] > 2 else int(len(SMP[i][0]) * per * 15625 / PAULA) - age * 156
                   for i, per, vol, age in key)

    def render(self):
        """The clips of the steps, each as long as its longest use, and what plays them."""
        for key, cell in self.cells.items():
            cell[1] = len(self.clips)
            self.clips += self._render(key[:-1], cell[0], key[-1])
        for at, n, key in self.todo:
            self.trig.append([at * self.tick, self.cells[key][1], n * self.tick // 2])

    def _render(self, key, ticks, start):
        n = ticks * self.tick
        mix, end = [0.0] * n, min(n, self._length(key))
        for i, per, vol, age in key:
            d, _, ls, ll = SMP[i]
            step, g = PAULA / per / 15625, vol / 64 / 128 * GAIN[i]
            for j in range(end):
                q = int((age * self.tick + j) * step)
                if ll > 2 and q >= ls + ll:
                    q = ls + (q - ls) % ll
                if q >= len(d):
                    break
                mix[j] += (d[q] - 256 if d[q] > 127 else d[q]) * g
        lv = []
        for j, x in enumerate(mix):
            y = (.5 + .5 * math.tanh(1.8 * x)) * min(1, max(0, end - j) / 62 if end < n else 1, j / 62 if start else 1)
            lv.append(min(range(16), key=lambda m: abs(VOL[m] - y)))
        return bytes(lv[j] << 4 | lv[j + 1] for j in range(0, n, 2))
