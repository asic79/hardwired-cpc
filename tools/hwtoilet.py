#!/usr/bin/env python3
"""[hwtoilet]: Hardwired's raytraced toilet: the pictures for src/hw/toilet.asm and a model.
    hwtoilet.py          write build/toi_n.inc, toi_t.inc, toi_30.bin, toi_31.bin, .. (before the assembly)
    hwtoilet.py check    the assembled code in a Z80 emulator against the model
One turn of 36 pictures (tools/amiga/toilet_data.py), 3 frames each, 86 x 70 pixels of
mode 0: two of the original's across, every picture line shown twice.
Two screens, so a picture is stored as what differs from the one two before: for each of
the 70 lines the number of runs, then for each: bytes to skip, how many, the bytes.  While the
window opens a second one like it brings the lines it uncovers; closing needs none.
The first kind is not packed but written straight from the cart page: unpacked first, a
picture took up to 42000 NOPs, more than three frames leave (about 38000)."""
import functools
import lzma
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import zxpack  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"
PAGES, CODE = (30, 31, 68, 69), 0x580         # cart pages; the first one begins with the code
N, W, H, T0 = 36, 43, 70, 5652            # pictures, bytes, lines; picture n comes at T0 + 3n
FIRST, LAST = 1, 247
X, Y, GAP = 20, 40, 4                     # its byte, its cart line; differences so near are one run
BG = 0x104


@functools.lru_cache(None)
def data():
    d = lzma.open(ROOT / "data/toilet/toilet.xz").read(); assert d[:4] == b"HWT1"
    n = struct.unpack("<H", d[4:6])[0]; inks = struct.unpack(f"<{n}H", d[6:6 + 2 * n]); return [tuple(c >> s & 15 for s in (8, 4, 0)) for c in inks], d[6 + 2 * n:]


@functools.lru_cache(None)
def small():
    """-> 36 pictures of 70 x 86 colours, 4 x the sum of each four pixels"""
    inks, d = data(); out = []
    for k in range(N):
        p = d[k * 172 * 140:][:172 * 140]
        out.append([[tuple(sum(inks[p[172 * (2 * y + j) + 2 * x + i]][c] for i in (0, 1) for j in (0, 1)) for c in range(3)) for x in range(86)] for y in range(70)])
    return out


@functools.lru_cache(None)
def pens():
    """-> 16 inks 0xRGB: the blue, black, 14 found by k-means over all pictures"""
    n = {}
    for p in small():
        for r in p:
            for c in r:
                n[c] = n.get(c, 0) + 1
    dist = lambda a, b: 3 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 2 * (a[2] - b[2]) ** 2
    c = [(0, 0, 0)] + [tuple(4 * (v >> s & 15) for s in (8, 4, 0)) for v in (0x222, 0x333, 0x555, 0x777, 0x999, 0xBBB, 0xDDD, 0xFFF, 0x121, 0x353, 0x464, 0x575, 0x7A7, 0x8B7)]
    for _ in range(12):
        s = [[0, 0, 0, 0] for _ in c]
        for v, m in n.items():
            q = s[min(range(len(c)), key=lambda i: dist(c[i], v))]
            for i in range(3):
                q[i] += m * v[i]
            q[3] += m
        c = [(0, 0, 0)] + [tuple(4 * round(q[i] / max(q[3], 1) / 4) for i in range(3)) for q in s[1:]]
    near = {v: 1 + min(range(len(c)), key=lambda i: dist(c[i], v)) for v in n}
    return [BG] + [(a // 4) << 8 | (b // 4) << 4 | d // 4 for a, b, d in c], near


def mode0(a, b): return sum((a >> i & 1) << s | (b >> i & 1) << s - 1 for i, s in enumerate((7, 3, 5, 1)))


@functools.lru_cache(None)
def pictures():
    """-> 36 pictures: 70 lines of 43 bytes"""
    near = pens()[1]; return [[bytes(mode0(near[r[2 * i]], near[r[2 * i + 1]]) for i in range(W)) for r in p] for p in small()]


def edge(n):
    """-> the window's first line in picture n (its last is 69 - that); 35: closed"""
    if not FIRST <= n <= LAST:
        return 35
    return max(0, (67 - 3 * n + 1) // 2, (3 * n - 673 + 1) // 2)


def runs(new, old):
    o = bytearray(); d = [i for i in range(W) if new[i] != old[i]]; r = []
    for i in d:
        if r and i - r[-1][1] <= GAP:
            r[-1][1] = i
        else:
            r.append([i, i])
    o.append(len(r)); at = 0
    for a, b in r:
        o += bytes((a - at, b + 1 - a)) + new[a:b + 1]; at = b + 1
    return bytes(o)


def whole(row): return bytes((1, 0, W)) + row


@functools.lru_cache(None)
def streams():
    """-> what differs, for pictures 0-35;  the uncovered lines, for FIRST .. while it opens"""
    p = pictures(); a = [b"".join(runs(p[k][y], p[k - 2][y]) for y in range(H)) for k in range(N)]; b = []; n = FIRST
    while edge(n - 2) > 0:
        e, f = edge(n), edge(n - 2); b.append(b"".join(whole(p[n % N][y]) if e <= y < f or 69 - f < y <= 69 - e else b"\0" for y in range(H))); n += 1
    return a, b


def shown(n):
    """-> the 70 lines of picture n in its window"""
    e = edge(n); return [pictures()[n % N][y] if e <= y <= 69 - e else bytes(W) for y in range(H)]


def plus(c): return (c >> 4 & 15) << 8 | (c >> 8) << 4 | c & 15


def main():
    a, b = streams(); z = a + [zxpack.encode(s) for s in b]; assert all(zxpack.decode(p) == s for p, s in zip(z[N:], b))
    pg = [bytearray(CODE)] + [bytearray() for _ in PAGES[1:]]; tab = []
    for s in z:
        i = next(i for i, p in enumerate(pg) if len(p) + len(s) <= 0x4000); tab.append((PAGES[i], 0xC000 + len(pg[i]))); pg[i] += s
    for p, q in zip(PAGES, pg):
        (B / f"toi_{p}.bin").write_bytes(q[CODE:] if p == PAGES[0] else q)
    inks = [plus(c) for c in pens()[0]]
    (B / "toi_t.inc").write_text("; tools/hwtoilet.py: page, address of each picture's record, then of the uncovered lines\ntt_tab:\n" + "".join(f" defb {p}\n defw {q}\n" for p, q in tab)
                                 + "tt_rows:\n" + "".join(f" defw {((Y + 2 * y) & 7) * 0x800 + (Y + 2 * y - 8 >> 3) * 80 + X}\n" for y in range(H)) + "tt_ink:\n defw " + ",".join(map(str, inks)) + "\n")
    (B / "toi_n.inc").write_text("; tools/hwtoilet.py\n" + "".join(f"{k} equ {v}\n" for k, v in dict(TOI_PAGE=PAGES[0], TOI_CODE=CODE, TOI_MAX=max(map(len, b)), TOI_T0=T0, TOI_N1=FIRST, TOI_N2=LAST, TOI_OPEN=len(b), TOI_CL=next(n for n in range(100, 300) if edge(n)) - 2).items()))
    print(f"  the toilet: {len(z)} records, {sum(map(len, a + b))} bytes, the uncovered lines packed: {sum(map(len, z))}; pages " + ", ".join(f"{p}: {len(q)}" for p, q in zip(PAGES, pg)) + f"; the longest {max(map(len, a + b))}")
    print("  inks", " ".join("%03X" % c for c in pens()[0]))


def check():
    """The player on the z80 module, all pictures one after the other, into both screens."""
    import re
    import z80
    sym = lambda f: {m[1]: int(m[2], 16) & 0xFFFF for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", (B / f).read_text(), re.M)}
    s, m = sym("toilet_o.sym"), z80.Z80Machine(); put, mem = m.set_memory_block, m.memory; pages = dict(zip(PAGES, [(B / f).read_bytes().ljust(0x4000, b"\0") for f in ("toilet.bin", *(f"toi_{p}.bin" for p in PAGES[1:]))]))
    put(0, (B / "hwm.bin").read_bytes()[:0x4000]); put(s["SPL_ORG"], (B / "spl_o.bin").read_bytes()); at = s["ti_p"] - 0xC000; put(s["T_ORG"], pages[PAGES[0]][at:at + s["tp_end"] - s["T_ORG"]])
    rom = pages[PAGES[0]]; put(0xC000, rom); low = bytes(mem[:0x4000]); wrote = []; ram = [bytearray(0x4000), bytearray(0x4000)]
    for a in (0, 0xC000):
        m.mark_addrs(a, 0x4000, m.WRITE_MARK)
    m.set_write_callback(lambda a, v: wrote.append((a, v)))
    m.sp = 0xBFF0; m.pc = s["t_l"]; put(s["S_SCR"], b"\1"); T, bad, n = [], 0, FIRST
    while n <= LAST + 2:
        k = 0; m.ticks_to_stop = 1
        while m.pc != s["tl_7"]:
            if m.pc == s["map_page"]:
                rom = pages[m.a]; put(0xC000, rom); wrote.clear(); m.pc = int.from_bytes(mem[m.sp:m.sp + 2], "little"); m.sp += 2; k += 30
                continue
            o = mem[m.pc]; t = m.frame_tick; m.ticks_to_stop = 1; m.run(); t = (m.frame_tick - t) % 100000; k += (t + 3 >> 2) + (o & 0xCF == 0xC5 or o & 0xC7 == 0xC0 and t == 11 or o == 0x10 and t == 8)
            while wrote:                  # the ROMs are still there
                a, v = wrote.pop(); hi = a >> 15; ram[hi][a & 0x3FFF] = v; put(a, (rom if hi else low)[a & 0x3FFF:][:1])
        scr = ram[1 if mem[s["S_SCR"]] == 0 else 0]; want = bytearray(0x4000)
        for y, r in enumerate(shown(n)):
            for j in (0, 1):
                l = Y + 2 * y + j; at = (l & 7) * 0x800 + (l - 8 >> 3) * 80 + X; want[at:at + W] = r
        due = int.from_bytes(mem[s["T_DUE"]:][:2], "little")
        if scr != want or due != T0 + 3 * n - 1:
            bad += 1
            if bad < 6:
                print(f"  picture {n}: {sum(a != b for a, b in zip(scr, want))} bytes wrong, due {due}")
        T.append(k); n += 1; put(s["S_RDY"], b"\0"); m.pc = s["tl_10"]
        for _ in range(60):               # to the next one's beginning
            if m.pc in (s["t_l"], s["tl_9"]):
                break
            m.ticks_to_stop = 1; m.run(); wrote.clear()
    v = sorted(T); print(f"  {len(T)} pictures, {bad} wrong; NOPs: median {v[len(v) // 2]}, most {v[-1]} (three frames have about 38000 beside the interrupts)")
    late = d = 0
    for k in T:                           # how late a picture is at worst, one 38000 each
        d = max(0, d + k - 38000); late = max(late, d)
    ok = not bad and late < 6000; print(f"  at worst {late} NOPs late"); print("[hwtoilet]", "VERIFIED" if ok else "DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(check() if sys.argv[1:] == ["check"] else main())
