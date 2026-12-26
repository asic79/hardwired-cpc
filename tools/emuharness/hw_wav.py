"""Record konCePCja's sound of the first $N frames to build/shots/cart.wav
(for tools/hwsound_check.py)."""
import os


def run(cmd):
    cmd("wait vbl 2", first=60)
    os.makedirs("build/shots", exist_ok=True)
    cmd("record wav start " + os.path.abspath("build/shots/cart.wav"))
    for _ in range(int(os.environ.get("N", "800")) // 40):
        cmd("wait vbl 40", quiet=0.005)
    print("  recorded", cmd("record wav stop").split("/")[-1])
