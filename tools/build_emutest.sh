#!/bin/sh
# Assemble one hardware / emulator test cart from tools/emutests/ into
# build/<name>.cpr (one 16 KB page at 0x0000).  The carts are the patterns
# the facts in docs/CPC-PLUS-NOTES.md were settled with - run them on a
# GX4000 and in the emulators to compare.
#
#   tools/build_emutest.sh sprite_test       (-> build/sprite_test.cpr)
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
cd "$TOP"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
NAME=${1%.asm}
mkdir -p build
"$SJ" --nologo --raw="build/$NAME.bin" "tools/emutests/$NAME.asm"
$PY tools/mkcpr.py "build/$NAME.cpr" "build/$NAME.bin"
