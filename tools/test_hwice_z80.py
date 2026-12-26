#!/usr/bin/env python3
"""[hwicez]: src/hw/icecalc.inc as assembled (build/ice_t.bin) in the z80 module against tools/hwice.py's model: the points, the marks, the
picture and the map of its new bytes, for all 30 steps of the turn, one after the other.  Tells the NOPs."""
import os
import pathlib
import re
import subprocess
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwice as D  # noqa: E402
B = ROOT / "build"
subprocess.run([str(ROOT / "tools/sjasmplus"), "--nologo", "--msg=err", "-Isrc", "-Isrc/hw", "-Ibuild", "-DI_TEST", "--raw=build/ice_t.bin", "--sym=build/ice_t.sym", "src/hw/ice.asm"], cwd=ROOT, check=True)
s = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / "ice_t.sym").read_text(), re.M)}
BACK = 0xBFF0; m = z80.Z80Machine(); mem = m.memory; page = (B / "ice_t.bin").read_bytes(); get = lambda a, n: bytes(mem[a:a + n]); m.set_memory_block(0, b"\0" * 65536); m.set_memory_block(0xC000, page); m.set_breakpoint(BACK); T = 0


banks = {}; inside = 0xC0; m.set_breakpoint(s["bank_in"])


def bank(a):
    """What bank_in does: that RAM at 0x4000"""
    global inside
    banks[inside] = get(0x4000, 16384); inside = a; m.set_memory_block(0x4000, banks.get(a, bytes(16384)))


def call(name, a=0):
    """-> its T states / 4 (the CPC's NOPs are about a tenth more)"""
    m.set_memory_block(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = s[name]; m.af = a << 8; n = 0
    while m.pc != BACK:
        f = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - f) % 100000
        assert n < 4e6, name
        if m.pc == s["bank_in"]: bank(m.af >> 8); m.pc = mem[m.sp] | mem[m.sp + 1] << 8; m.sp += 2
    assert get(0xC000, len(page)) == page, "writes to its own page"; return n // 4


def adr(y): return 14 + 80 * (y + 3 >> 3) + 2048 * (y + 3 & 7)


t0 = call("i_tabs"); bad = []; cost = []; rise = b""; old = [bytes(D.COLS)] * D.ROWS; todo = []; most = 0; jobs = [(45, h) for h in range(1, 12)] + [(16 + i % 30, 11) for i in range(60)] + [(45, h) for h in range(10, -1, -1)]
size = lambda: sum((e[2] - e[1] + 1) * 256 for e in RAM[:mem[s["i_wa"]]]) + (mem[s["i_wp"]] | mem[s["i_wp"] + 1] << 8) - RAM[mem[s["i_wa"]]][1] * 256
RAM = [tuple(page[s["i_ram"] - 0xC000 + 3 * i:][:3]) for i in range(s["I_RAMS"])]; m.set_memory_block(s["i_ra"], bytes((0, 0, RAM[0][1]))); m.set_memory_block(s["i_wa"], bytes((0, 0, RAM[0][1]))); ALL = sum((e[2] - e[1] + 1) * 256 for e in RAM); used = size()
for i, (k, high) in enumerate(jobs):
    a = call("i_turn", k); p = D.points(k)
    if get(s["I_XY"], 92) != bytes([x for x, _ in p] + [y for _, y in p]): bad.append((k, "points")); break
    b = call("i_mark", high); w = b"".join(bytes(c) for c in D.marks(k, high)); g = get(s["I_COL"], len(w))
    if any(g[128 * c:][:112] != w[128 * c:][:112] for c in range(D.COLS)): bad.append((k, high, "marks", [(j // 128, j % 128, g[j], w[j]) for j in range(len(w)) if g[j] != w[j] and j % 128 < 112][:5])); break
    c = call("i_sum"); want = D.picture(k, high); g = b"".join(get(s["I_PIC"] + D.COLS * y, D.COLS) for y in range(D.ROWS)); chg = get(s["I_CHG"], 0x370)
    if g != b"".join(want): bad.append((k, "picture")); break
    if any(bool(chg[y + 128 * (x >> 3)] >> (x & 7) & 1) != (want[y][x] != old[y][x]) for y in range(D.ROWS) for x in range(D.COLS)): bad.append((k, "map")); break
    if any(any(get(s["I_COL"] + 128 * c, 112)) for c in range(D.COLS)): bad.append((k, "marks left")); break
    was = size(); d = call("i_scan"); n = (size() - was) % ALL; most = max(most, n)
    if any(get(s["I_CHG"], 0x370)): bad.append((k, "map left")); break
    if i == 10: assert mem[s["i_wa"]] == 0; bank(RAM[0][0]); rise = get(0x4000, (mem[s["i_wp"]] | mem[s["i_wp"] + 1] << 8) - 0x4000)
    bank(0xC0); keep = get(0x4000, 16384); e = call("i_play"); bank(0xC0)
    if keep != get(0x4000, 16384): bad.append((k, "the player writes to 0x4000"))
    if [get(adr(y), D.COLS) for y in range(D.ROWS)] != want: bad.append((k, high, "replay", [y for y in range(D.ROWS) if get(adr(y), D.COLS) != want[y]][:9])); break
    old = want; cost.append((a + b + c + d, a, b, c, d, e, n, i))
# the rise's stream is in the cart, packed
f = ROOT / "data/ice/rise.bin"


def real(d):
    """The stream for the screen at 0xC000 (here it is at 0): il_d's high bytes"""
    d = bytearray(d); i = pics = 0; L = lambda n: s[n] & 255
    while i < len(d):
        a = d[i]; i += 2
        if a == L("il_d"): d[i - 1] |= 0xC0
        elif a == L("il_end"): pics += 1
        else:
            if a == L("il_n"): a = d[i]; i += 1
            assert a <= L("il_next") and not a & 1, (i, a); i += (L("il_next") - a) // 2
    assert i == len(d) and pics == 11, (i, len(d), pics); return bytes(d)


if "WRITE" in os.environ: f.write_bytes(real(rise))
elif real(rise) != f.read_bytes(): bad.append("data/ice/rise.bin is not what the recorder makes (WRITE=1 makes it anew, then tools/hwice.py)")
# the plane, from frame to frame; then every third one only
def flat(t):
    o = bytearray(16384)
    for y, l in D.plane(t).items(): a = (848 + 80 * (y >> 3)) % 2048 + 2048 * (y & 7); o[a:a + 80] = l
    return bytes(o)


pc = []; put = m.set_memory_block
if not bad:
    for step in 1, 3:
        bank(0xC0); put(0, bytes(16384)); put(s["I_QP"], bytes((s["i_qdat"] & 255, s["i_qdat"] >> 8, 15977 & 255, 15977 >> 8, 0, 255, 0, 255, 0, 0, 0)))
        for t in range(15977, D.T_FIELD + 1, step):
            put(s["G_T"], bytes((t & 255, t >> 8))); n = [call("i_plane")]
            while get(s["I_QE"], 1)[0]: n.append(call("i_plane"))
            g = get(0, 16384); w = flat(t); pc += [(step, k, t) for k in n]
            if g != w: bad.append(("plane", step, t, [(i // 2048, i % 2048, g[i], w[i]) for i in range(16384) if g[i] != w[i]][:4])); break
    for k in 1, 3: q = [n for a, n, _ in pc if a == k]; print(f"  the plane, every {k}: T / 4 {sum(q) // len(q)}, most {max((n, t) for a, n, t in pc if a == k)}, over 12000: {sum(n > 12000 for n in q)}")
print(f"  {len(cost)} pictures, {len(bad)} wrong {bad}; {len(page)} bytes")
for name, r in ("rise", range(11)), ("turn", range(11, 41)), ("sinking", range(71, 82)):
    q = [c for c in cost if c[7] in r]
    if q: print(f"  {name}: T / 4 a picture {sum(c[0] for c in q) // len(q)}, most {max(q)[0]} = points {max(q)[1]} + marks {max(q)[2]} + sums {max(q)[3]} + stream {max(q)[4]}; stream {sum(c[6] for c in q)} bytes of {ALL}, most {max(c[6] for c in q)}; replay {sum(c[5] for c in q) // len(q)}, most {max(c[5] for c in q)}")
# the pictures' stream lies over the upper halves of the banks the music's patterns go to
import hwmusic  # noqa: E402
od = hwmusic.order(); r = hwmusic.compile_all(od); t = 0; big = 0
for i, u in enumerate(od):
    if t + r[8][u][2] > D.T_0 - 200 and t < D.T_END + 200: big = max(big, len(r[3][u]))
    t += r[8][u][2]
print(f"  the music's patterns meanwhile: {big} bytes at most of 8192"); bad += [] if big <= 8192 else ["the music"]
print("[hwicez]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bool(bad))
