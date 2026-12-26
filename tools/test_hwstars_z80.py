#!/usr/bin/env python3
"""[hwstarsz]: src/hw/stars.asm as assembled (build/stars_o.bin), run in the z80 module with the ROMs it sees, against
tools/hwstars.py's model: every picture on both screens' 256 lines.  Interrupts push 8 bytes at SP, as the raster ones do.
    test_hwstars_z80.py time     the CPC's NOPs of the pictures, part by part"""
import pathlib
import random
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwstars as M  # noqa: E402
import hwvalley as V  # noqa: E402
import zxpack  # noqa: E402
B = ROOT / "build"; rd = lambda f: {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
s = rd("stars_o.sym"); k = rd("kern.inc") | rd("bobs_s.inc") | rd("spl_s.inc") | rd("twi_s.inc") | {"S_CFG": s["S_CFG"], "S_PAGE": s["S_PAGE"]}; m = z80.Z80Machine(); mem = m.memory
put = lambda a, b: m.set_memory_block(a, bytes(b)); get = lambda a, n: bytes(mem[a:a + n])
page = (B / "stars_o.bin").read_bytes().ljust(16384, b"\0"); P75 = (B / "valley_o.bin").read_bytes().ljust(16384, b"\0"); STARS = page; low = bytes([0xC9]) * 16384; init = True; st = dict(rom=0); ram = [b"\x55" * 16384, b"\x55" * 16384]


def rom(a):
    for bit, at, i, r in ((4, 0, 0, low), (8, 0xC000, 1, page)):
        if (a ^ st["rom"]) & bit:
            if a & bit: assert init or get(at, 16384) == r, "written over a ROM"; put(at, ram[i])
            else: ram[i] = get(at, 16384); put(at, r)
    st["rom"] = a


def bank(a):
    """0xC0: the screens' own RAM at 0x4000, 0xC6: bank 6"""
    global cfg
    assert mem[k["S_CFG"]] == a, "S_CFG"
    if a != cfg: other[cfg] = get(0x4000, 16384); put(0x4000, other[a]); cfg = a


def mapped(a):
    global page
    assert mem[k["S_PAGE"]] == a and not st["rom"] & 8 and get(0xC000, 16384) == page; page = {M.PAGE: STARS, V.PAGE: P75}[a]; put(0xC000, page)


cfg = 0xC0; other = {0xC6: b"\x33" * 16384}


def ret(): sp = m.sp; m.pc = mem[sp] | mem[sp + 1] << 8; m.sp = sp + 2 & 65535


TRAP = {k["map_page"]: lambda: mapped(m.af >> 8), k["b_rom"]: lambda: rom(m.af >> 8), k["bank_in"]: lambda: bank(m.af >> 8), s["xi_z"]: lambda: None, k["s_unz"]: lambda: put(m.de, zxpack.decode(page[m.hl - 0xC000:]))}; rnd = random.Random(1)


def go(pc, stop, hit=0):
    m.pc = pc; n = 0
    for a in (*TRAP, stop): m.set_breakpoint(a)
    while True:
        m.ticks_to_stop = rnd.randrange(2000, 20000) if hit else 10**7; m.run(); n += 1
        if m.pc in TRAP: f = TRAP[m.pc]; ret(); a = m.pc; f(); m.pc = a
        elif m.pc == stop: m.clear_breakpoint(stop); return
        elif hit: assert not 0x4000 <= m.sp - 8 < 0x8000 and m.sp >= 0x4000, f"SP {m.sp:04x} at {m.pc:04x}"; put(m.sp - 8, b"\xA5" * 8)
        if n > 5000: sys.exit(f"STUCK at {m.pc:04x}")


def nops():
    """One instruction -> its microseconds on the CPC"""
    o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); q = (m.frame_tick - q) % 100000
    return (q + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and q == 11)


put(0xC000, page); put(0, low); put(0x4000, b"\x55" * 16384); go(0xC000, s["x_main"]); assert cfg == 0xC6     # (xi_z writes under the ROMs: not here)
ram = [bytes(16384), bytes(16384)]; put(0, low); put(0xC000, page); init = False
base = lambda: get(0x4000, 16384) if cfg == 0xC0 else other[0xC0]
rules = base()[:240]
adr = [[(y >> 3) * 80 + (y & 7) * 2048 + b if y < 200 else c + (y - 200 >> 3) * 80 + (y & 7) * 2048 for y in range(256)] for b, c in ((0, 0x40F0), (0xC000, 0x4320))]
pics = [*range(M.T_IN, M.T_TURN), *range(M.T_TURN, M.T_BOX + 1, 2)]; bad = 0; cost = []; loop = s["x_main"]
marks = sorted((a, n) for n, a in s.items() if n in "xk_pic x_in xc_work xb_one x_main xb_tab xb_lin x_wipe xa_pic xb_pic xb_2 xb_3 xb_4 xb_9 xc_go".split() or n == "xb_sp") + [(0xBF80, "?")]
TIME = "time" in sys.argv; FREE = 13000; done = False; ahead = 0


def unpacking():
    """-> the NOPs s_unz takes for each row of the valley, the longest"""
    o = (B / "spl_o.bin").read_bytes(); at = rd("spl_o.sym")["SPL_ORG"]; put(at, o[:0xA000 - at]); put(0, (B / "hwm.bin").read_bytes()[:16384]); put(0xC000, P75); n = []
    for a in TRAP: m.clear_breakpoint(a)        # (go() leaves them set, s_unz's too: it would never get past it)
    for r in range(V.ROWS):
        a = 0xC002 + 2 * r; m.hl = mem[a] | mem[a + 1] << 8; m.de = 0xA900; m.sp = 0x9DFE; put(m.sp, b"\x34\x12"); m.pc = k["s_unz"]; c = 0
        while m.pc != 0x1234: c += nops()
        assert get(0xA900, 640) == V.rows()[r]; n.append(c)
    return n


def timed(pc, stop):
    """-> NOPs, by part"""
    for a in TRAP: m.clear_breakpoint(a)
    m.pc = pc; c = {}; first = True
    while first or m.pc != stop:
        first = False
        if m.pc in TRAP: f = TRAP[m.pc]; ret(); a = m.pc; f(); m.pc = a; c["calls"] = c.get("calls", 0) + 60; continue
        q = "lines" if 0xA300 <= m.pc < 0xAF00 else [n for a, n in marks if a <= m.pc][-1]; c[q] = c.get(q, 0) + nops()
    return sum(c.values()), c


for n, t in enumerate(pics):
    mem[s["X_Q"]] = 0; mem[s["X_TT"]] = t & 255; mem[s["X_TT"] + 1] = t >> 8; mem[s["X_S"]] = n & 1 ^ 1; scr = n & 1 ^ 1
    if TIME:
        cost.append((*timed(loop, loop), t)); mem[s["X_Q"]] = 1; w = 0
        if t < M.T_TURN:               # what is left of the frame is for the reckoning
            while cost[-1][0] + w < FREE and not done: w += timed(loop, loop)[0]; done = not mem[s["X_CN"]] and not mem[s["X_CI"]]; ahead = t
        continue
    go(loop, s["xm_0"]); go(m.pc, loop, 1)
    mem[s["X_Q"]] = 1
    for _ in range(rnd.randrange(30) if t < M.T_TURN else 0): go(loop, s["xm_w"], 1)
    w = {}
    for x, y in M.picture(t): a = adr[scr][y] + (x >> 2); w[a] = w.get(a, 0) | 0x80 >> (x & 3)
    mm = {0: ram[0], 1: base(), 3: ram[1]}; g = {a: v for l in adr[scr] for a in range(l, l + 80) if (v := mm[a >> 14][a & 16383])}
    if g != w:
        bad += 1
        if bad < 6: d = sorted(a for a in set(g) | set(w) if g.get(a) != w.get(a)); print(f"  frame {t} (picture {n}, screen {scr}): {len(d)} bytes of {len(w)}; first at {[(hex(a), g.get(a, 0), w.get(a, 0)) for a in d[:6]]}")
if cost:
    for q in ([c for c in cost if c[2] < M.T_TURN], [c for c in cost if c[2] >= M.T_TURN]):
        t, c, at = max(q, key=lambda c: c[0]); print(f"  {len(q)} pictures, mean {sum(c[0] for c in q) // len(q)}, the slowest, frame {at}: {t} NOPs ", c)
    print(f"  B's stars are reckoned by frame {ahead} ({FREE} NOPs a frame), needed from {M.T_TURN} on")
short = []; valley = 0; cn = []
for n, t in enumerate(range(M.T_C, M.T_CE, 2), len(pics)):    # C: its code reads no screen, writes under the ROMs
    scr = n & 1 ^ 1; mem[s["X_Q"]] = 0; mem[s["X_S"]] = scr
    if t == M.T_C: mem[s["X_TT"]], mem[s["X_TT"] + 1] = M.T_BOX + 1 & 255, M.T_BOX + 1 >> 8; go(loop, s["xm_0"]); go(s["xm_0"], s["xd_4"], 1); assert mem[s["X_TT"]] + 256 * mem[s["X_TT"] + 1] == t
    else: mem[s["X_TT"]], mem[s["X_TT"] + 1] = t & 255, t >> 8; go(s["xd_3"], s["xd_4"], 1)
    go(s["xd_4"], s["xk_pic"]); rom(12)
    if TIME and (t < M.T_C + 60 or t % 8 == 0): cn.append((timed(s["xk_pic"], s["xk_sp"])[0], t))     # (the slow way: every fourth)
    else: go(s["xk_pic"], s["xk_sp"], 1)
    rom(0); go(s["xk_sp"], s["xd_5"])
    go(s["xd_5"], s["xd_3"], 1); w = {adr[scr][y] + b: v for (b, y), v in M.cpicture(t).items()}; f = t < V.T_LOW
    mm = {0: ram[0], 1: base(), 3: ram[1]}; g = {a: v for l in adr[scr][:256 if f else 200] for a in range(l, l + 80) if (v := mm[a >> 14][a & 16383])}
    # every line of the valley that is seen while this picture is on has to be there
    if t + 2 >= V.T_R0 and not TIME:
        for y in range(V.top(t + 2), 256):
            a = V.address(y - V.top(t + 2)) & 16383; valley += 1
            if base()[a:a + 80] != V.rowbytes(y - V.top(t + 2)): short.append((t + 2, y))
    if g != w and not TIME:
        bad += 1
        if bad < 6: d = sorted(a for a in set(g) | set(w) if g.get(a) != w.get(a)); print(f"  C, frame {t} (screen {scr}): {len(d)} bytes of {len(w)}; first at {[(hex(a), g.get(a, 0), w.get(a, 0)) for a in d[:6]]}")
if TIME: print(f"  C: {len(cn)} pictures, mean {sum(c for c, _ in cn) // len(cn)}, the slowest {max(cn)}"); u = unpacking(); print("  the valley's rows, unpacking:", u); sys.exit()
bad += len(short); print(f"  the valley: {valley} lines looked at while it rises, {len(short)} not there", short[:4])
print(f"  {len(pics) + len(range(M.T_C, M.T_CE, 2))} pictures, {bad} differ from the model"); print("[hwstarsz]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bad > 0)
