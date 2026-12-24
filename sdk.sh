#!/bin/bash
# Build ARM runtimes, with the standard library compressed for the RAM disk.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
cd "${WORK:-$HOME/.cache/microtuxy}"
mkdir -p sdk
cd sdk
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
fetch() {
    local file=${1##*/}
    if [ ! -f "$file" ]; then wget -O "$file.part" "$1"; mv "$file.part" "$file"; fi
    echo "$2  $file" | sha256sum -c -
}
deb() {
    fetch "https://deb.debian.org/debian/pool/main/${1}_armhf.deb" "$2"
    dpkg-deb -x "${1##*/}_armhf.deb" "$stage/raw"
}
deb p/python3.13/python3.13-minimal_3.13.5-2+deb13u5 8b8d7a8e322f91f07bbfae106b06f0b705254735b97596b07a2f580f564211cf
deb p/python3.13/libpython3.13-minimal_3.13.5-2+deb13u5 7c0dd912eecd89f43106b0783873cbfde17567205aaec70cace16dacd12921ee
deb p/python3.13/libpython3.13-stdlib_3.13.5-2+deb13u5 70ee5d3a88277e3015293a01ee4df31ee1edc36910b026f8f98d480717f1f8b5
deb g/glibc/libc6_2.41-12+deb13u6 9ee31e08c0f49c731883c22ea9ae94019bae6a751114afd66a2facbf50e6f6b6
deb z/zlib/zlib1g_1.3.dfsg+really1.3.1-1+deb13u1 b16974b6df584157f5d2bb0f3a75e6688ee6d39f7b7f7e9261b445933e7c12ad
deb e/expat/libexpat1_2.9.0-1~deb13u1 8203553985d03a1b0d766808e189a60d7632bc369f9540cdfdb9c4de222b4e49
cd ..
fetch https://codeload.github.com/micropython/micropython/tar.gz/refs/tags/v1.25.0 b9fa8ca6725332efbc4b796696c9a794460304c6535bbc5cca809c818befc886
tar xf v1.25.0
cd micropython-1.25.0
cat >>ports/unix/variants/minimal/mpconfigvariant.h <<'END'

#define MICROPY_PERSISTENT_CODE_LOAD (1)
#define MICROPY_PY_BUILTINS_FLOAT (1)
#define MICROPY_FLOAT_IMPL (MICROPY_FLOAT_IMPL_DOUBLE)
#define MICROPY_LONGINT_IMPL (MICROPY_LONGINT_IMPL_MPZ)
#define MICROPY_PY_MATH (1)
END
make -C ports/unix -j3 VARIANT=minimal CROSS_COMPILE=arm-linux-gnueabihf- LDFLAGS_EXTRA=-static
make -C mpy-cross -j3 CROSS_COMPILE=arm-linux-gnueabihf- CFLAGS_EXTRA=-Wno-error LDFLAGS_EXTRA=-static
usr=$stage/raw/usr
mkdir -p "$stage/root"/{bin,lib,usr/bin,usr/lib/python3.13/lib-dynload,usr/share/licenses}
cp ports/unix/build-minimal/micropython mpy-cross/build/mpy-cross "$stage/root/bin/"
cp LICENSE "$stage/root/usr/share/licenses/MicroPython"
cd "$stage/root"
for f in "$usr"/share/doc/*/copyright; do cp "$f" "usr/share/licenses/$(basename "$(dirname "$f")")"; done
cp "$usr/bin/python3.13" usr/bin/
ln -s python3.13 usr/bin/python3
ln -s python3.13 usr/bin/python
cp -L "$usr"/lib/arm-linux-gnueabihf/{ld-linux-armhf.so.3,libc.so.6,libm.so.6,libexpat.so.1,libz.so.1} /usr/arm-linux-gnueabihf/lib/libgcc_s.so.1 lib/
cp "$usr"/lib/python3.13/lib-dynload/{resource,termios,mmap}.*.so usr/lib/python3.13/lib-dynload/
# Cache commonly imported modules with the target Python bytecode version.
PYTHONHOME="$usr" qemu-arm -L "$PWD" usr/bin/python3.13 -S -c 'import os,sys,hashlib,zlib,subprocess,tempfile,struct,json,random,math'
python3 - "$usr/lib/python3.13" <<'END'
import sys,zipfile,pathlib
root=pathlib.Path(sys.argv[1])
with zipfile.ZipFile('usr/lib/python313.zip','w',zipfile.ZIP_DEFLATED) as out:
    for f in root.rglob('*.py'):
        name=f.relative_to(root)
        if f.is_file() and name.parts[0] not in ('ensurepip','venv','idlelib','tkinter','test','turtledemo','pydoc_data','unittest','distutils'):
            cache=f.parent/'__pycache__'/(f.stem+'.cpython-313.pyc')
            if cache.exists():
                out.writestr(str(name)+'c',cache.read_bytes()[:4]+b'\x01'+bytes(11)+cache.read_bytes()[16:])
            else:
                out.write(f,name)
END
PYTHONHOME="$PWD/usr" qemu-arm -L "$PWD" usr/bin/python3.13 -S -c 'import os, marshal, struct, hashlib, zlib, resource, subprocess, tempfile, math;print("CPython ready")'
tar czf "$src/dist/sdk.tar.gz" .
