#!/bin/sh
# Build the assembler, sjasmplus 1.24.0 (https://github.com/z00m128/sjasmplus),
# from source into tools/sjasmplus.  Needs git, make and a C++ compiler.
# The source lands in tools/emu/src/sjasmplus (git-ignored).
#
#   tools/build_sjasmplus.sh
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$TOP/tools/emu/src/sjasmplus"
mkdir -p "$TOP/tools/emu/src"
if [ ! -d "$SRC" ]; then
    git clone --depth 1 --branch v1.24.0 https://github.com/z00m128/sjasmplus.git "$SRC"
fi
cd "$SRC"
git submodule update --init --recursive
make -j"$(nproc)" clean all
cp sjasmplus "$TOP/tools/sjasmplus"
"$TOP/tools/sjasmplus" --version
