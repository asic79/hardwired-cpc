#!/usr/bin/env python3
"""[hwblurz]: src/hw/blur.asm as assembled (build/blur_o.bin), run in the z80 module with the ROMs it sees, against
tools/hwblur.py's model: every picture, both planes, of all three screens' 176 lines, and that nothing else of them is
written.  In every WHEN-th step an interrupt pushes 8 bytes at SP, as the raster interrupts do.
    test_hwblur_z80.py [PICTURES]
    test_hwblur_z80.py time     the CPC's NOPs of a picture, part by part: the slowest of each object, from every fifth"""
import pathlib
import random
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwblur as M  # noqa: E402
import zxpack  # noqa: E402
B = ROOT / "build"; rd = lambda f: {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
s = rd("blur_o.sym"); k = rd("kern.inc") | rd("bobs_s.inc") | rd("spl_s.inc"); m = z80.Z80Machine(); mem = m.memory
put = lambda a, b: m.set_memory_block(a, bytes(b)); get = lambda a, n: bytes(mem[a:a + n])
page = [(B / f).read_bytes().ljust(16384, b"\0") for f in ("blur_o.bin", "blr_d.bin")]; low = bytes([0xC9]) * 16384
init = True; st = dict(rom=0, page=0); ram = [bytes(16384), bytes(16384)]


def rom(a):
    for bit, at, i in ((4, 0, 0), (8, 0xC000, 1)):
        if (a ^ st["rom"]) & bit:
            if a & bit: assert init or get(at, 16384) == (low if not i else page[st["page"]]), "written over a ROM"; put(at, ram[i])
            else: ram[i] = get(at, 16384); put(at, low if not i else page[st["page"]])
    st["rom"] = a


def ret(): sp = m.sp; m.pc = mem[sp] | mem[sp + 1] << 8; m.sp = sp + 2 & 65535


def to_page(n): st["page"] = n; put(0xC000, page[n])


TRAP = {k["b_rom"]: lambda: rom(m.af >> 8), k["bank_in"]: lambda: None, k["map_page"]: lambda: to_page((m.af >> 8) - M.PAGE), k["s_unz"]: lambda: put(m.de, zxpack.decode(page[0][m.hl - 0xC000:]))}
ev = k["B_EV"]; rnd = random.Random(1)


def go(pc, stop, hit=0):
    m.pc = pc; n = 0
    for a in (*TRAP, stop): m.set_breakpoint(a)
    while True:
        m.ticks_to_stop = rnd.randrange(2000, 20000) if hit else 10**7; m.run(); n += 1
        if m.pc in TRAP: f = TRAP[m.pc]; ret(); a = m.pc; f(); m.pc = a
        elif m.pc == stop: m.clear_breakpoint(stop); return
        elif hit:                      # an interrupt: PC, AF, BC, HL
            put(m.sp - 8, b"\xA5" * 8); mem[ev] = mem[ev] + 1 & 255
        if n > 5000: sys.exit(f"STUCK at {m.pc:04x}")


put(0xC000, page[0]); put(0, low)
go(0xC000, s["vi_1"]); go(s["vi_1"], s["vi_8"]); go(s["vi_9"], s["vi_7"]); go(s["vi_7"] + 18, s["v_main"]); init = False  # (between: writes under a ROM)


def nops():
    """One instruction -> its microseconds on the CPC"""
    o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); q = (m.frame_tick - q) % 100000
    return (q + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and q == 11)


def profile():
    """Three pictures in a row (one for each pair of screens) of every fifteen: their mean counts, as one is made ahead"""
    marks = sorted([(a, n) for n, a in s.items() if n in "v_main v_wipe v_dots v_obj vl_1 v_patch v_ram vr_1 vc_1 v_nx vc_e vr_x vq v_list v_copy".split()] + [(0xA000, "lines")]); worst = {}; every = {}; three = []
    for p in range(M.count()):
        mem[s["V_Q"]] = 0; k = min(4, p // 125), p - min(4, p // 125) * 125 >= 25
        if (p - 25) % 15 > 2: go(s["v_main"], s["vm_3"]); go(s["vm_3"], s["v_main"]); continue
        c = {}; m.pc = s["v_main"]
        for a in (*TRAP, s["vm_3"]): m.clear_breakpoint(a)
        while m.pc != s["vm_3"]:
            if m.pc in TRAP: f = TRAP[m.pc]; ret(); a = m.pc; f(); m.pc = a; c["calls"] = c.get("calls", 0) + 45; continue
            n = [n for a, n in marks if a <= m.pc][-1]; c[n] = c.get(n, 0) + nops()
        go(s["vm_3"], s["v_main"]); three = three * ((p - 25) % 15 > 0) + [c]
        if len(three) == 3:
            t = sum(sum(c.values()) for c in three) // 3; every.setdefault(k, []).append(t)
            if t > worst.get(k, (0,))[0]: worst[k] = t, p, {n: sum(c.get(n, 0) for c in three) // 3 for n in three[0]}
    for k, (t, p, c) in sorted(worst.items()): print(f"  {M.NAMES[k[0]]:9}{'object' if k[1] else 'morph '} mean {sum(every[k]) // len(every[k]):6}, pictures {p - 2:3} -: {t:6} NOPs ", " ".join(f"{n} {v}" for n, v in c.items()))


if sys.argv[1:] == ["time"]: sys.exit(profile())
adr = [240 + (y - 24 >> 3) * 80 + (y & 7) * 0x800 for y in range(200)]; N = int(sys.argv[1]) if len(sys.argv) > 1 else M.count(); bad = 0; scr = [0, 0x4000, 0xC000]
for p in range(N):
    mem[s["V_Q"]] = 0; go(s["v_main"], s["vm_3"], 1); go(s["vm_3"], s["v_main"]); b = scr[p % 3]; w = {}
    for q in (p - 1, p):
        for x, y in M.picture(q): a = adr[y] + (x >> 2); w[a] = w.get(a, 0) | (0x80 >> (x & 3) if q == p else 8 >> (x & 3))
    img = get(b, 16384) if b == 0x4000 else ram[b > 0]
    g = {adr[y] + x: img[adr[y] + x] for y in range(24, 200) for x in range(80) if img[adr[y] + x]}
    if g != w:
        bad += 1
        if bad < 6: d = sorted(a for a in set(g) | set(w) if g.get(a) != w.get(a)); print(f"  picture {p}: {len(d)} bytes; first at {[(hex(a), g.get(a, 0), w.get(a, 0)) for a in d[:6]]}")
print(f"  {N} pictures, {bad} differ from the model"); print("[hwblurz]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bad > 0)
