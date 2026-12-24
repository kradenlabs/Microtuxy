#!/bin/bash
# Host-only fixture. Execute the real installer in a disposable chroot.
set -euo pipefail
cd "$(dirname "$0")"
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root"/{bin,proc/device-tree,dist}
for tool in sh id tr grep awk df dirname sha256sum mkdir cp cmp; do
    path=$(command -v "$tool")
    cp -L "$path" "$root/bin/$tool"
    ldd "$path" | awk '{for(i=1;i<=NF;i++)if($i~/^\//)print $i}' | while read -r lib; do
        cp -L --parents "$lib" "$root"
    done
done
printf '#!/bin/sh\nexit 0\n' >"$root/bin/sync"
chmod +x "$root/bin/sync"
cp install-on-pro.sh "$root/"
cp dist/* "$root/dist/"
printf 'nextthing,chip-pro\0nextthing,gr8\0' >"$root/proc/device-tree/compatible"
run_installer() {
    chroot "$root" /bin/sh /install-on-pro.sh --install-after-backup <<<"$1"
}
echo 'rootfs / tmpfs rw 0 0' >"$root/proc/mounts"
if run_installer 'BACKED UP AND RAM TESTED'; then exit 1; fi
echo 'ubi0:rootfs / ubifs rw 0 0' >"$root/proc/mounts"
if run_installer 'no'; then exit 1; fi
test ! -e "$root/microtuxy"
run_installer 'BACKED UP AND RAM TESTED'
if run_installer 'BACKED UP AND RAM TESTED'; then exit 1; fi
test ! -e "$root/microtuxy/u-boot-sunxi-with-spl.bin"
for file in zImage sun5i-gr8-chip-pro.dtb rootfs.gz boot.scr; do
    cmp "$root/microtuxy/$file" "dist/$file"
done
echo 'Installer fixture passed'
