#!/usr/bin/env python3
"""[hwdotsz]: src/hw/dots.asm as assembled (build/dots_o.bin), run in the z80 module against tools/hwdots.py's model: four windows of
it run with its frame interrupt called every FREE NOPs (the argument: what is left of a frame beside the interrupt and the music): the picture shown,
the places of every frame;  then every frame's picture, pixel by pixel.  Tells the CPC's NOPs."""
import collections
import pathlib
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwdots as D  # noqa: E402
import zxpack  # noqa: E402
B = ROOT / "build"; rd = lambda f: {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
s = rd("dots_o.sym"); k = rd("kern.inc") | rd("spl_s.inc"); m = z80.Z80Machine(); mem = m.memory; page = (B / "dots_o.bin").read_bytes().ljust(16384, b"\0")
put = lambda a, b: m.set_memory_block(a, bytes(b)); get = lambda a, n: bytes(mem[a:a + n]); word = lambda a: mem[a] | mem[a + 1] << 8
put(0xC000, page); put(0, b"\xC9" * 16384); put(0xA000, b"\x5A" * 0x1000); put(0x4000, b"\x77" * 0x1000); FREE = int(sys.argv[1]) if sys.argv[1:] else 13650
REGS = ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc"); HALT = 0x76


def ret(): m.pc = word(m.sp); m.sp = m.sp + 2 & 65535


def nops():
    o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); q = (m.frame_tick - q) % 100000
    return (q + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and q == 11)


def irq(t):
    r = {n: getattr(m, n) for n in REGS}; m.sp = 0x9F7E; put(0x9F7E, b"\x34\x12"); m.pc = s["d_sw"]; n = 0
    while m.pc != 0x1234: n += nops()
    for a, v in r.items(): setattr(m, a, v)
    return n


def begin(t):
    """The page's start with G_T = t: up to its first picture (the places catch up)"""
    put(0xA000, b"\x5A" * 0x1000); put(0x4000, b"\x77" * 0x1000); put(0x6000, b"\x0D\x00\x00\x00\x09\x00\x00\x00" * 16); put(s["wf_nc"], b"\0\0"); m.pc = 0xC000; m.sp = 0x9DFE; time(t)


def time(t): put(s["G_T"], (t & 255, t >> 8))


def compare(t, base):
    p = D.picture(t); g = get(0x4000 + base // 8 * 256, 2048)
    return sum(p[16 * (i >> 1) + y][16 * (i & 1) + x] != g[256 * i + 16 * y + x] for i in range(8) for y in range(16) for x in range(16))


def frames(a, b):
    """The program as it is, from frame a to b: G_T, the interrupt (once it is switched on), then FREE NOPs of the main program"""
    begin(a); t = a; last = want = first = None; start = clock = 0
    while t < b:
        left = FREE
        while left > 0:
            if m.pc == k["s_unz"]: put(m.de, zxpack.decode(page[m.hl - 0xC000:])); ret(); left -= 7000; continue
            if m.pc in (k["rm_set"], k["bank_out"]): ret(); continue
            if mem[m.pc] == HALT: m.pc += 1; clock += left; break
            if m.pc == k["map_page"]: assert t >= D.T_END and m.af >> 8 == 75 and mem[m.sp] | mem[m.sp + 1] << 8 == s["h_go"]; clock += left; break     # (the hand)
            if m.pc == s["d_make"]: start = clock; want = word(s["D_T"])
            if m.pc == s["d_loop"] and mem[s["D_RDY"]]:
                if start: costs[want] = clock - start if last else 0; start = 0
                clock += left; break            # (it waits for the interrupt)
            o = mem[m.pc]; at = m.pc; c = nops()
            while o in (0xDD, 0xFD) and m.pc == at + 1: o = 0; c += nops()     # (the module stops behind a prefix: no interrupt there)
            left -= c; clock += c
        t += 1; time(t)
        if word(s["wf_nc"]) != s["d_sw"]: continue
        rdy = mem[s["D_RDY"]]; n = irq(t); hook.append(n if last else 0); on = mem[s["D_ON"]]; q = get(0x6000, 128); lit = [i for i in range(16) if q[8 * i + 4]]
        if rdy and not mem[s["D_RDY"]]:
            last = word(s["D_T"]); made.append(last)
            if n := compare(last, on): bad.append((t, "picture", last, n))
        if last is not None and t < D.T_END:
            x, y = D.place(t); w = [(2 * x + 64 * (i & 1), (y + 16 * (i >> 1)) & 65535, 13) for i in range(8)]; g = [(word(0x6000 + on + 8 * i), word(0x6002 + on + 8 * i), q[on + 8 * i + 4]) for i in range(8)]
            if g != w or lit != list(range(on // 8, on // 8 + 8)): bad.append((t, "places", g[0], w[0], lit))
            ages[D.T_BLEND <= t < D.T_CUBE, t - last] += 1; first = first or t
        elif lit: bad.append((t, "sprites on", lit))
    return first


bad = []; hook = []; made = []; costs = {}; ages = collections.Counter()
first = frames(D.T_0 - 6, D.T_0 + 24)
for a, b in ((14640, 14700), (15196, 15290), (15420, D.T_END + 3)): frames(a, b)
timed = len(made)
# then every frame's picture, one after the other, without the clock; the other sprites each time
begin(D.T_0); m.set_breakpoint(0x1234); m.set_breakpoint(k["s_unz"]); m.set_breakpoint(s["di_2"]); m.set_breakpoint(k["rm_set"]); m.set_breakpoint(k["bank_out"]); m.set_breakpoint(s["d_loop"])


def go(stop):
    while True:
        m.ticks_to_stop = 60000; m.run()
        if m.pc == k["s_unz"]: put(m.de, zxpack.decode(page[m.hl - 0xC000:])); ret()
        elif m.pc in (k["rm_set"], k["bank_out"]): ret()
        elif m.pc == stop: return
        elif m.pc == s["di_2"]: m.pc += 1


go(s["d_loop"])
for t in range(D.T_0, D.T_END):
    on = 64 * (t & 1); mem[s["D_ON"]] = on; put(s["D_T"], (t & 255, t >> 8)); m.sp = 0x9DFC; put(0x9DFC, b"\x34\x12"); m.pc = s["d_make"]; go(0x1234); made.append(t)
    if n := compare(t, on ^ 64): bad.append((t, "alone", t, n))
c = lambda a, b: sorted(v for q, v in costs.items() if a <= q < b and v); av = lambda v: f"{len(v)}: mean {sum(v) // len(v)}, most {v[-1]}"
ids = collections.Counter("ball" if q[2] < D.T_BLEND else "change" if q[2] < D.T_CUBE else "cube" for q in bad if q[1] in ("picture", "alone")); ids and print("  wrong ones:", dict(ids), [q for q in bad if q[1] == "alone"][:4])
print(f"  {timed} pictures with the clock, {len(made) - timed} without, {len(bad)} wrong {bad[:3]}; the first one is on {first - D.T_0} frames after the original's")
print("  NOPs: the ball", av(c(0, D.T_BLEND)), "- the change", av(c(D.T_BLEND, D.T_CUBE)), "- the cube", av(c(D.T_CUBE, 99999)), "- the interrupt", max(hook))
print(f"  with {FREE} NOPs a frame: frames since the picture's own", {("change " if a else "") + str(b): n for (a, b), n in sorted(ages.items())})
print("[hwdotsz]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bool(bad))
