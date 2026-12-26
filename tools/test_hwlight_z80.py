#!/usr/bin/env python3
"""[hwlightz]: src/hw/cubedraw.inc as src/hw/light.asm uses it, in the z80 module against tools/hwlight.py's model: every shape of the light cubes, one
after the other into the two buffers, all bytes of the buffer.  Tells the NOPs."""
import pathlib
import re
import subprocess
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwlight as D  # noqa: E402
B = ROOT / "build"
subprocess.run([str(ROOT / "tools/sjasmplus"), "--nologo", "--msg=err", "-Isrc", "-Isrc/hw", "-Ibuild", "--raw=build/light_t.bin", "--sym=build/light_t.sym", "src/hw/light_t.asm"], cwd=ROOT, check=True)
s = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / "light_t.sym").read_text(), re.M)}
m = z80.Z80Machine(); mem = m.memory; code = (B / "light_t.bin").read_bytes(); put = m.set_memory_block; put(0, b"\0" * 65536); put(0x100, code); BACK = 0xBFF0; m.set_breakpoint(BACK)


def call(name):
    put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = s[name]; n = 0
    while m.pc != BACK:
        f = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - f) % 100000
        assert n < 2e6, (name, hex(m.pc))
    return n // 4


def picture(xs):
    o = bytearray(16384)
    for y, l in enumerate(xs):
        r = D.paint(l); a = (y >> 2) * 64 + (y & 3) * 0x1000
        d = bytes(D.colour(r[2 * c]) & 0xAA | D.colour(r[2 * c + 1]) & 0x55 for c in range(64)); o[a:a + 64] = d; o[a + 0x800:a + 0x840] = d
    return bytes(o)


call("c_tabs"); tl = D.timeline(); buf = [bytes(16384)] * 2; bad = []; cost = []; feat = []
for i, (t, f, q) in enumerate(tl):
    pg = mem[s["C_PGN"]] << 8; put(pg, b"\xEE" * 256); put(pg, D.record(q, 0, [0] * 9)[0]); put(s["C_ED"], bytes((12 + 2 * len(q.pts),))); put(s["C_BUF"], bytes((i & 1,))); put(0x4000, buf[i & 1])
    cost.append((call("c_shape"), t)); g = bytes(mem[0x4000:0x8000]); w = picture(q.xs)
    if g != w: bad.append((t, i, [((j >> 11) + (j % 2048 // 64) * 8, j % 64, g[j], w[j]) for j in range(16384) if g[j] != w[j]][:6], sum(a != b for a, b in zip(g, w)))); break
    feat.append((cost[-1][0], D.work(q, tl[i - 2][2] if i > 1 else D.Empty) + [q.pairs])); buf[i & 1] = w
    assert bytes(mem[0x100:0x100 + len(code)]) == code
late = [(t, c, (t - u) * D.FREE) for (c, t), u in zip(cost[1:], [t for _, t in cost]) if c + D.BUILD > (t - u) * D.FREE]
c = [v for v, _ in cost]; print(f"  T / 4 {sum(c) // len(c)}, 90 % {sorted(c)[len(c) * 9 // 10]}, most {max(cost)}; longer than their time: {len(late)} {late[:5]}")
if len(sys.argv) > 1: import json; pathlib.Path(sys.argv[1]).write_text(json.dumps(feat))


def records():
    """light.asm's l_rec with the real pages: every record as the tool has it -> [(what is wrong)], NOPs each"""
    sy = {k: int(v, 16) & 65535 for f in ("kern.inc", "light_o.sym") for k, v in re.findall(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}; m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block
    kern, page = (B / "hwm.bin").read_bytes()[:0x4000], {79: (B / "light_o.bin").read_bytes().ljust(16384, b"\0"), 80: (B / "light_p.bin").read_bytes().ljust(16384, b"\0")}
    bank = {0xC4: bytes(16384), 0xC5: bytes(16384)}; now = [0xC4]; put(0, kern); put(0xC000, page[79]); put(0xB500, page[79][sy["li_cod"] - 0xC000:sy["li_cde"] - 0xC000]); put(sy["C_PTS"], bytes(64)); put(sy["C_PGN"], b"\xBC")
    for a in (BACK, sy["map_page"], sy["bank_in"]): m.set_breakpoint(a)
    l = D.timeline(); pal = sorted({c for f in D.colours() for c in f}); bad = []; cost = []; old = {}; ends = [t for t, _, _ in l[1:]] + [l[-1][0] + 2]
    for i, (t, f, q) in enumerate(l):
        put(0xBC00, b"\xEE" * 256); put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = sy["l_rec"]; n = 0
        while m.pc != BACK:
            t0 = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - t0) % 100000; assert n < 4e6, (i, hex(m.pc)); a = m.pc
            if a in (sy["map_page"], sy["bank_in"]):
                v = m.af >> 8
                if a == sy["map_page"]: put(0xC000, page[v])
                else: bank[now[0]] = bytes(mem[0x4000:0x8000]); now[0] = v; put(0x4000, bank[v])
                m.pc = mem[m.sp] | mem[m.sp + 1] << 8; m.sp += 2; n += 200
        want = D.record(q, ends[i] - t, [2 * pal.index(c) for c in D.colours()[f]], old)[0]; got = bytes(mem[0xBC00:0xBC00 + len(want)]); cost.append(n // 4)
        if got != want or mem[sy["C_ED"]] != 12 + 2 * len(q.pts): bad.append((i, [(k, x, y) for k, (x, y) in enumerate(zip(got, want)) if x != y][:6])); break
    return bad, cost


rb, rc = records(); print(f"  the data unpacked and put together: {len(rc)} records, wrong {rb}; T / 4 {sum(rc) // len(rc)}, 90 % {sorted(rc)[len(rc) * 9 // 10]}, most {max(rc)}"); bad += rb
print(f"  {len(cost)} shapes, {len(bad)} wrong {bad}; {len(code)} bytes"); print("[hwlightz]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bool(bad))
