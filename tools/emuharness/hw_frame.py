"""[hwframe]: what screenshots do not show of a part whose frame interrupt does much
(the bubbles, the toilet, the twist scroller, the dot torus, the cube, the motion blur, the stars, the chequered valley, the ball of dots, the ice, the glass cubes, the light cubes, the ship's pictures; build/hwc.xpr + build/*_o.sym).
1. The music starts at the same raster line in every frame, the part before's too: the
   sound DMA goes on by itself, so a late start is heard as scratches.
2. Frames that take too long: the running code is patched to waste time after its work,
   a little more every second frame, until it needs far more than a frame.  At every
   length it has to go on: the interrupt may come at any place in itself.
3. The pace of the bubbles' pictures (pace()).
    tools/emuharness/kcrun.py build/hwc.xpr tools/emuharness/hw_frame.py"""
import collections
import os
import re
import sys

import hw_probe as H

FRAME = 0x8B00
FREE, FREE_T = 0xA220, 0xA070                     # 48 bytes of RAM not in use: bubbles.asm and toilet.asm, twist.asm


def syms(fn):
    return {m[1]: int(m[2], 16) & 0xFFFF for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)", open(fn).read(), re.M)}


def to(cmd, t):
    """Run to frame t; a cart that has stopped ends the test here (it would wait for ever)"""
    last, still = None, 0
    while (d := t - (f := H.word(cmd, FRAME))) > 0:
        still = still + 1 if f == last else 0; last = f
        if still >= 100:
            raise RuntimeError(f"the cart stopped at frame {f} (on the way to {t})")
        cmd("wait vbl %d" % min(d, 40) if d > 12 else "wait vbl 1", quiet=0.01)


def lines(cmd, at, n):
    """-> the raster lines (from the frame's start) at which the music starts, n frames from at on"""
    to(cmd, at); cmd("bp add 0x%04X" % syms("build/kern.inc")["mus_go"]); out = collections.Counter()
    for _ in range(n):
        cmd("run", quiet=0.01)
        if "OK" not in cmd("wait bp 30000", first=60, quiet=0.01):       # (long: a busy machine is not a missing start)
            break
        out[int(re.search(r"\bSL=(\w+)", cmd("regs crtc", quiet=0.01))[1], 16)] += 1
    cmd("bp clear")
    return out


def waste(cmd, handler, called, end, free=FREE):
    """The CALL of `called` in the code at `handler` wastes time too, up to frame `end`; -> did it go on"""
    WASTE, COUNT = free, free + 0x2E; w = lambda v: v.to_bytes(2, "little"); put = lambda at, d: cmd("mem write 0x%04X %s" % (at, d.hex()))
    code = H.mem(cmd, handler, 0x100); i = next(i for i in range(0xFD) if code[i] in (0xCC, 0xCD) and code[i + 1:i + 3] == w(called))
    put(COUNT, w(1000)); put(WASTE, b"\xCD" + w(called) + b"\x2A" + w(COUNT) + b"\x11\x08\x00\x19\x22" + w(COUNT) + b"\x2B\x7C\xB5\x20\xFB\xC9")
    put(handler + i + 1, w(WASTE)); f = H.word(cmd, FRAME); alive = True
    while f < end and alive:
        cmd("wait vbl 20", quiet=0.01); g = H.word(cmd, FRAME); alive = f < g < f + 40; f = g
    n = H.word(cmd, COUNT); put(handler + i + 1, w(called)); cmd("wait vbl 5")
    print(f"  up to {n * 7} NOPs wasted a frame: " + ("it went on" if alive else f"it stopped, at frame {f}")); return alive and n > 2000


def behind(cmd, w, u, first, last):
    """The twist scroller does the music's unpacking in the time that is left: -> frames it was behind at most"""
    to(cmd, first); n = 0
    for f in range(first + 1, last + 1):
        n = max(n, H.mem(cmd, w, 1)[0] if H.mem(cmd, u, 1)[0] else 0); to(cmd, f)
    return n


def pace(cmd, first, last):
    """The bubbles: every picture of the small balls is to take two frames; one a little late takes four, which is seen as jitter -> those that took longer"""
    w = syms("build/bubbles_o.sym")["V.WT"]; to(cmd, first); was, slow = H.word(cmd, w), []
    for f in range(first + 1, last):
        to(cmd, f); n = H.word(cmd, w)
        if n != was:
            slow += [was] if n - was > 2 else []; was = n
    return slow


def run(cmd):
    s, t, u = (syms(f"build/{n}_o.sym") for n in ("bubbles", "toilet", "twist"))
    to(cmd, 5078); here = str(H.ROOT / "build/shots/bubbles.sna") if hasattr(H, "ROOT") else os.path.abspath("build/shots/bubbles.sna"); cmd("snapshot save " + here); p = pace(cmd, 5116, 5640); cmd("snapshot load " + here)
    print(f"  the bubbles: {len(p)} pictures of 258 took more than two frames: {p} (8 are allowed)")
    a, b = lines(cmd, 5080, 12), lines(cmd, 5112, 60); to(cmd, 5190); ok = len(p) <= 8; ok &= waste(cmd, s["u_fr"], s["u_mid"], 5600)
    c = lines(cmd, 5665, 60); ok &= waste(cmd, t["t_fr"], t["next_f"], 6150)
    d = lines(cmd, 6600, 60); ok &= waste(cmd, u["w_fr"], u["next_f"], 7100, FREE_T); n = behind(cmd, u["W_PN"], u["U_PH"], 7200, 8280); print(f"  the music's unpacking was {n} frames behind at most (4 are allowed)"); ok &= n < 4
    e = lines(cmd, 8330, 60) + lines(cmd, 8500, 60) + lines(cmd, 8760, 60); l = H.mem(cmd, syms("build/torus_o.sym")["Q_LATE"], 1)[0]; print(f"  the torus: {l} pictures late"); ok &= l <= 2
    v = syms("build/cube_o.sym"); f = lines(cmd, 9100, 40) + lines(cmd, 9600, 40) + lines(cmd, 10450, 60) + lines(cmd, 10760, 40); to(cmd, 10830); l = H.mem(cmd, v["C_LATE"], 1)[0]; print(f"  the cube: {l} pictures late"); ok &= l <= 2
    v = syms("build/blur_o.sym"); g = lines(cmd, 11020, 40) + lines(cmd, 11200, 40) + lines(cmd, 11420, 40) + lines(cmd, 12200, 60); to(cmd, 12350); l = H.mem(cmd, v["V_LATE"], 1)[0]; print(f"  the motion blur: {l} pictures late"); ok &= l <= 2
    v = syms("build/stars_o.sym"); h = lines(cmd, 12420, 40) + lines(cmd, 12690, 40) + lines(cmd, 12830, 40) + lines(cmd, 13060, 60); h.update(lines(cmd, 13300, 40)); to(cmd, 13470); l = H.mem(cmd, v["X_LATE"], 1)[0]; print(f"  the stars: {l} pictures late"); ok &= l <= 2
    v = syms("build/valley_o.sym"); i = lines(cmd, 13540, 40) + lines(cmd, 13780, 60) + lines(cmd, 14000, 40); to(cmd, 14140); l = H.mem(cmd, v["V_LATE"], 1)[0]; print(f"  the valley's balls: {l} steps late"); ok &= l <= 2
    v = syms("build/dots_o.sym"); j = lines(cmd, 14300, 40) + lines(cmd, 14660, 60); to(cmd, 15200); l = H.mem(cmd, v["D_LATE"], 1)[0]; print(f"  the ball of dots: {l} pictures late"); ok &= l <= 3; j += lines(cmd, 15225, 40) + lines(cmd, 15310, 40)
    k = lines(cmd, 15958, 60) + lines(cmd, 16085, 60) + lines(cmd, 16680, 40)
    v = syms("build/cubes_o.sym"); q = lines(cmd, 17640, 40) + lines(cmd, 17990, 40) + lines(cmd, 18230, 60) + lines(cmd, 18340, 40); to(cmd, 18690); l = H.mem(cmd, v["CU_LAT"], 1)[0]; print(f"  the glass cubes: a shape {l} frames late at most"); ok &= l <= 1
    v = syms("build/light_o.sym"); r = lines(cmd, 18900, 40) + lines(cmd, 19500, 60) + lines(cmd, 20300, 40); to(cmd, 20720); l = H.mem(cmd, v["LI_LAT"], 1)[0]; print(f"  the light cubes: a shape {l} frames late at most"); ok &= l <= 1
    v = syms("build/ship_o.sym"); w = lines(cmd, 21400, 40) + lines(cmd, 22040, 60) + lines(cmd, 23100, 60) + lines(cmd, 23700, 40) + lines(cmd, 24040, 60); to(cmd, 24170); l = H.mem(cmd, v["SH_LAT"], 1)[0]; print(f"  the ship: a shape {l} frames late at most"); ok &= l <= 2
    x = lines(cmd, 24700, 40) + lines(cmd, 25210, 60); to(cmd, 26600); l = H.mem(cmd, v["SH_LAT"], 1)[0]; print(f"  the big logo: a shape {l} frames late at most"); ok &= l <= 2
    y = lines(cmd, 26822, 40) + lines(cmd, 27100, 40) + lines(cmd, 29180, 40); to(cmd, 29640); l = H.mem(cmd, syms("build/end_o.sym")["E_LAT"], 1)[0]; print(f"  the end credits: {l} frames late at most"); ok &= l <= 1
    all_ = {**a, **b, **c, **d, **e, **f, **g, **h, **i, **j, **k, **q, **r, **w, **x, **y}
    print("  the music starts on lines", dict(a), "before,", dict(b), "in the bubbles,", dict(c), "in the toilet,", dict(d), "in the twist scroller,", dict(e), "in the torus,", dict(f), "with the cube,", dict(g), "with the motion blur,", dict(h), "with the stars,", dict(i), "with the valley's balls,", dict(j), "with the ball of dots,", dict(k), "with the ice,", dict(q), "with the glass cubes,", dict(r), "with the light cubes,", dict(w), "with the ship,", dict(x), "with the logo,", dict(y), "in the end credits")
    ok &= [sum(x.values()) for x in (a, b, c, d, e, f, g, h, i, j, k, q, r, w, x, y)] == [12, 60, 60, 60, 180, 180, 180, 220, 140, 180, 160, 180, 140, 260, 100, 120] and max(all_) - min(all_) <= 3
    print("[hwframe]", "VERIFIED" if ok else "DIVERGED"); sys.stdout.flush()
