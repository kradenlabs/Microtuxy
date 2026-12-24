#!/bin/sh
set -eu
cd "$(dirname "$0")"
command -v qemu-system-arm >/dev/null || {
    echo 'Install QEMU in Ubuntu with sudo apt update && sudo apt install qemu-system-arm' >&2
    exit 1
}
echo 'Microtuxy emulator | Exit with Ctrl+A, then X | No physical board required'
exec qemu-system-arm -M cubieboard -m 512M -nographic -nic none \
    -kernel dist/zImage -dtb tests/sun4i-a10-cubieboard.dtb -initrd dist/rootfs.gz \
    -append 'console=ttyS0,115200n8 rdinit=/init panic=0 microtuxy.app=1 mem=256M'
