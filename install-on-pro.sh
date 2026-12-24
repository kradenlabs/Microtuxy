#!/bin/sh
# Run from the original Linux installation, after testing the FEL image.
set -eu
die() { echo "Stopped. $*" >&2; exit 1; }
[ "${1:-}" = "--install-after-backup" ] || die "Read README.md and test RAM boot first."
[ "$(id -u)" = 0 ] || die "Root required."
tr '\000' '\n' </proc/device-tree/compatible | grep -qx 'nextthing,chip-pro' || die "Board mismatch."
[ "$(awk '$2=="/" {print $3}' /proc/mounts)" = ubifs ] || die "Root is not UBIFS."
[ ! -e /microtuxy ] && [ ! -L /microtuxy ] || die "/microtuxy already exists."
avail=$(df -Pk / | awk 'NR==2 {print $4}')
[ "$avail" -ge 32768 ] || die "Need 32 MiB free."
cd "$(dirname "$0")/dist"
sha256sum -c SHA256SUMS || die "Bundle mismatch."
echo 'This writes files to internal flash. Default boot stays unchanged.'
echo 'Type BACKED UP AND RAM TESTED to continue'
read -r reply
[ "$reply" = 'BACKED UP AND RAM TESTED' ] || die "Cancelled."
umask 077
mkdir /microtuxy
for file in zImage sun5i-gr8-chip-pro.dtb rootfs.gz boot.scr; do
    cp "$file" /microtuxy/
done
sync
for file in zImage sun5i-gr8-chip-pro.dtb rootfs.gz boot.scr; do
    cmp "$file" "/microtuxy/$file" || die "Verification failed. Do not boot these files."
done
echo 'Files verified in /microtuxy. Use the manual boot instructions in README.md.'
