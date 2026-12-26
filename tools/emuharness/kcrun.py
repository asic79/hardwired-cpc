"""konCePCja headless + IPC (text): run a cart and drive it from a probe.  python3 kcrun.py <cart> <probe.py>
   probe defines run(cmd) where cmd("text") -> reply string.
   several runs at once (slots.py lets two through; each
   konCePCja takes two ports of 6543..6552 - the binary port is off).  The IPC port is read from the
   instance's own startup manifest ("ipc: N" on stdout), not predicted."""
import os, socket, subprocess, sys, time, importlib.util
KC = os.environ.get("KCDIR", str(__import__('pathlib').Path(__file__).resolve().parents[1] / "emu" / "konCePCja"))
PORT = 6543
class Conn:
    def __init__(self, port=PORT):
        self.s = None
        for _ in range(300):
            try:
                self.s = socket.create_connection(("127.0.0.1", port), timeout=60); break
            except OSError: time.sleep(0.1)
        if self.s is None: raise SystemExit("kcrun: konCePCja did not open port %d" % port)
    def __call__(self, line, quiet=0.15, first=60):
        # drop a reply that arrived after its command's wait
        # ended (a loaded machine) - it would be taken as this command's.
        self.s.setblocking(False)
        try:
            while self.s.recv(1 << 20): pass
        except (BlockingIOError, OSError):
            pass
        self.s.setblocking(True)
        self.s.sendall((line + "\n").encode())
        buf = b""
        self.s.settimeout(first)
        try:
            buf = self.s.recv(1 << 20)
            self.s.settimeout(quiet)
            while True:
                d = self.s.recv(1 << 20)
                if not d: break
                buf += d
        except (socket.timeout, OSError):
            pass
        return buf.decode(errors="replace").rstrip("\n")
def main(cart, probe):
    cart = os.path.abspath(cart)   # konCePCja runs in its own directory (cwd=KC)
    env = dict(os.environ, LD_LIBRARY_PATH=f"{KC}/vendor/SDL/install/lib", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    # KCBIN: default the build of tools/build_konCePCja.sh (installed as
    # koncepcja.patched), else the plain binary.  The DMA restores the CPU's
    # PSG register selection (the GX4000's behaviour, docs/CPC-PLUS-NOTES.md)
    # unless KC_DMA_PSG_RESTORE=0.
    kcbin = os.environ.get("KCBIN") or (f"{KC}/koncepcja.patched" if os.path.exists(f"{KC}/koncepcja.patched") else f"{KC}/koncepcja")
    opts = ["-O", "asic.dma_psg_restore=" + os.environ.get("KC_DMA_PSG_RESTORE", "1"), "-O", "ipc.binary_port_enabled=0"]   # 2 ports an instance, not 3
    launch = lambda: subprocess.Popen([kcbin, "-H", "-O", "system.model=3", "-O", "system.limit_speed=0"] + opts + os.environ.get("KCEXTRA", "").split() + [cart],
                         cwd=KC, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    p = launch()
    try:
        port = None
        for t in range(8):
            for line in p.stdout:      # the startup manifest: this instance's own ports
                line = line.strip()
                if line.startswith("ipc:"):
                    port = line.split(":", 1)[1].strip(); break
            if port not in (None, "null"):
                port = int(port); break
            p.kill(); p.wait(); port = None      # "null": others took the ports; again
            time.sleep(0.5 + 0.3 * t); p = launch()
        if port is None: raise SystemExit("kcrun: no ipc port in the startup manifest")
        import threading
        threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()
        c = Conn(port)
        spec = importlib.util.spec_from_file_location("probe", probe); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        m.run(c)
    finally:
        try: c("quit")
        except Exception: pass
        try: p.wait(5)
        except Exception: p.kill()
if __name__ == "__main__":
    # a network namespace of its own: other konCePCjas (another project's
    # too) hold ports of the same small range otherwise
    ns = "ip link set lo up && exec \"$@\""
    if not os.environ.get("KC_NS") and subprocess.run(["unshare", "-rn", "sh", "-c", ns, "sh", "true"], capture_output=True).returncode == 0:
        os.environ["KC_NS"] = "1"
        os.execvp("unshare", ["unshare", "-rn", "sh", "-c", ns, "sh", sys.executable] + sys.argv)
    import slots
    slots.take()                   # two emulators at once at most
    main(sys.argv[1], sys.argv[2])
