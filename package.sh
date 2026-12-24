set -euo pipefail
cd "$(dirname "$0")"
out="$PWD/dist"
grep -qx CONFIG_COMPAT_32BIT_TIME=y "$out/linux.config" || { echo "Rebuild Linux with 32-bit time syscall support for Wi-Fi" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p bin sbin usr/bin usr/sbin root etc proc sys dev tmp run
cp "$out/busybox" bin/
mkdir -p lib/firmware/rtw88
cp "$out/../firmware/rtw8723d_fw.bin" lib/firmware/rtw88/
cp "$out/../firmware"/regulatory.db* lib/firmware/
cp "$out"/wpa_* "$out/../wifi" "$out/../dhcp" bin/
chmod 755 bin/*
cp "$out/../init" init
chmod 755 init bin/busybox
for script in init bin/wifi bin/dhcp; do qemu-arm -cpu cortex-a8 bin/busybox sh -n "$script"; done
chmod 1777 tmp
echo 'root:x:0:0:root:/root:/bin/sh' >etc/passwd
echo 'root:x:0:' >etc/group
qemu-arm -cpu cortex-a8 bin/busybox --list >"$out/applets.txt"
while read -r app; do
    if [ "$app" != busybox ]; then ln -s busybox "bin/$app"; fi
done <"$out/applets.txt"
for app in sh setsid cttyhack mount mkdir sleep udhcpc ifconfig route wpa_supplicant wpa_passphrase wpa_cli; do test -x "bin/$app"; done
find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0 --reproducible >"$out/root.cpio.tmp"
gzip -9n <"$out/root.cpio.tmp" >"$out/rootfs.gz"
cd "$out"
rm root.cpio.tmp
printf 'setenv bootargs console=ttyS0,115200n8 rdinit=/init panic=0 g_serial.iProduct=Microtuxy g_serial.iSerialNumber=MicrotuxyPro\nbootz 0x42000000 0x43000000:0x%x 0x42f00000\n' "$(stat -c%s rootfs.gz)" >boot.cmd
mkimage -A arm -O linux -T script -C none -n Microtuxy -d boot.cmd boot.scr
sha256sum u-boot-sunxi-with-spl.bin zImage sun5i-gr8-chip-pro.dtb rootfs.gz boot.scr >SHA256SUMS
