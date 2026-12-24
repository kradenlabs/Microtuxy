#!/bin/bash
set -eu
nl="$PWD/libnl-3.11.0"
if [ "${1:-}" != --wpa-only ]; then
    (cd "$nl"
     ./configure --host=arm-linux-gnueabihf --disable-shared --enable-static --disable-cli --disable-pthreads CFLAGS="-Os -ffunction-sections -fdata-sections -std=gnu11"
     grep -qx "#include <time.h>" lib/socket.c || sed -i '/nl-default.h/a#include <time.h>' lib/socket.c
     make -j3 lib/libnl-3.la lib/libnl-genl-3.la)
fi
cd wpa_supplicant-2.11/wpa_supplicant
cat >.config <<'CONFIG'
CONFIG_DRIVER_NL80211=y
CONFIG_LIBNL32=y
CONFIG_CTRL_IFACE=y
CONFIG_BACKEND=file
CONFIG_NO_CONFIG_WRITE=y
CONFIG_NO_CONFIG_BLOBS=y
CONFIG_TLS=internal
CONFIG_INTERNAL_LIBTOMMATH=y
CONFIG_NO_TKIP=y
CONFIG_NO_RRM=y
CONFIG_NO_WMM_AC=y
CONFIG
make -j3 CC=arm-linux-gnueabihf-gcc LIBNL_INC="$nl/include" \
    EXTRA_CFLAGS="-Os -std=gnu11 -ffunction-sections -fdata-sections" \
    LDFLAGS="-static -Wl,--gc-sections -L$nl/lib/.libs" wpa_supplicant wpa_passphrase wpa_cli
for app in wpa_supplicant wpa_passphrase wpa_cli; do
    arm-linux-gnueabihf-strip -o "$OUT/$app" "$app"
done
