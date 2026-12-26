"""Drive the PUAE libretro core headless from Python: run the Amiga original,
grab frames, read chip RAM.  A development aid (not part of the cart build).
Needs numpy + pillow and the core (PUAE=<path>, default
cache/puae/src/puae_libretro.so; build: clone libretro-uae there and `make`).
The Kickstart is the core's built-in AROS replacement."""
import ctypes as C
import os
import pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
CORE = os.environ.get("PUAE", str(ROOT / "cache/puae/src/puae_libretro.so"))
OPTS = dict(puae_model="A500PLUS", puae_kickstart="aros", puae_chipmem_size="2",
            puae_bogomem_size="2", puae_fastmem_size="0", puae_floppy_speed="100",
            puae_video_resolution="lores", puae_video_vresolution="single",
            puae_crop="disabled", puae_use_whdload="disabled",
            puae_floppy_sound="100", puae_statusbar="bottom",
            puae_floppy_multidrive="enabled", puae_video_standard="PAL")


class Var(C.Structure): _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]
class OptV(C.Structure): _fields_ = [("value", C.c_char_p), ("label", C.c_char_p)]
class OptDef(C.Structure):
    _fields_ = [(n, C.c_char_p) for n in ("key", "desc", "descc", "info", "infoc", "cat")] + \
               [("values", OptV * 128), ("default", C.c_char_p)]
class OptsV2(C.Structure): _fields_ = [("cats", C.c_void_p), ("defs", C.POINTER(OptDef))]
class Game(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]
class MemDesc(C.Structure):
    _fields_ = [("flags", C.c_uint64), ("ptr", C.c_void_p)] + \
               [(n, C.c_size_t) for n in ("offset", "start", "select", "disconnect", "len")] + \
               [("space", C.c_char_p)]
class MemMap(C.Structure): _fields_ = [("desc", C.POINTER(MemDesc)), ("n", C.c_uint)]
class DiskCtl(C.Structure):
    _fields_ = [("eject", C.CFUNCTYPE(C.c_bool, C.c_bool)), ("ejected", C.CFUNCTYPE(C.c_bool)),
                ("get", C.CFUNCTYPE(C.c_uint)), ("set", C.CFUNCTYPE(C.c_bool, C.c_uint)),
                ("num", C.CFUNCTYPE(C.c_uint))]

ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POL = C.CFUNCTYPE(None)
LOG = C.CFUNCTYPE(None, C.c_int, C.c_char_p)   # the variadic rest is ignored
INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


class Amiga:
    def __init__(self, disks, opts=None, work=None):
        self.work = pathlib.Path(work or ROOT / "cache/puae/run")
        self.work.mkdir(parents=True, exist_ok=True)
        self.opts = dict(OPTS, **(opts or {}))
        self.vals, self.keep, self.fmt, self.dc, self.maps = {}, [], 0, None, []
        self.frame, self.img, self.buttons, self.audio = 0, None, {}, None
        self.lib = L = C.CDLL(CORE)
        self.cbs = [ENV(self._env), VID(self._vid), AUD(lambda l, r: None), AUB(self._aub),
                    POL(lambda: None), INP(self._inp)]
        for n, c in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch",
                         "input_poll", "input_state"), self.cbs):
            getattr(L, "retro_set_" + n)(c)
        L.retro_init()
        m3u = self.work / "disks.m3u"
        m3u.write_text("".join(str(pathlib.Path(d).resolve()) + "\n" for d in disks))
        g = Game(str(m3u).encode(), None, 0, None)
        L.retro_load_game.restype = C.c_bool
        if not L.retro_load_game(C.byref(g)):
            raise SystemExit("puae: load failed")
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_size.restype = C.c_size_t

    def _env(self, cmd, p):
        cmd &= 0xFFFF
        if cmd == 15:
            v = C.cast(p, C.POINTER(Var)).contents
            k = v.key.decode()
            s = self.opts.get(k, self.vals.get(k))
            if s is None: return False
            b = C.c_char_p(s.encode()); self.keep.append(b); v.value = b.value
            self.keep.append(v)
            C.cast(p, C.POINTER(C.c_char_p))[1] = b
            return True
        if cmd == 52: C.cast(p, C.POINTER(C.c_uint))[0] = 2; return True
        if cmd == 67:
            d, i = C.cast(p, C.POINTER(OptsV2)).contents.defs, 0
            while d[i].key:
                if d[i].default: self.vals[d[i].key.decode()] = d[i].default.decode()
                i += 1
            return True
        if cmd in (9, 31):
            b = C.c_char_p(str(self.work).encode()); self.keep.append(b)
            C.cast(p, C.POINTER(C.c_char_p))[0] = b; return True
        if cmd == 27:                          # the core crashes without a logger
            self.log = LOG(lambda lv, f: None)
            C.cast(p, C.POINTER(C.c_void_p))[0] = C.cast(self.log, C.c_void_p).value; return True
        if cmd == 36:
            m = C.cast(p, C.POINTER(MemMap)).contents
            self.maps = [(m.desc[i].start, m.desc[i].len, m.desc[i].ptr + m.desc[i].offset)
                         for i in range(m.n) if m.desc[i].ptr]
            return True
        if cmd == 10: self.fmt = C.cast(p, C.POINTER(C.c_uint))[0]; return True
        if cmd == 13: self.dc = DiskCtl.from_buffer_copy(C.cast(p, C.POINTER(DiskCtl)).contents); return True
        if cmd == 17: C.cast(p, C.POINTER(C.c_bool))[0] = False; return True
        return False

    def _vid(self, data, w, h, pitch):
        if data: self.img = (data, w, h, pitch)

    def _aub(self, data, n):
        if self.audio is not None: self.audio.write(C.string_at(data, n * 4))
        return n

    def _inp(self, port, dev, idx, i): return self.buttons.get((port, dev, i), 0)

    def run(self, n=1):
        for _ in range(n): self.lib.retro_run(); self.frame += 1

    def rgb(self):
        d, w, h, pitch = self.img
        raw = np.frombuffer(C.string_at(d, pitch * h), np.uint8)
        if self.fmt == 1:
            return raw.reshape(h, pitch)[:, :w * 4].reshape(h, w, 4)[:, :, 2::-1].copy()
        v = raw.reshape(h, pitch)[:, :w * 2].copy().view("<u2").astype(np.uint16)
        return np.dstack([(v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3]).astype(np.uint8)

    def swap(self, i):
        self.dc.eject(True); self.run(25); self.dc.set(i); self.dc.eject(False)

    def ram(self):
        n = self.lib.retro_get_memory_size(2)
        return C.string_at(self.lib.retro_get_memory_data(2), n)

    def mem(self, start):
        """The bytes of the memory region at Amiga address START."""
        for a, n, ptr in self.maps:
            if a == start: return C.string_at(ptr, n)
        raise KeyError(hex(start))
