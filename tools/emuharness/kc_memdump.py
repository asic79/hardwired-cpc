"""Dump physical 16 KB RAM banks of a running cart on konCePCja into
$D/bankN.bin after $FRAMES frames (default 600; $BANKS, default "0 1 2 3")
- a memory image for Z80-emulator tests.
Run through kcrun.py:  D=<dir> tools/emuharness/kcrun.py <cart> tools/emuharness/kc_memdump.py
konCePCja's --bank=N reads physical bank N (4-7 = the 128 KB expansion)."""
import os
import re


def hexbytes(r):
    return bytes.fromhex(re.sub(r"[^0-9A-Fa-f]", "", r.split("OK", 1)[-1].split("|")[0]))


def run(cmd):
    cmd("wait vbl %d" % int(os.environ.get("FRAMES", "600")), first=120)
    for bank in (int(b) for b in os.environ.get("BANKS", "0 1 2 3").split()):
        data = b""
        for off in range(0, 0x4000, 0x800):
            data += hexbytes(cmd(f"mem read 0x{off:04X} 2048 --bank={bank}"))
        open(os.path.join(os.environ["D"], f"bank{bank}.bin"), "wb").write(data)
        print(f"bank {bank}: {len(data)} bytes")
