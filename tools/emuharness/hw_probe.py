"""Hardwired probe: at the cart frames in $AT (its own FRAME counter), a
screenshot build/shots/$TAG_N.png; also counts frames that took more than one
vbl over the frames before each stop.  ("wait vbl N" with a large N can return
early on a loaded machine, so the frame counter is followed instead.)
    AT=100,700 TAG=a tools/emuharness/kcrun.py build/hardwired.xpr tools/emuharness/hw_probe.py
SHOTS=N: also the N frames after each.  SEG="b/26=1868,2006;z/6=985" instead: several TAG/SHOTS=AT lists in one pass, windows may overlap.  MUSIC=1 (or at which of them) also saves the DMA lists of 40 frames for tools/test_hwboot.py."""
import json
import os
import re


INTRO = int(os.environ.get("INTRO", "2691"))      # frames before the remix


def mem(cmd, a, n, opt=""):
    r = cmd("mem read 0x%04X %d %s" % (a, n, opt), quiet=0.01).split("OK", 1)[-1].split("|")[0]
    return bytes.fromhex(re.sub(r"[^0-9A-Fa-f]", "", r))


def word(cmd, a):
    return int.from_bytes(mem(cmd, a, 2), "little")


def run(cmd):
    out = os.path.abspath("build/shots"); os.makedirs(out, exist_ok=True); music = os.environ.get("MUSIC", "")
    seg = os.environ.get("SEG") or "%s/%s=%s" % (os.environ.get("TAG", "s"), os.environ.get("SHOTS", "0"), os.environ["AT"]); todo = []
    for part in seg.split(";"):
        name, ats = part.split("="); tag, shots = name.split("/"); todo += [(int(a), tag, int(shots)) for a in ats.split(",")]
    todo.sort(); live = []; f = word(cmd, 0x8B00)
    while todo or live:
        if not live:
            while (d := todo[0][0] - word(cmd, 0x8B00)) > 0:
                cmd("wait vbl %d" % min(d, 40) if d > 12 else "wait vbl 1", quiet=0.01)
            f = word(cmd, 0x8B00)
        want = {w["tag"] for w in live if w["k"] <= w["shots"]}
        while todo and todo[0][0] <= f:              # a stop: this frame's shot, then 40 more frames
            at, tag, shots = todo.pop(0); live.append(dict(at=at, tag=tag, shots=shots, k=0, lost=0, lists=[])); want.add(tag)
        for tag in sorted(want):
            cmd("screenshot %s/%s_%d.png" % (out, tag, f))
        cmd("wait vbl 1", quiet=0.01); g = word(cmd, 0x8B00); lists = None
        for w in live[:]:
            w["k"] += 1; w["lost"] += g != f + 1
            if music == "1" or str(w["at"]) in music.split(","):
                if lists is None:                    # both pairs: one is finished, the other may be half built
                    lists = [g] + [[mem(cmd, 0xA600 + b, 624).hex(), mem(cmd, 0xAB00 + b, 624).hex()] for b in (0, 0x280)] if g < INTRO else [g] + [
                        [mem(cmd, 0x8000 + 256 * b, 256).hex(), mem(cmd, 0x8400 + 768 * b, 624).hex(), mem(cmd, 0x8200 + 256 * b, 256).hex()] for b in (0, 1)] if g > INTRO + 1 else []
                if lists: w["lists"].append(lists)
            if w["k"] == 40:
                live.remove(w); print("frame %d: %d of 40 frames lost" % (w["at"], w["lost"]), flush=True)
                if w["lists"]: json.dump(w["lists"], open("build/shots/lists_%s_%d.json" % (w["tag"], w["at"]), "w"))
        f = g
