#!/usr/bin/env python3
"""The end credits (Amiga 30951-33936) -> build/end_*.bin, .inc for src/hw/end.asm: 17 pages of text, 16 of them with a small picture; THE END; HARDWIRED;
then, where the original stays black, THE END in the title's letters (final()); after 12 seconds the music fades and the machine halts.
A page of 16K holds a picture (rows 0 - 13, from the screen's line 16 on, mode 0) and a text (78 lines without the gaps, rows 15 - 24, mode 1); two pages in turns,
a third one stays black.  In the text's part of the screen every line gets its own address and soft scroll (as src/hw/twist.asm): so a text comes apart and the
next one together: way(): 20 frames in which every line goes aside and up or down, and changes from the old text to the new one at its own time.
The packed pieces fill what other parts left of their pages (HOLES).  HARDWIRED is the intro's own picture, where hwshow.py put it (build/show_hw.json)."""
import functools
import json
import lzma
import math
import pathlib
import random
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]; B = ROOT / "build"; sys.path.insert(0, str(ROOT / "tools"))
import hwlight as L  # noqa: E402
import hwlogo as G  # noqa: E402

PAGE, ORG, CODE = 78, 0xEB00, 0xD00                      # end.asm: its page, where it begins, room for the program; then the texts
HOLES = [(78, ORG + CODE - 0xC000, 0x4000), (69, 0x3180, 0x4000), (94, 0x3440, 0x4000), (93, 0x3700, 0x4000), (77, 0x3740, 0x3B70), (83, 0x3760, 0x4000), (75, 0x3840, 0x4000), (73, 0x38A0, 0x4000), (71, 0x2950, 0x3000), (71, 0x3B00, 0x4000),
         (76, 0x39D0, 0x4000), (72, 0x3A20, 0x4000), (28, 0x29D8, 0x2FC0)]
OFF = 33433 - 4303                                       # the last page goes
# THE END's first step (it is there, white, 2 frames before), its going; HARDWIRED's (2 as well); its going
T_END, T_ENDO, T_HW, T_HWO = (v - 4303 for v in (33475, 33675, 33691, 33892)); BLACK = 33936 - 4303
T_LAST, SLOW = BLACK + 50, 4                              # ours: THE END in the title's letters comes on the black, a level in so many frames, and stays
T_FADE = T_LAST + 15 * SLOW + 600                         # 12 s of it, then the music fades (16 levels of 8 frames) and the machine halts
FIRST = 30969 - 4303                                     # the first text comes
TOP, LINES = 136, 112                                    # the lines with their own address
STEPS = 20
TEXT_AT, ROW = 1200, 80                                  # the text's place in its page
PAT, GLY, CEL, WAY = 0x4000, 0x5380, 0x56C0, 0x6000      # bank 7: the pattern, the letters, the pages' cells; the ways (made by the program)
PIC_Y, END_Y, HW_Y = 16, 40, 32                          # the screen's line that is a page's first


@functools.lru_cache(None)
def data(): return json.loads(lzma.decompress((ROOT / "data/end/end.xz").read_bytes()))


@functools.lru_cache(None)
def hardwired(): return json.loads((B / "show_hw.json").read_text())


@functools.lru_cache(None)
def chance():
    """-> for each line: how far aside (pixels, - 15 .. 15), up or down (lines), from which step on it is the new text's"""
    r = random.Random(1991); return [r.choice((-1, 1)) * r.randint(3, 15) for _ in range(LINES)], [r.randint(-9, 9) for _ in range(LINES - 1)] + [0], [r.randint(6, 15) for _ in range(LINES)]


def scaled(v, a): return (abs(v) * a * 26 >> 8) * (1 if v >= 0 else -1)      # v x a / 10 as the program's tables have it


def line(y):
    """the screen's line y -> the text's line, None: black"""
    y -= 149; return y // 16 * 13 + y % 16 if 0 <= y < 96 and y % 16 < 13 else None


def way(k):
    """step k (0: at rest) -> for each line: the text's line or None, pixels to the right, new?"""
    a = min(k, STEPS + 1 - k) if k else 0; x, v, t = chance(); return [(line(TOP + i + scaled(v[i], a)), scaled(x[i], a), k >= t[i]) for i in range(LINES)]


def entry(i, n, dx):
    """-> split address (words) in the page, scroll register for line i of these"""
    return (TEXT_AT + (n >> 3) * ROW >> 1) - (dx >> 3), 0x80 | ((n - TOP - i) & 7) << 4 | (dx & 7) * 2


@functools.lru_cache(None)
def pattern():
    """the pattern in mode 1, 78 lines of 64 bytes; where no letter ever is: what packs well"""
    o = []; old = "1" * 256
    for l in data()["pattern"]:
        q = []
        for x, c in enumerate(l): q.append(c if c != "." else q[-1] if x and l[x - 1] != "." else old[x])
        old = "".join(q); v = [int(c) for c in q]; o.append(bytes(sum((v[x + i] & 1) << 7 - i | (v[x + i] >> 1) << 3 - i for i in range(4)) for x in range(0, 256, 4)))
    return o


def texts(): return b"".join(pattern()) + b"".join(struct.pack(">13H", *g) for g in data()["glyphs"]) + bytes(c & 255 for p in data()["pages"] for c in p["cells"])


def text(n):
    """page n's 78 lines of 256 pens"""
    o = [[0] * 256 for _ in range(78)]; p = data(); pat = pattern()
    for k, c in enumerate(p["pages"][n]["cells"]):
        if c >= 0:
            for y in range(13):
                for x in range(16):
                    if p["glyphs"][c][y] >> 15 - x & 1: X = k % 16 * 16 + x; b = pat[k // 16 * 13 + y][X >> 2]; o[k // 16 * 13 + y][X] = (b >> 7 - (X & 3) & 1) + 2 * (b >> 3 - (X & 3) & 1)
    return o


def bytes0(l): return bytes(L.colour(int(l[x], 16)) & 0xAA | L.colour(int(l[x + 1], 16)) & 0x55 for x in range(0, len(l), 2))


def hw_pal(): return hardwired()["order"]                # HARDWIRED's inks: the intro's pens, as the recording's last picture has them


# letters in the title's proportions: closed outlines, 75 lines high, a line of 2 pixels
FIN = dict(T=(33, [[(0, 0), (33, 0), (33, 13), (25, 13), (25, 74), (8, 74), (8, 13), (0, 13)]]),
           H=(36, [[(0, 0), (16, 0), (16, 29), (20, 29), (20, 0), (36, 0), (36, 74), (20, 74), (20, 40), (16, 40), (16, 74), (0, 74)]]),
           E=(23, [[(0, 0), (23, 0), (23, 13), (14, 13), (14, 28), (23, 28), (23, 40), (14, 40), (14, 61), (23, 61), (23, 74), (0, 74)]]),
           N=(38, [[(0, 0), (15, 0), (23, 35), (23, 0), (38, 0), (38, 74), (23, 74), (15, 37), (15, 74), (0, 74)]]),
           D=(31, [[(0, 0), *((22 + 9 * math.sin(a * math.pi / 16), 9 - 9 * math.cos(a * math.pi / 16)) for a in range(9)), *((22 + 9 * math.cos(a * math.pi / 16), 65 + 9 * math.sin(a * math.pi / 16)) for a in range(9)), (0, 74)],
                   [(14, 13), (17, 13), (18, 15), (18, 59), (17, 61), (14, 61)]]))


@functools.lru_cache(None)
def final():
    """THE END in the title's letters -> 76 lines of pens 0-3"""
    o = [[0] * 236 for _ in range(76)]; x = 4
    for c in "THE END":
        if c == " ": x += 16; continue
        w, ps = FIN[c]; seg = [(*a, *b) for p in ps for a, b in zip(p, p[1:] + p[:1])]
        for i in range(-1, w + 2):
            for y in range(76):
                n = 0; near = [s for s in seg if min(s[0], s[2]) - 3 < i < max(s[0], s[2]) + 3 and min(s[1], s[3]) - 4 < y < max(s[1], s[3]) + 4]
                for k in range(16):
                    u, v = i - 0.5 + (k % 4 - 1.5) / 4, y - 0.5 + (k // 4 - 1.5) / 4
                    for a, b, e, f in near:
                        l = (e - a) ** 2 + (f - b) ** 2; q = max(0, min(1, ((u - a) * (e - a) + (v - b) * (f - b)) / l)); dx, dy = abs(u - a - q * (e - a)), abs(v - b - q * (f - b))
                        if max(dx, dy) <= 1 if a == e or b == f else dx * dx + dy * dy <= 1.1: n += 1; break
                o[y][x + i] = max(o[y][x + i], (3 * n + 8) // 16)
        x += w + 4
    return ["".join(str(v) for v in r[:(x + 3) // 4 * 4]) for r in o]


def last():
    """the last picture: like the credits' ones, but mode 1"""
    o = final(); w = len(o[0]) // 4; return dict(name="last", x=4 * ((80 - w) // 2), y=128 - len(o) // 2, pens=o, pal=[0, 0x555, 0xAAA, 0xFFF])


def bytes1(l): v = [int(c) for c in l]; return bytes(sum((v[x + i] & 1) << 7 - i | (v[x + i] >> 1) << 3 - i for i in range(4)) for x in range(0, len(v), 4))


def main():
    import zxpack
    pack = lambda b: zxpack.encode(b, 64); db = lambda v: "".join(f"        defb  {','.join(str(x) for x in v[i:i + 16])}\n" for i in range(0, len(v), 16)); word = lambda c: bytes(((c >> 8) << 4 | c & 15, c >> 4 & 15))
    d = data(); hw = hardwired(); raw = texts(); assert len(raw) <= WAY - PAT and CEL == GLY + 26 * len(d["glyphs"]), len(d["glyphs"]); blobs = {"text": pack(raw)}; pal = {}
    for p in d["pics"] + [last()]:
        r = [(bytes1 if p["name"] == "last" else bytes0)(l) for l in p["pens"]]; blobs[p["name"]] = pack(bytes(r[y][x] for x in range(len(r[0])) for y in range(len(r)))); pal[p["name"]] = (p["pal"] + [0] * 16)[:16]
    room = [list(h) for h in HOLES]; out = [b""] * len(room); at = {}

    def put(name, z):
        k = min((k for k, (_, a, b) in enumerate(room) if b - a >= len(z)), key=lambda k: room[k][2] - room[k][1], default=None)
        if k is None: raise SystemExit(f"hwend: no room for {name}, {len(z)} bytes; left {[(p, b - a) for p, a, b in room]}")
        at[name] = room[k][0], 0xC000 + room[k][1]; room[k][1] += len(z); out[k] += z
    for name in sorted(blobs, key=lambda n: -len(blobs[n])): put(name, blobs[name])
    args = [f"{PAGE}+{ORG - 0xC000:#x}:build/end_o.bin"]; (B / "end_d.bin").write_bytes(out[0])
    for k, z in enumerate(out):
        if k and z: (B / f"end_{k}.bin").write_bytes(z); args.append(f"{HOLES[k][0]}+{HOLES[k][1]:#x}:build/end_{k}.bin")
    (B / "end_args.txt").write_text(" ".join(args) + "\n"); byname = {p["name"]: p for p in d["pics"] + [last()]}
    t = "e_pgs:                             ; a page: when it comes; the picture's page, address, place, bytes a line, lines; inks\n"
    for p in d["pages"][1:] + [dict(name="theend", start=0), dict(name="last", start=T_LAST + 4303)]:
        q = byname[p["name"]]; y = q["y"] - dict(theend=END_Y, last=HW_Y).get(p["name"], PIC_Y); w, h = len(q["pens"][0]) // (4 if p["name"] == "last" else 2), len(q["pens"])
        t += f"        defw  {max(0, p['start'] - 4303)}\n        defb  {at[p['name']][0]}\n        defw  {at[p['name']][1]},{(y >> 3) * 80 + (y & 7) * 0x800 + q['x'] // 4}\n        defb  {w},{h}\n" + db(b"".join(map(word, pal[p["name"]])))
    x, v, n = chance(); fix = bytes.fromhex(hw["fix"])
    t += "e_hpal:\n" + db(b"".join(map(word, hw_pal()))) + "e_fix:\n" + db(fix) + "e_ink:\n" + db(b"".join(map(word, d["inks"]))) + "e_rnd:\n" + db(bytes(a & 255 for a in x)) + db(bytes(a & 255 for a in v)) + db(bytes(n))
    (B / "end_t.inc").write_text(t)
    eq = dict(END_ORG=ORG, END_T0=G.END + 2, END_D=ORG + CODE, END_N=len(d["pages"]) - 1, END_P1=FIRST, END_OFF=OFF, END_T1=T_END, END_T2=T_ENDO, END_T3=T_HW, END_T4=T_HWO, END_TF=T_FADE, END_TPG=at["text"][0], END_TAT=at["text"][1], END_HPG=hw["page"], END_HAT=hw["at"], END_HN=hw["lists"], E_PAT=PAT, E_GLY=GLY, E_CEL=CEL, E_WAY=WAY,
              E_SLOW=SLOW, E_TOP=TOP, E_LIN=LINES, E_STP=STEPS)
    (B / "end_n.inc").write_text("".join(f"{k:12} equ   {v}\n" for k, v in eq.items()))
    print(f"  the end: {len(blobs)} pieces, {sum(map(len, blobs.values()))} bytes (texts {len(blobs['text'])}); left {[(p, b - a) for p, a, b in room if b - a > 200]}")


if __name__ == "__main__":
    main()
