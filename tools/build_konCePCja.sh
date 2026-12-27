#!/bin/sh
# Build the reference emulator: konCePCja, from the fork https://github.com/asic79/konCePCja
# (master: upstream ikari-pl/konCePCja plus the Plus / GX4000 fixes and the sound mix that wait for
# review there; KNOWN-LIMITATIONS.md in it lists them).  Installed as
# tools/emu/konCePCja/koncepcja.patched, the name the harness looks for.
# Needs git, make, cmake, a C++ compiler, the freetype / libpng / zlib dev
# packages; SDL is built from the submodule.  tools/emu is git-ignored.
#
#   tools/build_konCePCja.sh          (KC_REF=<commit> pins a revision)
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
KC="$TOP/tools/emu/konCePCja"
mkdir -p "$TOP/tools/emu"
[ -d "$KC" ] || git clone -o fork https://github.com/asic79/konCePCja.git "$KC"
cd "$KC"
git remote get-url fork >/dev/null 2>&1 || \
    git remote add fork https://github.com/asic79/konCePCja.git
git fetch fork
git checkout -B fork-master "${KC_REF:-fork/master}"
git submodule update --init
# SDL with the project's own fixes: again when it or they have changed
SDLV="$(git rev-parse HEAD:vendor/SDL HEAD:vendor/sdl-patches | tr '\n' ' ')"
if [ ! -f vendor/SDL/install/lib/libSDL3.so ] || [ "$(cat vendor/SDL/install/.built 2>/dev/null)" != "$SDLV" ]; then
    scripts/build-sdl.sh
    echo "$SDLV" > vendor/SDL/install/.built
fi
make -j"$(nproc)" koncepcja
cp koncepcja koncepcja.patched
echo "installed $KC/koncepcja.patched ($(git log --oneline -1))"
