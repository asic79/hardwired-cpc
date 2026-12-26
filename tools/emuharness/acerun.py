"""AceDL headless + its web API: run a cart and compare it with what the tools
built - the second opinion beside konCePCja (hw_probe.py).
    tools/emuharness/acerun.py build/hardwired.xpr FRAME [FRAME ...]
Prints the video frames per count of the cart's FRAME, saves its pictures
(build/shots/ace_N.png) for tools/test_hwstills.py.  Runs in its own network namespace, with its
configuration under cache/ace."""
import base64
import io
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK = ROOT / "cache/ace"
NOPS = 312 * 64                        # a video frame


class Ace:
    def __init__(self, cart, port=7000):
        (WORK / "home").mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, HOME=str(WORK / "home"), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                   SDL_RENDER_DRIVER="software")
        self.port = port
        self.p = subprocess.Popen([str(ROOT / "tools/emu/AceDL/AceDL"), "-skipConfigFile", "-speed", "MAX",
                                   "-enable_webapi", "-web_port", str(port), str(pathlib.Path(cart).resolve())],
                                  env=env, cwd=WORK, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close(); return
            except OSError:
                time.sleep(.1)
        raise SystemExit("acerun: no web API")

    def __call__(self, cmd, **k):
        c = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        c.sendall(json.dumps(dict(cmd=cmd, **k)).encode()); c.settimeout(2); r = b""
        try:
            while d := c.recv(1 << 20):
                r += d
                if r.rstrip().endswith(b"}") and r.count(b"{") == r.count(b"}"):
                    break
        except socket.timeout:
            pass
        return r.decode("latin1")

    def mem(self, a, n):
        r = self("readMemory", memType="ram", bank=0, address=a, size=n)
        if "bytes" not in r:
            raise SystemExit("acerun: " + r[:200])
        return bytes(map(int, re.findall(r"\d+", r[r.index("bytes") + 6:])))[:n]

    def nops(self):
        return int(re.search(r'"nopCount":(\d+)', self("getStatus"))[1])


def main():
    a = Ace(sys.argv[1]); ok = True
    frame = lambda: int.from_bytes(a.mem(0x8B00, 2), "little")
    try:
        last = None
        for at in map(int, sys.argv[2:]):
            while not at <= frame() < at + 1000:       # (RAM holds a pattern at power-on)
                time.sleep(.02)
            a("halt"); f, n = frame(), a.nops()
            shot = re.search(r'"data":"([^"]+)"', a("getScreen"))
            if last:
                d = (n - last[1]) / NOPS - (f - last[0])
                print(f"  frames {last[0]}-{f}: {d:+.2f} video frames lost"); ok &= abs(d) < 1.5
            last = f, n
            (ROOT / "build/shots").mkdir(exist_ok=True)
            (ROOT / f"build/shots/{os.environ.get('TAG', 'ace')}_{f}.png").write_bytes(base64.b64decode(shot[1]))
            a("continue")
    finally:
        a.p.terminate()
    print("[acerun]", "VERIFIED" if ok else "DIVERGED")


if __name__ == "__main__":
    ns = 'ip link set lo up && exec "$@"'
    if not os.environ.get("KC_NS"):
        os.environ["KC_NS"] = "1"
        os.execvp("unshare", ["unshare", "-rn", "sh", "-c", ns, "sh", sys.executable] + sys.argv)
    import slots
    slots.take()                   # two emulators at once at most
    main()
