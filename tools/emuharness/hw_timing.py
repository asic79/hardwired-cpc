"""Hardwired: the frame (CRTC scanline) at which each stage starts, over
$N frames from vbl $FROM - where the raster time goes.
    tools/emuharness/kcrun.py build/hardwired.xpr tools/emuharness/hw_timing.py"""
import os
import re
STAGES = os.environ.get("STAGES", "frame mus_go show_runs").split()


def run(cmd):
    s = {}
    for ln in open("build/hw.sym"):
        m = re.match(r"([\w.]+): EQU 0x([0-9A-F]+)", ln)
        if m:
            s[m[1]] = int(m[2], 16) & 0xFFFF
    cmd("wait vbl %s" % os.environ.get("FROM", "300"), first=60)
    out = {n: [] for n in STAGES}
    seen = False
    for _ in range(int(os.environ.get("N", "6"))):
        for n in STAGES:
            cmd("bp add 0x%04X" % s[n])
            cmd("run", quiet=0.02)
            r = cmd("wait bp 3000", first=20, quiet=0.02)
            q = cmd("regs crtc", quiet=0.02)
            m = re.search(r"\bSL=([0-9A-F]+)", q)
            sl = int(m[1], 16) if m and "OK" in r else None
            if sl is not None and seen and sl < 60 and n not in ("frame", "line"):
                sl += 256              # SL is 8 bits: past line 255
            seen = n not in ("frame", "line")
            out[n].append(sl)
            cmd("bp clear", quiet=0.02)
    for n in STAGES:
        print("%-10s" % n, out[n])
