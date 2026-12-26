#!/bin/sh
# Build the reference emulator: konCePCja (https://github.com/ikari-pl/konCePCja)
# from upstream master, 6.10.0 or later (the Plus fixes this project needs are in it).  Installed as
# tools/emu/konCePCja/koncepcja.patched, the name the harness looks for.
# Needs git, make, cmake, a C++ compiler, the freetype / libpng / zlib dev
# packages; SDL is built from the submodule.  tools/emu is git-ignored.
#
#   tools/build_konCePCja.sh          (KC_REF=<commit> pins a revision)
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"
KC="$TOP/tools/emu/konCePCja"
mkdir -p "$TOP/tools/emu"
[ -d "$KC" ] || git clone https://github.com/ikari-pl/konCePCja.git "$KC"
cd "$KC"
git remote get-url upstream >/dev/null 2>&1 || \
    git remote add upstream https://github.com/ikari-pl/konCePCja.git
git fetch upstream
git checkout -B upstream-master "${KC_REF:-upstream/master}"
git submodule update --init
if [ ! -f vendor/SDL/install/lib/libSDL3.so ]; then
    (cd vendor/SDL &&
     cmake -B build -DCMAKE_BUILD_TYPE=Release -DSDL_SHARED=ON -DSDL_STATIC=OFF \
           -DCMAKE_INSTALL_PREFIX="$PWD/install" &&
     cmake --build build -j"$(nproc)" && cmake --install build)
fi
make -j"$(nproc)" koncepcja
cp koncepcja koncepcja.patched
echo "installed $KC/koncepcja.patched ($(git log --oneline -1))"
