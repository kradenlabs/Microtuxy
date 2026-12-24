set -eu
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-
sed -E '/^CONFIG_(MTD|CMD_MTDPARTS|ENV_|SYS_MAX_NAND|SYS_NAND|USB)/d' configs/CHIP_pro_defconfig > configs/microtuxy_defconfig
cat >>configs/microtuxy_defconfig <<'END'
CONFIG_ENV_IS_NOWHERE=y
# CONFIG_MTD is not set
# CONFIG_USB is not set
# CONFIG_NET is not set
# CONFIG_VIDEO is not set
CONFIG_CMD_BOOTZ=y
CONFIG_BOOTDELAY=1
END
make -s microtuxy_defconfig
make -s -j4
cp u-boot-sunxi-with-spl.bin "$OUT/"
cp .config "$OUT/uboot.config"
