#!/usr/bin/env python3
"""[unzxp]: the Z80 decoder (src/unzxp.inc), assembled alone, unpacks
tools/zxpack.py's stream of generated test data (text-like, sparse,
random, patterns, edge cases) byte-identical to the input, ends with HL just
past the stream and DE just past the output, and keeps IX.  Also reports
the decoder's T-states per output byte.  Pack your own data with
tools/zxpack.py and add it to the cases.

    tools/test_unzxp.py
"""
import os
import pathlib
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT  # noqa: E402
import z80                     # noqa: E402
import zxpack                  # noqa: E402

ORG, SRC, DST, RET = 0x0100, 0xC000, 0x4000, 0x0000


def assemble():
    (ROOT / "cache").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "cache") as d:
        asm = pathlib.Path(d) / "t.asm"
        out = pathlib.Path(d) / "t.bin"
        asm.write_text("        org 0x%04X\n        include \"%s\"\n" % (ORG, ROOT / "src" / "unzxp.inc"))
        sj = os.environ.get("SJASMPLUS", str(ROOT / "tools" / "sjasmplus"))
        subprocess.run([sj, "--nologo", "--raw=%s" % out, str(asm)],
                       check=True, stdout=subprocess.DEVNULL)
        return out.read_bytes()


def run(code, packed, n):
    m = z80.Z80Machine()
    m.set_memory_block(ORG, code)
    m.set_memory_block(SRC, packed)
    m.set_memory_block(RET, bytes([0x76]))
    m.set_breakpoint(RET)
    m.sp = 0xBFFE
    m.set_memory_block(0xBFFE, bytes([RET & 0xFF, RET >> 8]))
    m.hl, m.de, m.ix, m.pc = SRC, DST, 0x1234, ORG
    budget = 50_000_000
    m.ticks_to_stop = budget
    while m.pc != RET and m.ticks_to_stop > 0:
        m.run()
    if m.pc != RET:
        raise SystemExit("[unzxp] DIVERGED - the decoder did not return (pc %04X)" % m.pc)
    return bytes(m.memory[DST:DST + n]), m.hl, m.de, m.ix, budget - m.ticks_to_stop


def main():
    code = assemble()
    rnd = random.Random(7)
    words = [b"the ", b"cart ", b"plus ", b"sprite ", b"raster ", b"asic ", b"page ", b"\n"]
    cases = [("text-like %d" % k, b"".join(rnd.choice(words) for _ in range(800 + 300 * k))) for k in range(4)]
    cases += [("sparse", bytes(rnd.choice((0, 0, 0, 0, 0xFF, rnd.randrange(256))) for _ in range(6000)))]
    cases += [("one byte", b"\x5a"), ("zeros 3000", bytes(3000)),
              ("random 2000", bytes(rnd.randrange(256) for _ in range(2000))),
              ("pattern", bytes((i * 7) & 0x1F for i in range(5000)))]
    ok, tot_t, tot_n = True, 0, 0
    for name, data in cases:
        packed = zxpack.encode(data)
        out, hl, de, ix, t = run(code, packed, len(data))
        bad = [why for why, cond in (("output", out != data), ("HL", hl != SRC + len(packed)),
                                     ("DE", de != DST + len(data)), ("IX", ix != 0x1234)) if cond]
        if bad:
            ok = False
            print("  %s: %s wrong" % (name, ", ".join(bad)))
        if name.startswith(("text", "sparse")):
            tot_t, tot_n = tot_t + t, tot_n + len(data)
    print("  %d cases; text-like / sparse: %.1f T-states a byte (%d bytes)" % (len(cases), tot_t / tot_n, tot_n))
    print("[unzxp] VERIFIED" if ok else "[unzxp] DIVERGED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
