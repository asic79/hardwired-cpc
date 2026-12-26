#!/usr/bin/env python3
"""[hwlogoz]: src/hw/logo.asm in the z80 module, with its banks and pages, from its first instruction to the end; the frame's interrupt is not run: where the
program waits for it this looks at the picture that is to be shown (every visible byte against tools/hwlogo.py's model) and at the time it took."""
import pathlib
import re
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwlogo as G  # noqa: E402
B = ROOT / "build"; D, L = G.D, G.L; FRAME = 14300                       # NOPs the music leaves of a frame at least


def rows():
    """-> the ring's 256 lines with the whole logo"""
    o = [b"\xFF" * 64] * 256
    for y, l in enumerate(G.picture()): o[y + 5] = G.sharp(l)
    return o


SHARP = rows()


def seen(o, s=None):
    """-> the visible lines with the logo o lines below its place, the ship's shape s in front: [(ring's line, 64 bytes)]"""
    out = []; white = b"\xFF" * 64
    for y in range(248 if o else 256):
        r = (y - o) % 256; l = SHARP[r] if y >= o else white
        if s and r >> 1 < len(s.xs) and s.xs[r >> 1]:
            l = bytearray(l)
            for x, p in enumerate(L.paint(s.xs[r >> 1], 128)):
                if p: k = 0x33 if x & 1 else 0xCC; l[x >> 1] = l[x >> 1] & ~k & 255 | G.pen(p, r & 1) & k
        out.append((r, bytes(l)))
    return out


def main():
    sy = {}
    for f in ("kern.inc", "bobs_s.inc", "ship_o.sym", "logo_o.sym"): sy |= {k: int(v, 16) & 65535 for k, v in re.findall(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
    m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block; img = (B / "hwc.xpr").read_bytes(); page = [img[30 + p * 16392:][:16384] for p in range(96)]
    ram = {k: bytes([k * 17 & 255]) * 16384 for k in range(8)}; rom = [page[0], 62]; st = dict(cfg=0xC0, off=0); low = lambda: 0 if st["off"] & 4 else None
    mid = lambda: {0xC0: 1, 0xC1: 1, 0xC3: 3}.get(st["cfg"], st["cfg"] - 0xC0); top = lambda: (7 if st["cfg"] in (0xC1, 0xC3) else 3) if st["off"] & 8 else None; hid = {}

    def change(**k):
        was = low(), mid(), top()
        if was[0] is not None: ram[0] = bytes(mem[0:0x4000])
        else:                                        # what was written through a ROM is in the RAM behind it
            r0 = bytearray(ram[0]); new = bytes(mem[0:0x4000])
            if new != rom[0]:
                for a in range(0x1000, 0x2000):
                    if new[a] != rom[0][a] or a in hid: r0[a] = new[a]
                ram[0] = bytes(r0)
        ram[was[1]] = bytes(mem[0x4000:0x8000])
        if was[2] is not None: ram[was[2]] = bytes(mem[0xC000:0x10000])
        st.update(k); put(0, ram[0] if low() is not None else rom[0]); put(0x4000, ram[mid()]); put(0xC000, ram[top()] if top() is not None else page[rom[1]])
    import zxpack
    code = page[63]; r0 = bytearray(16384)
    for a, b, to in (("sh_c1", "sh_c2", "SH_C1"), ("sh_c2", "sh_c3", "SH_C2"), ("sh_c3", "sh_ce", "SH_T")): r0[sy[to]:sy[to] + sy[b] - sy[a]] = code[sy[a] - 0xC000:sy[b] - 0xC000]
    ram[0] = bytes(r0); put(0xB500, code[sy["sh_cod"] - 0xC000:sy["sh_cde"] - 0xC000]); n = G.B / "logo_n.inc"; n = {k: int(v) for k, v in re.findall(r"^(\w+)\s+equ\s+(-?\d+)", n.read_text(), re.M)}
    ram[6] = zxpack.decode(page[62][n["LOG_D"] - 0xC000:]).ljust(16384, b"\0"); put(0, rom[0]); put(0x4000, ram[1]); put(0xC000, page[62])
    stubs = {sy[k]: k for k in ("map_page", "bank_in", "bank_out", "b_rom")}; stops = {sy["og_1"]: "go", sy["ow_1"]: "show", sy["op_7"]: "end"}
    log = []

    def wrote(a, v):                                 # a marked place is not written by the module itself
        if (low() if a < 0x4000 else top()) is not None: mem[a] = v
        log.append((a, v))
    m.set_write_callback(wrote)
    for a, k in ((0, 0x4000), (0xC000, 0x4000)): m.mark_addrs(a, k, m.WRITE_MARK)
    for a in (*stubs, *stops): m.set_breakpoint(a)
    m.pc = G.ORG; m.sp = 0x9DFE; t = 0; clock = G.WHITE * FRAME; tl = G.timeline(); off = 250; step = -1; bad = []; late = []; n = 0; shapes = -1; costs = []; word = lambda a: mem[a] | mem[a + 1] << 8

    def flush():                                     # writes to a ROM's place: into the RAM behind it, the ROM stays
        nonlocal log
        q, log = log, []
        r = [None, None]
        for a, v in q:
            i, b = (0, 0) if a < 0x4000 else (1, 7 if st["cfg"] in (0xC1, 0xC3) else 3)
            if (low() if i == 0 else top()) is not None: continue
            if r[i] is None: r[i] = [b, bytearray(ram[b])]
            r[i][1][a & 0x3FFF] = v
        for i, x in enumerate(r):
            if x: ram[x[0]] = bytes(x[1]); put(0 if i == 0 else 0xC000, rom[0] if i == 0 else page[rom[1]])
    while True:
        u = m.frame_tick; m.ticks_to_stop = 40000; m.run(); d = (m.frame_tick - u) % 100000 / 4; n += d; clock += d; flush(); assert n < 3e6, hex(m.pc)
        if m.pc in stubs:
            k = stubs[m.pc]; v = m.af >> 8
            if low() is not None: ram[0] = bytes(mem[0:0x4000])
            ram[mid()] = bytes(mem[0x4000:0x8000])
            if top() is not None: ram[top()] = bytes(mem[0xC000:0x10000])
            if k == "map_page": rom[1] = v
            elif k == "bank_in": st["cfg"] = v
            elif k == "b_rom": st["off"] = mem[sy["W_ROM"]] if "W_ROM" in sy else v
            else: st["cfg"] = 0xC0
            if k == "b_rom": st["off"] = v
            put(0, ram[0] if low() is not None else rom[0]); put(0x4000, ram[mid()]); put(0xC000, ram[top()] if top() is not None else page[rom[1]])
            m.pc = mem[m.sp] | mem[m.sp + 1] << 8; m.sp += 2; n += 50; clock += 50; continue
        if m.pc not in stops: continue
        k = stops[m.pc]
        if k == "end": break
        if k == "go": put(sy["O_PH"], b"\1"); m.pc += 1; clock += FRAME; continue
        nxt, o, shw, pal = word(sy["SH_NXT"]), mem[sy["O_OFF"]], mem[sy["O_SHW"]], mem[sy["O_PAL"]]; step += 1; put(sy["SH_RDY"], b"\0"); m.pc += 1; put(sy["O_PAL"], b"\0")
        if pal: ship = pal == 2
        if pal != 3:
            ram[mid()] = bytes(mem[0x4000:0x8000]); g = ram[3 if shw == 0x30 else 1]; s = None
            if step < 160: want = G.T0 + 4 * step, 249 - step
            elif step < 159 + len(tl) + 0: want = 0, 0
            if ship and nxt >= tl[0][0]: shapes += 1; want = tl[shapes][:2]; s = tl[shapes][2]
            elif shapes >= 0: want = nxt, 0
            if (nxt, o) != tuple(want): bad.append(("time", step, nxt, o, want))
            w = [(r, l) for r, l in seen(o, s) if g[(r >> 3) * 64 + (r & 7) * 0x800:][:64] != l]
            if w: bad.append((nxt, o, shapes, len(w), "lines", w[0][0]))
        if clock > nxt * FRAME + FRAME and nxt > G.T0 + 28 and shapes < len(tl) - 1: late.append((nxt, round(clock / FRAME - nxt, 1)))
        costs.append(round(n)); n = 0; clock = max(clock, nxt * FRAME)
        if len(bad) > 5: break
    print(f"  {step + 1} steps, {shapes + 1} of {len(tl)} shapes; wrong {len(bad)} {bad[:5]}; too late {len(late)} {late[:6]}; NOPs at most {max(costs)}, the last ones {costs[-3:]}"); ok = not bad and not late and shapes + 1 == len(tl)
    print("[hwlogoz]", "VERIFIED" if ok else "DIVERGED"); return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
