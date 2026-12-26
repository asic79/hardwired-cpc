#!/usr/bin/env python3
"""The green glass cubes' corners (whole pixels, each frame fitted to the recording for itself) smoothed in time -> data/ice/cubes.xz, with fractions.
A fit hops by a pixel or two from frame to frame, and the top face's edges trembled with it.  Each corner's way is made smooth
(third differences, single hops count less) and goes at most 1.6 pixels from its fit; further only where the recording's own pixels agree.
Needs the recording and the fit's scoring (scratch: cache/ref/gcfit.py, libgcfit.so, ice/; numpy) and the unsmoothed corners, so it runs only beside them:
    cd cache/ref; OPENBLAS_NUM_THREADS=1 ../an/bin/python ../../tools/amiga/cubes_smooth.py cubes_old.xz"""
import ctypes
import json
import lzma
import pathlib
import sys

import numpy as np

sys.path.insert(0, ".")
import gcfit as G  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[2] / "data/ice/cubes.xz"; LIMIT = 1.6; WORSE = 12      # pixels a corner may go; wrong pixels a larger move may cost


def smooth(y):
    """one coordinate over time, by penalised least squares, five times with the outliers weighing less"""
    d = np.diff(np.eye(len(y)), 3, axis=0); p = d.T @ d; w = np.ones(len(y))
    for _ in range(5):
        z = np.linalg.solve(np.diag(w) + p, w * y); r = np.abs(y - z); w = np.where(r < 1.2, 1, 1.2 / np.maximum(r, 1e-6)) ** 1.5
    return z


def loss(q, label): return G.L.loss((ctypes.c_int * 16)(*[int(round(v)) for p in q for v in p]), label.ctypes.data_as(ctypes.c_char_p), None, 1 << 30)


def main():
    parts = []
    for part in json.loads(lzma.decompress(pathlib.Path(sys.argv[1]).read_bytes()))["parts"]:
        c = np.array(part["corners"], float); s = np.stack([np.stack([smooth(c[:, i, u]) for u in (0, 1)], 1) for i in range(8)], 1); best = c + np.clip(s - c, -LIMIT, LIMIT); a = b = 0
        for k in range(len(c)):
            label = np.ascontiguousarray(G.lab(part["first"] + 4303 + k)[:, 60:262], np.int8); a += loss(c[k], label)
            for i in range(8):
                if np.abs(s[k, i] - c[k, i]).max() > LIMIT:
                    q = best[k].copy(); q[i] = s[k, i]
                    if loss(q, label) <= loss(best[k], label) + WORSE: best[k] = q
            b += loss(best[k], label)
        print(f"  from frame {part['first']}: {len(c)} frames, wrong pixels a frame {a / len(c):.0f} -> {b / len(c):.0f}")
        parts.append(dict(first=part["first"], corners=[[[round(float(x), 1), round(float(y), 1)] for x, y in q] for q in best]))
    OUT.write_bytes(lzma.compress(json.dumps(dict(parts=parts), separators=(",", ":")).encode(), preset=9))


if __name__ == "__main__":
    main()
