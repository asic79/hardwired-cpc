#!/usr/bin/env python3
"""Record the Amiga original's cinematic intro sound (its samples as Paula
plays them) -> data/intro/intro.wav: mono, 16 bit, 156 samples a frame, which
tools/hwintro.py turns into the cart's stream.  Needs puae.py's core and numpy.
    intro_audio.py DISK1.adf DISK2.adf"""
import ctypes as C
import io
import os
import sys
import wave
import numpy as np
from puae import Amiga, ROOT

FRAMES, OUTN = 2691, 156              # the tune ends there; then it loads


def main():
    a = Amiga(sys.argv[1:3], dict(puae_floppy_multidrive="disabled"), work=str(ROOT / "cache/puae/run_intro"))
    L = a.lib
    L.retro_serialize_size.restype = C.c_size_t
    a.run(4860); a.swap(1); a.run(50)
    a.buttons = {(0, 2, 3): 1}; a.run(10); a.buttons = {}; a.run(25)
    # by now the core resamples at a wrong rate; reloading its own state
    # brings back 44.1 kHz = 882 samples a frame
    n = L.retro_serialize_size(); b = C.create_string_buffer(n)
    L.retro_serialize(b, C.c_size_t(n)); L.retro_unserialize(b, C.c_size_t(n))
    a.audio = io.BytesIO(); a.run(FRAMES)
    x = np.frombuffer(a.audio.getvalue(), np.int16).reshape(-1, 2).astype(float).mean(1)
    if abs(len(x) - FRAMES * 882) > 8:   # a couple of samples of the restart
        raise SystemExit(f"intro_audio: {len(x)} samples, not {FRAMES * 882}")
    x = np.pad(x, (0, 8))[:FRAMES * 882]
    k = np.arange(-600, 601)           # low-pass 3.6 kHz, then 882 -> 156 a frame
    h = np.sinc(2 * 3600 / 44100 * k) * np.hanning(len(k)); h /= h.sum()
    m = 1 << int(np.ceil(np.log2(len(x) + len(h))))
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[600:600 + len(x)]
    y = np.interp(np.arange(FRAMES * OUTN) * 882 / OUTN, np.arange(len(y)), y)
    out = ROOT / "data/intro"; out.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out / "intro.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(7800)
        w.writeframes(np.clip(np.round(y), -32768, 32767).astype("<i2").tobytes())
    sys.stderr.write(f"intro.wav: {len(y)} samples, peak {abs(y).max():.0f}\n"); sys.stderr.flush()
    os._exit(0)                        # the core does not unload cleanly


main()
