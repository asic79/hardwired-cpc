#!/usr/bin/env python3
"""[hwendz]: parts of src/hw/end.asm in the z80 module: the ways of the lines and the frame's table of them against tools/hwend.py's way(), a text's letters
against text(), the frames' costs."""
import pathlib
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwend as E  # noqa: E402
B = ROOT / "build"


def main():
    sy = {k: int(v, 16) & 65535 for f in ("kern.inc", "bobs_s.inc", "ship_o.sym", "end_o.sym") for k, v in re.findall(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
    img = (B / "hwc.xpr").read_bytes(); m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block; put(0, bytes(b * 37 + 11 & 255 for b in range(65536))); put(0xC000, img[30 + 78 * 16392:][:16384]); raw = E.texts(); put(E.PAT, raw)
    for a, n in ((0xC000, 0x4000),): m.mark_addrs(a, n, m.WRITE_MARK)
    m.set_write_callback(lambda a, v: None); put(sy["s_cfg"], b"\xC9"); m.set_breakpoint(0x9000)

    def call(name, a=0):
        put(0x9DFC, b"\0\x90"); m.sp = 0x9DFC; m.pc = sy[name]; m.af = a << 8; t = 0
        while m.pc != 0x9000: u = m.frame_tick; m.ticks_to_stop = 40000; m.run(); t += (m.frame_tick - u) % 100000; assert t < 2e7, (name, hex(m.pc))
        return t // 4
    cost = {"e_ways": call("e_ways")}; bad = []; put(sy["E_OLD"], b"\x30\0"); put(sy["E_R"] + 4, b"\0")
    for k in range(E.STEPS + 1):
        cost["e_tab"] = max(cost.get("e_tab", 0), call("e_tab", k)); set_ = mem[sy["E_NR"] + 4]; put(sy["E_R"] + 4, bytes([set_]))
        for i, (n, dx, new) in enumerate(E.way(k)):
            hi, lo, sc = (mem[0xB000 + p * 256 + set_ + i] for p in range(3)); want = (0x10, None, None) if n is None else (lambda a, s: ((0 if new else 0x30) | a >> 8, a & 255, s))(*E.entry(i, n, dx))
            if any(w is not None and w != g for w, g in zip(want, (hi, lo, sc))): bad.append((k, i, (hi, lo, sc), want))
    for n in range(17):
        put(0, bytes(0x4000)); put(sy["E_H"], b"\0"); cost["e_text"] = max(cost.get("e_text", 0), call("e_text", n)); g = bytes(mem[0:0x4000])
        for y, l in enumerate(E.text(n)):
            a = E.TEXT_AT + (y >> 3) * 80 + (y & 7) * 0x800 + 8; w = bytes(sum((l[x + i] & 1) << 7 - i | (l[x + i] >> 1) << 3 - i for i in range(4)) for x in range(0, 256, 4))
            if g[a:a + 64] != w: bad.append(("text", n, y))
    print(f"  {E.STEPS + 1} steps of {E.LINES} lines, 17 texts: wrong {len(bad)} {bad[:3]}; NOPs {cost}"); print("[hwendz]", "DIVERGED" if bad else "VERIFIED"); return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
