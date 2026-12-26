#!/usr/bin/env python3
"""Project paths, derived from this file's own place - the project can live
anywhere without editing a tool.

    from paths import ROOT, BUILD, SCRATCH

ROOT     the project (this file is ROOT/tools/paths.py)
BUILD    ROOT/build (build products, git-ignored)
SCRATCH  a throw-away working directory, ROOT/cache/scratch (git-ignored,
         created on first use); CPCDEV_SCRATCH overrides it.

Never put an absolute path in a tool: check.sh's [paths] check fails on one.
Shell scripts find the root the same way:
    TOP="$(cd "$(dirname "$0")/.." && pwd)"     (a script in tools/)"""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
SCRATCH = pathlib.Path(os.environ.get("CPCDEV_SCRATCH", str(ROOT / "cache" / "scratch")))
SCRATCH.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    print(f"ROOT    {ROOT}\nBUILD   {BUILD}\nSCRATCH {SCRATCH}")
