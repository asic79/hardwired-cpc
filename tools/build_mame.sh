#!/bin/sh
# Build a headless-ish MAME with only the Amstrad driver, plus the static SDL2 it
# needs. No root here, so everything lands in tools/prefix.
#
#   ./build_mame.sh
#
# Result: tools/emu/src/mame-mame0289/mame
set -e
TOP="$(cd "$(dirname "$0")/.." && pwd)"   # the project root, from this script's place
ROOT="$TOP/tools/emu"
PREFIX="$TOP/tools/prefix"
MAMEVER=mame0289
MAMEDIR=mame-mame0289      # tarball mame0289.tar.gz extracts to mame-mame0289
SDLVER=SDL2-2.30.9

mkdir -p "$ROOT/src" "$PREFIX"
cd "$ROOT/src"

# ---------------------------------------------------------------- SDL2 (static)
if [ ! -f "$PREFIX/lib/libSDL2.a" ]; then
    if [ ! -d "$SDLVER" ]; then
        echo "== fetching SDL2"
        curl -sSL -o sdl2.tar.gz \
            "https://github.com/libsdl-org/SDL/releases/download/release-2.30.9/SDL2-2.30.9.tar.gz"
        tar xf sdl2.tar.gz
    fi
    cd "$SDLVER"
    echo "== configuring SDL2"
    ./configure --prefix="$PREFIX" --disable-shared --enable-static \
        --disable-audio --disable-joystick --disable-haptic --disable-sensor \
        --disable-power --disable-filesystem --disable-video-x11 \
        --disable-video-wayland --disable-video-kmsdrm --disable-video-vivante \
        --disable-video-opengl --disable-video-vulkan --disable-video-offscreen \
        --disable-libudev --disable-dbus --disable-ime > configure.log 2>&1
    echo "== building SDL2 (-j8)"
    make -j8 > make.log 2>&1
    make install >> make.log 2>&1
    cd ..
fi

# ------------------------------------------------------------------ MAME driver
if [ ! -d "$MAMEDIR" ]; then
    echo "== fetching MAME $MAMEVER"
    curl -sSL -o mame.tar.gz \
        "https://github.com/mamedev/mame/archive/refs/tags/$MAMEVER.tar.gz"
    tar xf mame.tar.gz
fi

cd "$MAMEDIR"
export PATH="$PREFIX/bin:$PATH"
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig"
echo "== building MAME ($MAMEVER, Amstrad driver only, -j4)"
make -j4 SUBTARGET=amstrad SOURCES=src/mame/amstrad/amstrad.cpp \
     OPTIMIZE=1 NOWERROR=1 TOOLS=0 USE_OPENGL=0 > build.log 2>&1
echo "== done: $ROOT/src/$MAMEDIR/mame"
ls -l mame
