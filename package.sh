set -euo pipefail
cd "$(dirname "$0")"
out="$PWD/dist"
grep -qx CONFIG_COMPAT_32BIT_TIME=y "$out/linux.config" || { echo "Rebuild Linux with 32-bit time syscall support for Wi-Fi" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p bin sbin usr/bin usr/sbin root etc proc sys dev tmp run
cp "$out/busybox" bin/
tar xzf "$out/sdk.tar.gz"
cp "$out/../mtc.py" bin/mtc
cp "$out/../mano" bin/mano
mkdir -p apps examples
cp "$out/../examples/"* examples/
for app in "$out/../apps/"*.mtx; do
    [ -f "$app" ] || continue
    python3 "$out/../mtc.py" info "$app" >/dev/null
    cp "$app" apps/
done
test -s apps/mano.rs.mtx || { echo "Missing built-in Mano app" >&2; exit 1; }
chmod 644 apps/*.mtx
echo Microtuxy >etc/microtuxy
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
find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0 --reproducible | gzip -6n >"$out/rootfs.gz.new"
cd "$out"
test "$(stat -c%s rootfs.gz.new)" -le 16777216 || { echo "Apps exceed the RAM slot" >&2; rm rootfs.gz.new; exit 1; }
mv rootfs.gz.new rootfs.gz
printf 'setenv bootargs console=ttyS0,115200n8 rdinit=/init panic=0 microtuxy.app=1 g_serial.iProduct=Microtuxy g_serial.iSerialNumber=MicrotuxyPro\nbootz 0x42000000 0x43000000:0x%x 0x42f00000\n' "$(stat -c%s rootfs.gz)" >boot.cmd
mkimage -A arm -O linux -T script -C none -n Microtuxy -d boot.cmd boot.scr
sha256sum u-boot-sunxi-with-spl.bin zImage sun5i-gr8-chip-pro.dtb rootfs.gz boot.scr >SHA256SUMS
