#!/usr/bin/env python3
"""[paths]: the project must work wherever it lives - no tool, script, source
or config may name an absolute location of this machine (a home directory,
/opt, /mnt, /media).  Tools find the project from their own place: Python
via tools/paths.py, shell via TOP="$(cd "$(dirname "$0")/.." && pwd)".

Scans *.py *.sh *.lua *.asm *.inc *.cfg *.txt under the project (not the
third-party trees tools/emu, tools/prefix, nor cache, .venv, build, .git).
Prints "[paths] VERIFIED" or "[paths] DIVERGED" with each offending line.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT  # noqa: E402

BAD = re.compile(r"(?<![\w.])/(home|Users|opt|mnt|media)/[\w.-]+")
SKIP = {"tools/emu", "tools/prefix", "cache", ".venv", "build", ".git"}
EXT = {".py", ".sh", ".lua", ".asm", ".inc", ".cfg", ".txt"}
SELF = pathlib.Path(__file__).resolve()


def main() -> int:
    hits = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if any(rel == s or rel.startswith(s + "/") for s in SKIP):
            continue
        if p.suffix not in EXT or not p.is_file() or p.resolve() == SELF:
            continue
        for n, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
            if BAD.search(line):
                hits.append(f"  {rel}:{n}: {line.strip()[:120]}")
    if hits:
        print("[paths] DIVERGED - absolute paths (use tools/paths.py / $TOP):")
        print("\n".join(hits))
        return 1
    print("[paths] VERIFIED - no absolute machine paths in the tools, scripts, sources or configs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
