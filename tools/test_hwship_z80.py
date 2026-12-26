#!/usr/bin/env python3
"""[hwshipz]: src/hw/cubedraw.inc as src/hw/ship.asm uses it (LIGHT, SHIP), in the z80 module against tools/hwship.py's model: every shape of the ship, one after
the other into the two buffers over a picture (here: noise), all bytes of the buffer; the clean picture stays as it is.  Tells the NOPs."""
import json
import pathlib
import random
import re
import subprocess
import sys

import z80

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import hwship as D  # noqa: E402
B = ROOT / "build"; L = D.L; BACK = 0x9FF0


def picture(q, clean):
    o = bytearray(clean)
    for y, l in enumerate(q.xs):
        if y >= D.PAIRS: assert not l; continue
        a = (y >> 2) * 80 + (y & 3) * 0x1000
        for x, p in enumerate(L.paint(l, D.WIDE)):
            if p:
                k = 0x55 if x & 1 else 0xAA; v = L.colour(p) & k; i = a + (x >> 1)
                for z in (i, i + 0x800): o[z] = o[z] & ~k & 255 | v
    return bytes(o)


def records():
    """ship.asm's m_rec and m_man with the real pages: every record, every picture of the man as the tool has them -> what is wrong, NOPs"""
    sy = {k: int(v, 16) & 65535 for f in ("kern.inc", "bobs_s.inc", "ship_o.sym") for k, v in re.findall(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text() if (B / f).exists() else "", re.M)}
    m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block; kern = (B / "hwm.bin").read_bytes()[:0x4000]; page = {p: (B / f"ship_{'o' if p == D.PAGE else p}.bin").read_bytes().ljust(16384, b"\0") for p in (D.PAGE, *D.PAGES)}
    bank = {k: bytes(16384) for k in (0xC4, 0xC5, "asic")}; now = [0xC4, False]; put(0, kern); put(0xC000, page[D.PAGE]); put(0xB500, page[D.PAGE][sy["sh_cod"] - 0xC000:sy["sh_cde"] - 0xC000])
    put(sy["C_PTS"], bytes(64)); put(sy["C_PGN"], b"\xBC"); put(sy["C_SN"], b"\xA0"); put(sy["SH_SS"], b"\0"); stubs = {sy[k]: k for k in ("map_page", "bank_in", "bank_out")}; ptp = sy["C_PTP"] << 8
    for a in (BACK, *stubs): m.set_breakpoint(a)

    def window(b): bank["asic" if now[1] else now[0]] = bytes(mem[0x4000:0x8000]); return put(0x4000, bank[b])

    def call(name):
        put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = sy[name]; n = 0
        while m.pc != BACK:
            t = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - t) % 100000; assert n < 4e6, (name, hex(m.pc)); v = m.af >> 8
            if m.pc not in stubs: continue
            k = stubs[m.pc]
            if k == "map_page": put(0xC000, page[v])
            elif k == "bank_in": window(v); now[:] = v, False
            else: window("asic"); now[1] = True
            m.pc = mem[m.sp] | mem[m.sp + 1] << 8; m.sp += 2; n += 200
        return n // 4
    bad = []; cost = []; low = bytes(256)
    lim = lambda v: put(sy["SH_SB"] + 15, v.to_bytes(2, "little")); num = {k: int(v) for k, v in re.findall(r"^(\w+)\s+equ\s+(-?\d+)", (B / "ship_n.inc").read_text(), re.M)}
    for scene in D.LAG:
        tl = D.timeline(scene); times = [t for t, _, _ in tl]
        for i, (t, _, q) in enumerate(tl):
            put(ptp, low); cost.append(call("m_rec")); low = bytes(mem[ptp:ptp + 256]); a, b = D.pages(q); pg = mem[sy["C_PGN"]] << 8; g, h = bytes(mem[ptp:ptp + len(a)]), bytes(mem[pg:pg + len(b)]); put(ptp, kern[ptp:ptp + 256]); g = bytes(x if not D.HEAD <= k < D.HEAD + 2 * (max(q.pts.values(), default=-1) + 1) or (k - D.HEAD) // 2 in q.pts.values() else 0 for k, x in enumerate(g)); w = (times[i + 1:] + [times[-1] + 2])[0] - t
            if g[11:] != a[11:] or h != b or mem[sy["SH_W"]] != min(255, w): bad.append((scene, i, [(k, x, y) for k, (x, y) in enumerate(zip(g, a)) if x != y and k > 10][:5], [(k, x, y) for k, (x, y) in enumerate(zip(h, b)) if x != y][:5], mem[sy["SH_W"]], w)); return bad, cost
            if scene == "hangar" and not i:
                lim(num["SHM_L"]); at = 0
                for k, (u, r) in enumerate(D.man()):
                    cost.append(call("m_man")); at ^= 8; x = bank["asic"]; n = r[0]
                    for j in range(8):
                        z = r[1 + 131 * j:][:131]; reg = x[0x2000 + 8 * (at + j):][:4]
                        if j < n and (reg[:3] != z[:3] or bytes(v & 15 for v in x[(at + j) * 256:][:256]) != bytes(v for c in z[3:] for v in (c >> 4, c & 15))) or j >= n and reg[3] != 1: bad.append(("man", k, j, reg.hex(), z[:3].hex()))
                    put(sy["SH_SS"], bytes([at]))
                lim(num["SHB_L"])
    return bad, cost


def program():
    """the drawing as ship.asm calls it, with its banks: m_rec, m_drw in turn, the man's pictures between; every buffer against the model"""
    sy = {k: int(v, 16) & 65535 for f in ("kern.inc", "bobs_s.inc", "ship_o.sym") for k, v in re.findall(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
    m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block; page = {p: (B / f"ship_{'o' if p == D.PAGE else p}.bin").read_bytes().ljust(16384, b"\0") for p in (D.PAGE, *D.PAGES)}
    ram = {k: bytes(16384) for k in (0, 1, 3, 4, 5, 6, 7, "asic")}; rom = [(B / "hwm.bin").read_bytes()[:0x4000], D.PAGE]; st = dict(cfg=0xC0, off=0, asic=False); ptp = sy["C_PTP"] << 8
    low = lambda: 0 if st["off"] & 4 else None
    mid = lambda: "asic" if st["asic"] else {0xC0: 1, 0xC1: 1, 0xC3: 3}.get(st["cfg"], st["cfg"] - 0xC0)
    top = lambda: (7 if st["cfg"] in (0xC1, 0xC3) else 3) if st["off"] & 8 else None

    NO = 0

    def change(**k):
        was = low(), mid(), top()
        for a, w in zip((0, 0x4000, 0xC000), was):
            if w is not None: ram[w] = bytes(mem[a:a + 0x4000])
            elif a == 0xC000 and st.get("through") and rom[1] == 99: b = 7 if st["cfg"] in (0xC1, 0xC3) else 3; ram[b] = bytes(v if v != NO else o for v, o in zip(mem[a:], ram[b])); put(a, page[99])
            elif not a and st.get("through"): ram[0] = bytes(v if v != NO else o for v, o in zip(mem[:0x4000], ram[0])); put(0, rom[0])      # (what is written there goes to the RAM below)
        st.update(k)
        for a, w, r, o in ((0, low(), rom[0], was[0]), (0x4000, mid(), None, was[1]), (0xC000, top(), page[rom[1]], 9)):
            if w != o: put(a, ram[w] if w is not None else r)              # (what is written to a ROM's place stays readable until it changes)
    code = page[D.PAGE]; r0 = bytearray(16384)
    for a, b, to in (("sh_c1", "sh_c2", "SH_C1"), ("sh_c2", "sh_c3", "SH_C2"), ("sh_c3", "sh_ce", "SH_T")): r0[sy[to]:sy[to] + sy[b] - sy[a]] = code[sy[a] - 0xC000:sy[b] - 0xC000]
    ram[0] = bytes(r0); put(0, rom[0]); put(0xC000, code); put(0xB500, code[sy["sh_cod"] - 0xC000:sy["sh_cde"] - 0xC000]); stubs = {sy[k]: k for k in ("map_page", "bank_in", "bank_out", "b_rom")}
    for a in (BACK, *stubs): m.set_breakpoint(a)
    random.seed(7); clean = bytes(random.randrange(256) for _ in range(16384)); num = {k: int(v) for k, v in re.findall(r"^(\w+)\s+equ\s+(-?\d+)", (B / "ship_n.inc").read_text(), re.M)}; bad = []

    def call(name):
        put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = sy[name]; n = 0
        while m.pc != BACK:
            t = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - t) % 100000; assert n < 4e6, (name, hex(m.pc)); v = m.af >> 8
            if m.pc not in stubs: continue
            k = stubs[m.pc]
            if k == "map_page": rom[1] = v; change()
            elif k == "bank_in": change(cfg=v, asic=False)
            elif k == "b_rom": change(off=v)
            else: change(cfg=0xC0, asic=True)
            m.pc = mem[m.sp] | mem[m.sp + 1] << 8; m.sp += 2; n += 200
        return n // 4
    for scene in D.LAG:
        change(); ram[1] = ram[3] = ram[7] = clean; put(0x4000, ram[mid()]); call("m_tab"); first = scene != "castle"; put(sy["C_BUF"], bytes([first])); buf = {}
        for i, (t, _, q) in enumerate(D.timeline(scene)):
            put(ptp, ram[0][ptp:ptp + 256]); call("m_rec"); r0 = bytearray(ram[0]); r0[ptp:ptp + 256] = mem[ptp:ptp + 256]; ram[0] = bytes(r0)
            call("m_drw"); change(); w = picture(q, clean); g = ram[1 if (i + first) & 1 else 3]
            if g != w or ram[7] != clean: bad.append((scene, i, sum(x != y for x, y in zip(g, w)))); return bad
            if scene == "hangar" and not i:
                put(sy["SH_SB"] + 15, num["SHM_L"].to_bytes(2, "little"))
                for _ in D.man(): call("m_man")
                put(sy["SH_SB"] + 15, num["SHB_L"].to_bytes(2, "little"))
    # the doors: their ready-made code, unpacked by m_unp, every step of it in both buffers and their lower parts
    change(cfg=0xC0, asic=False); put(sy["D_RAM"], code[sy["d_cod"] - 0xC000:sy["d_cde"] - 0xC000]); pens = [[int(c, 16) for c in l] for l in D.pics()["pics"]["doors"]["pens"]]
    def screen(n):
        o = [bytearray(16384), bytearray(16384)]
        for y, l in enumerate(D.H.moved(pens, n, D.D_LIGHT)):
            v = y - 200 * (y >= 200); k = (v >> 3) * 80 + (v & 7) * 0x800; o[y >= 200][k:k + 80] = bytes(D.L.colour(l[x]) & 0xAA | D.L.colour(l[x + 1]) & 0x55 for x in range(0, 160, 2))
        return o
    for f in (B / "door_args.txt").read_text().split(): p, a, fn = re.match(r"(\d+)\+(0x\w+):(.*)", f).groups(); q = bytearray(page.get(int(p), bytes(16384))); z = (D.ROOT / fn).read_bytes(); q[int(a, 16):int(a, 16) + len(z)] = z; page[int(p)] = bytes(q)
    NO = next(v for v in range(1, 256) if all(v not in p for n in (0, 1, 2) for p in screen(n)))      # what a ROM reads as here: no byte of the picture
    here = D.door_code()[0]; up = D.door_screen()
    def unpack(name, hl):
        m.hl = hl; call(name); hl = m.hl; change(cfg=0xC0, asic=False); return hl
    unpack("m_unp", sy["sh_ded"]); edges = D.edge_sprites(); got = ram[7][:len(edges)] == edges; unpack("m_unp", sy["sh_da1"]); hl = unpack("m_unp", sy["sh_dpc"])
    put(sy["D_TMP"], code[sy["p_cod"] - 0xC000:sy["p_cde"] - 0xC000]); hl = unpack("m_unp", hl)
    for _ in range(3): hl = unpack("m_phr", hl)
    put(0xA200, ram[5][0x3000:0x3F00]); parts = ram[6], ram[5][0x2000:], ram[7], bytes(mem[0xA200:0xB100])
    for g, c, name in zip((ram[3], *parts), (bytes(up[:2000]), *(c for o in here for c in o["code"])), ("picture", "a1", "a2", "b1", "b2")):
        if g[:len(c)] != c or not got: bad.append(("the doors, unpacked", name, got, [(i, g[i], c[i]) for i in range(len(c)) if g[i] != c[i]][:4], sum(x != y for x, y in zip(g, c)))); return bad
    rom[0] = bytes([NO]) * 16384; put(0, rom[0]); st["through"] = True      # (the kernel's calls are all stubs by now)
    up, low_ = screen(0); ram[3] = bytes(up); ram[0] = bytes(low_); L_ = D.D_L; W = D.L.colour(D.D_LIGHT)
    for y in range(256):                         # (m_beg's light in the middle, under the ROM: this model would lose it)
        v = y - 200 * (y >= 200); k = (v >> 3) * 80 + (v & 7) * 0x800 + L_; g = bytearray(ram[0 if y >= 200 else 3]); g[k:k + D.D_R - L_] = bytes([W]) * (D.D_R - L_); ram[0 if y >= 200 else 3] = bytes(g)
    change(); call("m_bg2"); change(cfg=0xC0, asic=False); page[99] = bytes([NO]) * 16384; rom[1] = 99; put(0xC000, page[99])
    for n in range(1, D.H.STEPS + 1):
        m.af = (n >> 1) << 8; m.hl = sy["n_p1" if n & 1 else "n_p0"]; call("n_go"); change(cfg=0xC0, asic=False); w = screen(n); o = 0x230 * (n & 1); g = ram[1 if n & 1 else 3], ram[0]
        for y in range(256):
            v = y - 200 * (y >= 200); k = (v >> 3) * 80 + (v & 7) * 0x800; d = k + o * (y >= 200)
            off = [x for x in range(80) if g[y >= 200][d + x] != w[y >= 200][k + x]]
            if off: bad.append(("doors", n, y, off)); break
        if len(bad) > 5: break
    return bad


def main():
    subprocess.run([str(ROOT / "tools/sjasmplus"), "--nologo", "--msg=err", "-Isrc", "-Isrc/hw", "-Ibuild", "--raw=build/ship_t.bin", "--sym=build/ship_t.sym", "src/hw/ship_t.asm"], cwd=ROOT, check=True)
    s = {m[1]: int(m[2], 16) & 65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / "ship_t.sym").read_text(), re.M)}; code = (B / "ship_t.bin").read_bytes()
    m = z80.Z80Machine(); mem = m.memory; put = m.set_memory_block; put(0, b"\0" * 65536); m.set_breakpoint(BACK); random.seed(5); clean = bytes(random.randrange(256) for _ in range(16384)); put(0xC000, clean)
    for a, b, to in (("sh_c1", "sh_c2", "SH_C1"), ("sh_c2", "sh_c3", "SH_C2"), ("sh_c3", "sh_ce", "SH_T")): put(s[to], code[s[a]:s[b]])

    def call(name):
        put(0x9DFC, bytes((BACK & 255, BACK >> 8))); m.sp = 0x9DFC; m.pc = s[name]; n = 0
        while m.pc != BACK:
            t = m.frame_tick; m.ticks_to_stop = 60000; m.run(); n += (m.frame_tick - t) % 100000; assert n < 4e6, (name, hex(m.pc))
        return n // 4

    call("c_tabs"); ok = True; feat = []
    for scene in D.LAG:
        buf = [clean] * 2; tl = D.timeline(scene); cost = []; bad = []
        call("c_tabs")
        for i, (t, _, q) in enumerate(tl):
            a, b = D.pages(q); put(s["C_PTP"] << 8, a); put(mem[s["C_PGN"]] << 8, b); put(s["C_ED"], bytes([len(a) - 3 * len(q.use)])); put(s["C_BUF"], bytes([i & 1])); put(0x4000, buf[i & 1])
            n = call("c_shape"); g = bytes(mem[0x4000:0x8000]); w = picture(q, clean); buf[i & 1] = w; cost.append(n); feat.append((n, D.work(q, tl[i - 2][2] if i > 1 else L.Empty)))
            if g != w or bytes(mem[0xC000:0x10000]) != clean: bad.append((t, sum(x != y for x, y in zip(g, w))))
        T = [t for t, _, _ in tl]; late = [(T[i], n, (T[i] - T[i - 1]) * D.FREE[scene]) for i, n in enumerate(cost) if i and n + D.BUILD > (T[i] - T[i - 1]) * D.FREE[scene]]; c = sorted(cost); ok &= not bad and not late
        print(f"  {scene}: {len(tl)} shapes, {len(bad)} wrong {bad[:4]}; T / 4 mean {sum(c) // len(c)}, 90 % {c[len(c) * 9 // 10]}, most {c[-1]}; longer than their time: {len(late)} {late[:4]}")
    if len(sys.argv) > 1: pathlib.Path(sys.argv[1]).write_text(json.dumps(feat))
    rb, rc = records(); print(f"  the data unpacked and put together, the man: {len(rc)}, wrong {rb[:4]}; T / 4 mean {sum(rc) // len(rc)}, most {max(rc)}"); ok &= not rb
    rb = program(); print(f"  as the program does it, with its banks: wrong {rb}"); ok &= not rb
    print("[hwshipz]", "VERIFIED" if ok else "DIVERGED"); return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
