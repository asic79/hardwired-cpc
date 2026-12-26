#!/usr/bin/env python3
"""[hwhandz]: src/hw/hand.asm as assembled (in build/valley_o.bin), run in the z80 module against tools/hwhand.py's model from its start to its
end, its frame interrupt every FREE NOPs (the argument): the 16 sprites' pictures and places in every frame, the valley's bytes after each
look through the table, how late a cell goes (LATE frames at most).  Tells the CPC's NOPs."""
import pathlib
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwhand as D  # noqa: E402
import hwvalley as V  # noqa: E402
import zxpack  # noqa: E402
B = ROOT / "build"; rd = lambda f: {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
s = rd("valley_o.sym"); k = rd("kern.inc") | rd("spl_s.inc"); m = z80.Z80Machine(); mem = m.memory; page = (B / "valley_o.bin").read_bytes().ljust(16384, b"\0")
put = lambda a, b: m.set_memory_block(a, bytes(b)); get = lambda a, n: bytes(mem[a:a + n]); word = lambda a: mem[a] | mem[a + 1] << 8
put(0xC000, page); put(0, b"\xC9" * 16384); FREE = int(sys.argv[1]) if sys.argv[1:] else 11000; LATE = 8; REGS = ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc")
asic = bytearray(16384); ram = bytearray(b"\xEE" * 16384); inside = True      # what is at 0x4000: the ASIC, else the valley
for y in range(108):
    for c in range(80): ram[V.address(y) + c & 0x3FFF] = 0xFF
put(0x4000, asic); before = bytes(ram)


def ret(): m.pc = word(m.sp); m.sp = m.sp + 2 & 65535


def swap(to):
    global inside, asic, ram
    if to == inside: return
    if inside: asic = bytearray(get(0x4000, 16384)); put(0x4000, ram)
    else: ram = bytearray(get(0x4000, 16384)); put(0x4000, asic)
    inside = to


def irq():
    """-> the interrupt's NOPs"""
    was = inside; swap(True); r = {n: getattr(m, n) for n in REGS}; m.sp = 0x9F7E; put(0x9F7E, b"\x34\x12"); m.pc = s["h_sw"]; n = 0
    while m.pc != 0x1234:
        o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); n += ((m.frame_tick - q) % 100000 + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and (m.frame_tick - q) % 100000 == 11)
    for a, v in r.items(): setattr(m, a, v)
    swap(was); return n


t = 15441; put(s["G_T"], (t & 255, t >> 8)); put(s["wf_nc"], b"\0\0"); m.pc = s["h_go"]; m.sp = 0x9DFE; bad = []; hook = []; spr = D.sprites(); late = {}; full = None
for a in ("s_unz", "bank_in"): m.set_breakpoint(k[a])
m.set_breakpoint(s["h_end"]); step = lambda n: max(0, min(254, (n - D.G_0) // 2))
addr = [((V.address(2 * r) - 0x4000 & ~0x7FF) + ((V.address(2 * r) + c) & 0x7FF), D.time(r, c)) for r in range(54) for c in range(80)]; end = None
while t < D.T_GONE + 12:
    left = FREE * 4
    while left > 0:
        f = m.frame_tick; m.ticks_to_stop = min(left, 60000); m.run(); used = (m.frame_tick - f) % 100000; left -= max(used, 1)
        if m.pc == k["s_unz"]: d = zxpack.decode(page[m.hl - 0xC000:]); put(m.de, d); ret(); left -= 4 * 8 * len(d)
        elif m.pc == k["bank_in"]: assert m.af >> 8 == 0xC0; swap(False); ret()
        elif m.pc == s["h_end"]: end = end or t; break
        while mem[m.pc - 1 & 65535] in (0xDD, 0xFD) and mem[m.pc - 2 & 65535] not in (0xDD, 0xFD, 0xED): m.ticks_to_stop = 1; m.run(); break
    t += 1; put(s["G_T"], (t & 255, t >> 8))
    if word(s["wf_nc"]) != s["h_sw"]: continue
    hook.append(irq()); g = asic if not inside else get(0x4000, 16384); n = mem[s["H_NUM"]]; p = D.place(t)
    for i, (x, y, mag, q) in enumerate(spr):
        a = g[0x2000 + 8 * i:][:8]; w = p and i < n
        if bool(a[4]) != bool(w): bad.append((t, "on", i, a[4])); break
        if w and ((a[0] | a[1] << 8, a[2] | a[3] << 8, a[4]) != ((2 * p[0] + 2 * x) & 65535, (p[1] + y) & 65535, mag) or bytes(g[256 * i:][:256]) != bytes(v for r in q for v in r)): bad.append((t, "sprite", i)); break
    if p and n < 16 and p[1] + spr[n][1] < 256: full = t       # a sprite that should be seen is not there yet
    v = ram if inside else get(0x4000, 16384); half = 0
    for a, w in addr:
        gone = v[a] == 0; d = t - (D.G_0 + 2 * w)
        if gone and d < 0 or not gone and v[a + 0x800] == 0: bad.append((t, "too early", hex(a), w)); break
        half += gone and v[a + 0x800] != 0
        if not gone and d > 0 and t < D.T_GONE: late[a] = max(late.get(a, 0), d)
    if half > 1: bad.append((t, "half cells", half))      # (the interrupt may come between a cell's two bytes)
v = ram if inside else get(0x4000, 16384); cleared = {a for a, _ in addr} | {a + 0x800 for a, _ in addr}; other = sum(v[a] != before[a] for a in range(16384) if a not in cleared); rest = sum(v[a] != 0 for a in cleared)
print(f"  {len(hook)} frames, {len(bad)} wrong {bad[:3]}; not all there up to frame {full} (it comes in {D.T_0}); {rest} bytes of the valley left, {other} others touched; at its end in frame {end}")
print(f"  with {FREE} NOPs a frame: a cell goes {max(late.values(), default=0)} frames late at most ({LATE} are allowed); the interrupt {max(hook)} NOPs"); ok = not bad and not rest and not other and end and max(late.values(), default=0) <= LATE and (full or 0) <= D.T_0 + 3
print("[hwhandz]", "VERIFIED" if ok else "DIVERGED"); sys.exit(not ok)
