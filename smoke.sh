set -eu
cd "$(dirname "$0")"
dtb=${1:-tests/sun4i-a10-cubieboard.dtb}
log=$(mktemp)
trap 'rm -f "$log"' EXIT
(
  sleep 3
  printf 'uname -a\nfree\nps\ncat /proc/mounts\n'
  printf 'wpa_supplicant -v\nwpa_cli -v\nwifi status\n'
  printf 'ifconfig lo\nping -c 1 127.0.0.1 && echo SMOKE_OK\n'
  sleep 6
  printf '\001x'
) | timeout 15 qemu-system-arm -M cubieboard -m 512M -nographic -nic none -kernel dist/zImage -dtb "$dtb" -initrd dist/rootfs.gz -append 'console=ttyS0,115200n8 rdinit=/init panic=0 microtuxy.app=1 mem=256M' | tee "$log"
grep -q '^SMOKE_OK' "$log"
grep -q '^wpa_supplicant v2.11' "$log"
grep -q '^wpa_cli v2.11' "$log"
grep -q '^No wlan0 detected' "$log"
