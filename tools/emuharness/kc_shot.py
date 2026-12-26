"""Screenshot probe: run a cart on konCePCja for $FRAMES frames (default
150) and save a PNG to $SHOT.  Run through kcrun.py:
    SHOT=build/shot.png tools/emuharness/kcrun.py build/hardwired.xpr tools/emuharness/kc_shot.py
Other konCePCja IPC commands a probe can use: "wait vbl N", "mem read ADDR
LEN [--bank=N | --view=ram]", "run", "pause", "wp add ADDR LEN w if value
= X", "bp add ADDR", "trace on" / "trace dump", "screenshot PATH"."""
import os


def run(cmd):
    cmd("wait vbl %d" % int(os.environ.get("FRAMES", "150")), first=120)
    print(cmd("screenshot %s" % os.path.abspath(os.environ["SHOT"])))
