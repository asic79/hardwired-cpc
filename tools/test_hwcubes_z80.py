#!/usr/bin/env python3
"""[hwcubez]: src/hw/cubedraw.inc in the z80 module against tools/hwcubes.py's model: every shape of both cubes, one after the other into the two
buffers, all bytes of the buffer.  Tells the NOPs."""
import pathlib
import re
import subprocess
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwcubes as D  # noqa: E402
B = ROOT / "build"
subprocess.run([str(ROOT / "tools/sjasmplus"), "--nologo", "--msg=err", "-Isrc", "-Isrc/hw", "-Ibuild", "--raw=build/cubes_t.bin", "--sym=build/cubes_t.sym", "src/hw/cubes_t.asm"], cwd=ROOT, check=True)
s = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / "cubes_t.sym").read_text(), re.M)}
m = z80.Z80Machine(); mem = m.memory; code = (B / "cubes_t.bin").read_bytes(); put = m.set_memory_block; put(0, b"\0" * 65536); put(0x100, code); BACK = 0xBFF0; m.set_breakpoint(BACK)


def call(name, hl=0):
    put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = s[name]; m.hl = hl; n = 0
    while m.pc != BACK:
        f = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - f) % 100000
        assert n < 2e6, (name, hex(m.pc), i)
    return n // 4


def picture(p, b, x):
    o = bytearray(16384)
    for y, l in enumerate(b):
        r = D.paint(l, x, y); a = (y >> 2) * 64 + (y & 3) * 0x1000
        d = bytes(D.colour(r[2 * c]) & 0xAA | D.colour(r[2 * c + 1]) & 0x55 for c in range(64)); o[a:a + 64] = d; o[a + 0x800:a + 0x840] = d
    return bytes(o)


call("c_tabs"); shapes, num = D.shapes(); back = {n: k for k, n in num.items()}; buf = [bytes(16384)] * 2; i = 0; bad = []; DATA = 0x3000; assert len(code) + 0x100 < DATA
cost = []; tl = D.timeline(); feat = []
for t, p, b in shapes:
    ks = [back[n] for n in b]; ed = [D.edge(p, e) for e in range(12)]; x = {(e, a + j): v for e, (a, q) in enumerate(ed) for j, v in enumerate(q)}
    d = D.pack(p, b); put(DATA, d); put(s["C_BUF"], bytes((i & 1,))); put(0x4000, buf[i & 1]); cost.append((call("c_shape", DATA), t)); g = bytes(mem[0x4000:0x8000]); w = picture(p, ks, x)
    if g != w: bad.append((t, i, [((j >> 11) + (j % 2048 // 64) * 8, j % 64, g[j], w[j]) for j in range(16384) if g[j] != w[j]][:6], sum(a != b for a, b in zip(g, w)))); break
    feat.append((cost[-1][0], D.work(tl[i][2], tl[i - 2][2] if i > 1 else D.EMPTY)))
    assert bytes(mem[0x100:0x100 + len(code)]) == code; buf[i & 1] = w; i += 1
late = [(t, c, (t - u) * D.FREE) for (c, t), u in zip(cost[1:], [t for _, t in cost]) if c > (t - u) * D.FREE]
c = [v for v, _ in cost]; print(f"  T / 4 {sum(c) // len(c)}, 90 % {sorted(c)[len(c) * 9 // 10]}, most {max(cost)}; longer than their time: {len(late)} {late[:5]}")
if len(sys.argv) > 1: import json; pathlib.Path(sys.argv[1]).write_text(json.dumps(feat))
print(f"  {i} shapes, {len(bad)} wrong {bad}; {len(code)} bytes"); print("[hwcubez]", "DIVERGED" if bad else "VERIFIED"); sys.exit(bool(bad))
