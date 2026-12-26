#!/usr/bin/env python3
"""[hwstills]: screenshots build/shots/{t,ace}_FRAME.png (hw_probe.py /
acerun.py) of the intro = the stream of tools/hwshow.py played in Python:
every pixel, ink and sprite of that very frame."""
import glob
import pathlib
import re
import sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hwshow as S  # noqa: E402

INTRO = int(re.search(r"INTRO_N equ\s+(\d+)", (ROOT / "build/intro_n.inc").read_text())[1])
X0, Y0, _, _ = (S.TEXT[2] - 20), S.TEXT[3], 0, 0
UN = {}
for _b in range(256):
    UN[_b] = (S.PEN[_b & 0xAA], S.PEN[_b & 0x55])


def ink(b, i):
    return (b[2 * i] >> 4) * 17, (b[2 * i + 1] & 15) * 17, (b[2 * i] & 15) * 17


def picture(ram, r12, inks, mag, asic, mode):
    """320 x 172 colours."""
    c = [ink(inks, i) for i in range(32)]
    out = []
    for y in range(S.H):
        a = (r12 << 10) + ((y + 10 & 7) << 11 | (y + 10 >> 3) * 80)
        if mode:
            row = [c[(b >> 7 - i & 1) | (b >> 3 - i & 1) << 1] for b in ram[a:a + 80] for i in range(4)]
        else:
            row = [c[p] for b in ram[a:a + 80] for p in UN[b] for _ in (0, 1)]
        if mag and Y0 <= y < Y0 + 16:
            for s in range(S.TEXT[4]):
                for x in range(16):
                    if p := asic[s * 256 + (y - Y0) * 16 + x]:
                        row[X0 + s * 16 + x] = c[16 + p]
        out.append(row)
    return out


def frames(want):
    """{frame: picture} of the stream, for the frames in want."""
    B = ROOT / "build"
    n = {}
    exec("\n".join(re.sub(r"(\w+)\s+equ (\d+)", r"n['\1']=\2", l) for l in (B / "show_n.inc").read_text().splitlines()
                   if " equ " in l), {"n": n})
    d = b"".join((B / f"show_{k}.bin").read_bytes() for k in (1, 20))
    pages = [d[i:i + S.PAGE] for i in range(0, len(d), S.PAGE)]
    out, last = {}, n["SHOW_N"] - 1
    for f, *state in S.play(pages, n["SHOW_PRE"]):
        if f in want or f == last:
            out[f] = picture(*state)
        if f == last:
            break
    return out, last


def rows_off(png, pic, ox, oy, tol):
    p = Image.open(png).convert("RGB").load()
    return [sum(any(abs(a - b) > tol for a, b in zip(pic[y][x], p[ox + 2 * x, oy + 2 * y])) for x in range(320))
            for y in range(S.H)]


def off(*a):
    return sum(rows_off(*a))


def torn(hi, lo):
    """Halted while the beam draws: the new frame above a line, an old one
    below it (that line itself may hold both).  AceDL draws into two buffers
    in turns, so the old one is one or two frames back."""
    return min(sum(hi[:y]) + sum(lo[y + 1:]) for y in range(len(hi)))


def main():
    fs = []
    for fn in sorted(glob.glob(str(ROOT / "build/shots/*.png"))):
        if m := re.search(r"/(t|ace)_(\d+)\.png$", fn):
            if int(m[2]) < INTRO:              # (then the credits: test_hwcred.py)
                fs.append((m[1], int(m[2]), fn))
    pics, last = frames({f + d for _, f, _ in fs for d in (-3, -2, -1, 0, 1)})
    bad, kinds, lag = 0, {"t": 0, "ace": 0}, {}
    for kind, f, fn in sorted(fs):
        place = (64, 88 + 4, 8) if kind == "t" else (64, 92 + 4, 12)
        # which frame a screenshot holds depends on when it is taken: one behind at most
        got = {}
        for d in (-1, 0, -2, 1):
            if min(f + d, last) in pics:
                got[d] = off(fn, pics[min(f + d, last)], *place)
                if not got[d]:
                    break
        if kind == "ace" and min(got.values()):       # halted while the beam draws: the new frame above, the old below
            for d in (-2, -1, 0):
                hi, lo, lo2 = (rows_off(fn, pics[min(f + q, last)], *place) for q in (d + 1, d, d - 1))
                got[d] = min(got[d], torn(hi, lo), torn(hi, lo2))
        d = min(got, key=lambda q: (got[q], abs(q + 1)))
        kinds[kind] += 1; bad += got[d] > 0
        lag.setdefault(kind, {}).setdefault(d, []).append(f)
        if got[d]:
            print(f"  {kind} frame {f}: {got[d]} of {320 * S.H} pixels off (nearest: {d:+d})")
    print(f"  {kinds['t']} konCePCja + {kinds['ace']} AceDL frames, {bad} not pixel-exact; frame offsets "
          + "; ".join(f"{k} " + ", ".join(f"{d:+d}: {len(v)}" for d, v in sorted(m.items())) for k, m in lag.items()))
    ok = kinds["t"] and not bad
    print("[hwstills] VERIFIED" if ok else "[hwstills] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
