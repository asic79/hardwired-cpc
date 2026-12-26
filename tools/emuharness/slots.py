"""At most EMU_SLOTS (2) emulators of this project at once, at low priority:
take() waits for a free slot and holds it until the process ends.  Measured on
the 4-core development laptop: konCePCja runs at 78 frames/s alone, 69 each
with two, 28 each with three - a third one slows the whole machine down."""
import fcntl
import os
import pathlib
import time

DIR = pathlib.Path(__file__).resolve().parents[2] / "cache/slots"
_held = []


def take():
    DIR.mkdir(parents=True, exist_ok=True)
    while True:
        for n in range(int(os.environ.get("EMU_SLOTS", "2"))):
            f = open(DIR / str(n), "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.close(); continue
            _held.append(f)
            os.nice(10)
            return
        time.sleep(.3)
