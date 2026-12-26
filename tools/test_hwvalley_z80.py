#!/usr/bin/env python3
"""[hwvalleyz]: src/hw/valley.asm as assembled (build/valley_o.bin), run in the z80 module against tools/hwvalley.py's model: every step
of the 32 balls, all 16 sprites' places and pictures.  Its frame interrupt is called between steps, as late as it can be.  Tells the
CPC's NOPs of the steps and of the interrupt, and how low the beam is when a new picture is complete."""
import pathlib
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwvalley as V  # noqa: E402
import zxpack  # noqa: E402
B = ROOT / "build"; rd = lambda f: {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
s = rd("valley_o.sym"); k = rd("kern.inc") | rd("spl_s.inc"); m = z80.Z80Machine(); mem = m.memory; page = (B / "valley_o.bin").read_bytes().ljust(16384, b"\0")
put = lambda a, b: m.set_memory_block(a, bytes(b)); get = lambda a, n: bytes(mem[a:a + n]); word = lambda a: mem[a] | mem[a + 1] << 8
put(0xC000, page); put(0, b"\xC9" * 16384); put(0x8C00, b"\x5A" * 0x400); put(0x9500, b"\x5A" * 0x200); put(0xA000, b"\x5A" * 0x1000); bank = {"b": bytes(16384), "a": b"\x77" * 16384}; asic = False


def ret(): m.pc = word(m.sp); m.sp = m.sp + 2 & 65535


def nops():
    o = mem[m.pc]; q = m.frame_tick; m.ticks_to_stop = 1; m.run(); q = (m.frame_tick - q) % 100000
    return (q + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and q == 11)


def run(pc, stops, marks=()):
    """-> NOPs until one of the stops, {mark: when}"""
    m.pc = pc; c = 0; at = []; first = True
    while first or m.pc not in stops:
        first = False
        if m.pc == k["bank_in"]: assert m.af >> 8 == 0xC6; ret(); continue
        if m.pc == k["s_unz"]: put(m.de, zxpack.decode(page[m.hl - 0xC000:])); ret(); continue
        if m.pc in marks: at.append((c, m.de))
        c += nops(); assert c < 200000, f"STUCK at {m.pc:04x}"
    return c, at


def irq(t):
    """The frame interrupt with G_T = t -> NOPs, when each picture was complete"""
    global asic
    r = {n: getattr(m, n) for n in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc")}; bank["b"] = get(0x4000, 16384); put(0x4000, bank["a"]); mem[s["G_T"]] = t & 255; mem[s["G_T"] + 1] = t >> 8
    m.sp = 0x9F80; put(0x9F7E, b"\x34\x12"); m.sp = 0x9F7E; o = run(s["v_sw"], {0x1234}, {s["vs_5"]}); bank["a"] = get(0x4000, 16384); put(0x4000, bank["b"])
    for n, v in r.items(): setattr(m, n, v)
    return o


run(0xC000, {s["v_i4"]}); G = {}; bad = 0; cost = []; most = []; late = []; t = V.T_GO; steps = len(V.places()[0]); done = False; made = 1; colours = {}
pal = lambda c: sum(((c >> 8 & 15) << 4 | c & 15, (c >> 4 & 15) << 8))
FREE = int(sys.argv[1]) if sys.argv[1:] else 12000; free = 0
for t in range(V.T_GO, V.T_FALL + steps + 3):
    n, at = irq(t); most.append((n, t)); q = bank["a"]; i = V.step(t)
    if t in (V.T_FADE - 1, V.T_FADE + 14, V.T_FALL): colours[t] = q[0x2422:0x2428].hex()
    if i is not None:
        w = V.shown(i); g = []
        for j in range(16):
            x, y, mg = (int.from_bytes(q[0x2000 + 8 * j + a:][:2], "little") for a in (0, 2, 4)); g.append(None if y >= 256 and w[j] is None else (x // 2, y, mg & 255, [[c & 15 for c in q[256 * j + 16 * r:][:16]] for r in range(16)]))
        e = [j for j in range(16) if g[j] != (w[j] and (w[j][0], w[j][1], 9, V.picture(w[j][2])))]
        if e:
            bad += 1
            if bad < 6: j = e[0]; print(f"  frame {t}, step {i}: sprites {e}; {j}: {g[j] and g[j][:3]}, not {w[j] and w[j][:2]}")
        if len(at) > 1 and t >= V.T_FALL:    # picture j is complete when the next one begins: line 256 and a bit, 64 NOPs a line
            tops = [w[(d >> 8) - 0x40][1] for _, d in []]; ks = [a for a, g_ in V.sprites()[0][i] if g_ and not g_["same"]]
            for a, z in zip(ks, [c for c, _ in at[1:]] + [n]): late.append((w[a][1] - (z / 64 - 312 + 257), t, a))
    free = min(free, 0) + FREE - n                           # (what a step has taken too much of is missing from the next frame)
    while mem[s["V_N"]] < 8 and word(s["V_LEFT"]) > 1:       # what is ready before the next one
        if free <= 0: break
        c, _ = run(s["v_loop"], {s["v_loop"], s["v_end"]}) if mem[s["V_FREE"]] >= sum(bool(g and not g["same"]) for _, g in V.sprites()[0][made]) else (0, 0)
        if not c: break
        cost.append((c, made)); made += 1; free -= c
print(f"  {steps} steps, {bad} differ from the model; a step takes {sum(c for c, _ in cost) // len(cost)} NOPs, at most {max(cost)}; the interrupt at most {max(most[3:])}; late {mem[s['V_LATE']]} with {FREE} NOPs a frame")
print(f"  a new picture is complete at least {min(late)[0]:.0f} lines above the sprite's first; under 8: {sum(a < 8 for a, _, _ in late)} of {len(late)}; inks {colours}")
ok = not bad and not mem[s["V_LATE"]] and made == steps; print("[hwvalleyz]", "VERIFIED" if ok else "DIVERGED"); sys.exit(not ok)
