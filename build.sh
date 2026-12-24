#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
src="$PWD"
export OUT="$src/dist"
mkdir -p "$OUT"
work=${WORK:-"$HOME/.cache/microtuxy"}
mkdir -p "$work"
cd "$work"
fetch() {
    if [ ! -f "$1" ]; then wget -O "$1.part" "$2"; mv "$1.part" "$1"; fi
    echo "$3  $1" | sha256sum -c -
    tar xf "$1"
}
fetch libnl-3.11.0.tar.gz https://github.com/thom311/libnl/releases/download/libnl3_11_0/libnl-3.11.0.tar.gz 2a56e1edefa3e68a7c00879496736fdbf62fc94ed3232c0baba127ecfa76874d
fetch wpa_supplicant-2.11.tar.gz https://w1.fi/releases/wpa_supplicant-2.11.tar.gz 912ea06f74e30a8e36fbb68064d6cdff218d8d591db0fc5d75dee6c81ac7fc0a
fetch linux-6.12.85.tar.xz https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.85.tar.xz e35ac999f40a6874493d8d60f33f1150d7a89ae5841c428da82257fbcd070aed
fetch uboot.tar.gz https://codeload.github.com/u-boot/u-boot/tar.gz/refs/tags/v2025.01 2c238311e1f61e4baf8e63da8a84dd382cfc3a38872081ea3fba10a13df293e2
fetch busybox-1.37.0.tar.bz2 https://busybox.net/downloads/busybox-1.37.0.tar.bz2 3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
(cd linux-6.12.85 && bash "$src/kernel.sh")
(cd u-boot-2025.01 && bash "$src/uboot.sh")
(cd busybox-1.37.0 && bash "$src/busybox.sh")
bash "$src/wireless.sh"
bash "$src/sdk.sh"
bash "$src/package.sh"
python3 "$src/flash.py" check
