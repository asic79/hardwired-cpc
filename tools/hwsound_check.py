#!/usr/bin/env python3
"""[hwsound]: what comes out of the emulator (build/shots/cart.wav, by
emuharness/hw_wav.py) against the Amiga recording it was made from: the error
over the signal, per speaker and 2 s.  The register checks cannot see a level
table that only works on paper; this does.  Needs numpy."""
import os
import pathlib
import sys
import wave
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # its threads only wait for each other here: minutes on a busy machine
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = 8000


def load(p):
    w = wave.open(str(p))
    return np.frombuffer(w.readframes(1 << 30), np.int16).reshape(-1, w.getnchannels()).astype(float), w.getframerate()


def band(s, f):
    n = int(len(s) / f * R); F = np.fft.rfft(s); G = np.zeros(n // 2 + 1, complex)
    k = min(len(G), len(F)); G[:k] = F[:k]; q = np.fft.rfftfreq(n, 1 / R); G[(q > 3400) | (q < 30)] = 0
    return np.fft.irfft(G, n) * n / len(s)


y, sr = load(ROOT / "build/shots/cart.wav")
x, _ = load(ROOT / "data/intro/intro.wav")
X = band(x[:, 0], 156 * 1e6 / 19968)
# where the cart's sound starts in the recording (it unpacks things first)
_y = band(y.mean(1), sr); _n = 6 * R; _m = 1 << 18
_c = np.fft.irfft(np.fft.rfft(_y[:_n + 8 * R], _m) * np.conj(np.fft.rfft(X[:_n], _m)), _m)[:8 * R]
start = max(0, int(_c.argmax()) - R // 2)
print(f"  the sound starts {_c.argmax() / R:.2f} s into the recording")
worst = -99
for c, name in enumerate(("left", "right")):
    Y = band(y[:, c], sr)[start:]; out = []
    for t in range(1, int(min(len(X), len(Y)) / R) - 4, 2):
        a = X[t * R:(t + 2) * R]; Z = Y[t * R:(t + 3) * R]
        k = np.fft.irfft(np.fft.rfft(Z, 1 << 16) * np.conj(np.fft.rfft(a, 1 << 16)), 1 << 16)[:len(Z) - len(a) + 1]; b = Z[k.argmax():][:len(a)]
        out.append(10 * np.log10(((a - b * (a @ b) / (b @ b)) ** 2).sum() / (a @ a)))
    worst = max(worst, *out); print(f"  {name}: error {min(out):.1f} .. {max(out):.1f} dB of the signal")
print("[hwsound] VERIFIED" if worst < -8 else "[hwsound] DIVERGED")
sys.exit(int(worst >= -8))
