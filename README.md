# Microtuxy for Next Thing Co. C.H.I.P. Pro

For a Git checkout, follow **Build and tests** first to create dist. For a prebuilt ZIP, start with the offline check. The USB loader runs a temporary Linux system and leaves the original installation in place. Only the optional on-board installer writes files to internal storage. Neither path replaces the bootloader.

## Try it without connecting the board

From this folder in PowerShell run `python flash.py check`. This validates the SHA-256 manifest, formats, board strings and RAM layout without USB access. These checks detect corruption. Use only trusted bundles since the checksums are bundled with the code.

For an emulated session run `wsl bash smoke.sh`. It starts a related Cubieboard A10 machine with a test device tree, limits Linux to 256 MiB, runs diagnostics and exits. The included kernel and initramfs reached the shell and reported about 8.6 MiB used. Emulation skips the Pro SPL, U-Boot, USB and actual board peripherals. The unrelated emulated Ethernet and reserved memory warnings are expected in this configuration.

## First boot over USB

1. Confirm that the board is a **C.H.I.P. Pro with GR8**. Stop if uncertain. Disconnect other FEL devices. Shut down the installed OS cleanly. Use a known good data cable and stable power. Never interrupt a running storage write.
2. On the official Pro Developer's Kit use its USB0 + UART1 connector. Hold FEL while connecting power, then release. Open the kit's UART1 serial port at **115200 8N1**, no flow control. A bare module needs a suitable carrier with documented FEL and UART access. Do not guess pin connections. See the [Pro Developer's Kit guide](https://docs.getchip.cc/chip_pro_devkit).
3. Use Linux with Python 3 and sunxi-tools. On Ubuntu these are available via `sudo apt install python3 sunxi-tools`. On Windows, WSL2 needs USB passthrough. See [Microsoft's USB guide](https://learn.microsoft.com/en-us/windows/wsl/connect-usb). Keep Ubuntu running, use `usbipd list` in PowerShell, identify only the FEL device (1f3a:efe8), run `usbipd bind --busid BUSID` as administrator once, then `usbipd attach --wsl --busid BUSID` with its actual bus ID. Keep the serial adapter on Windows. If in doubt, stop.
4. In Ubuntu, from the project directory, run `sudo python3 flash.py probe`. This checks FEL identification. A13 is the expected family identifier and is shared with other boards. If identification fails, stop and check the cable, permissions and board model.
5. Run `sudo python3 flash.py boot` and type `CHIP PRO RAM` only after confirming the physical board. Leave the serial terminal idle through the U-Boot countdown. Look for `microtuxy#`. A successful USB transfer alone does not confirm boot.
6. Try `free`, `ps`, `uname -a`, `vi` and `busybox --list`. All session files are temporary. To return to the installed OS, power cycle the RAM session without holding FEL. If boot stalls, capture the serial log, remove power and retry normal boot. Do not erase NAND or save U-Boot variables.

The RAM path uses [sunxi FEL](https://docs.u-boot.org/en/latest/board/allwinner/sunxi.html) to start the Pro SPL and U-Boot. Both U-Boot and Linux have MTD disabled. No graphical desktop, package manager or persistent user data. The local serial shell has unrestricted root access. Use in a trusted setting only.

## Wi-Fi

The [Pro](https://docs.getchip.cc/chip_pro) uses RTL8723DS over SDIO. Use a visible 2.4 GHz WPA2-Personal network with AES/CCMP. In the serial shell run `wifi scan`, then `wifi connect`. Enter the exact network name and the passphrase at the hidden prompt. DHCP supplies IPv4 and DNS. Check `wifi status` or disconnect with `wifi off`. Credentials stay in RAM and disappear on disconnect or power loss. No automatic login, WPA3-only or enterprise support.

The emulator checks the tools, missing-radio handling and loopback. Real radio association and DHCP still need verification on the Pro. If wlan0 is missing, check `dmesg` for SDIO and firmware errors. Keep the loader and image together because the larger root filesystem requires the updated script address.

The firmware directory includes the unmodified [Realtek firmware](https://gitlab.com/kernel-firmware/linux-firmware/-/tree/main/rtw88) and Ubuntu wireless-regdb 2026.05.30 with license notices.

## Optional side-by-side installation

**Skip this on your only board unless you have verified backup and recovery, successful RAM boot and a working serial U-Boot console.** Flash media can fail even during normal file writes. This path was tested with a simulated filesystem only. It stores a bootable copy in the existing UBIFS root. It does not change automatic boot or make session files persistent.

Before installing, check the original U-Boot supports `ubi`, `ubifsmount`, `ubifsload`, `source`, raw initrd and `bootz`. Confirm the exact existing UBI partition and root volume from the original boot log and `printenv`. If unknown or unsupported, stay with FEL. Do not change partition settings.

From the original Linux OS, copy this project's dist directory and install-on-pro.sh into the same temporary folder, preferably in RAM. As root run `sh install-on-pro.sh --install-after-backup` from there. It requires a matching device tree, UBIFS root, 32 MiB free, valid checksums, an absent /microtuxy directory and typed confirmation. It copies and compares four files. A partial directory after failure must not be booted.

For a one-time boot interrupt the **original** U-Boot. Use its known working UBI selection and mount commands for the original root volume. Only proceed when that volume is mounted. Run each line separately and check success and byte count against dist before the next. Stop on any error and restart normally.

```
ubifsload 0x42000000 /microtuxy/zImage
ubifsload 0x42f00000 /microtuxy/sun5i-gr8-chip-pro.dtb
ubifsload 0x43000000 /microtuxy/rootfs.gz
ubifsload 0x43800000 /microtuxy/boot.scr
source 0x43800000
```

No saveenv is needed. Restart normally to return to the original OS. To reclaim space there, inspect /microtuxy and remove only the four installed files and the empty directory.

## Build and tests

To build on Ubuntu with a Linux filesystem for the source cache, install the following dependencies and run the scripts from this directory.

```sh
sudo apt install pkg-config build-essential gcc-arm-linux-gnueabihf libc6-dev-armhf-cross bison flex bc libssl-dev libgnutls28-dev swig python3-dev python3-setuptools python3-pyelftools libelf-dev qemu-user qemu-system-arm cpio u-boot-tools device-tree-compiler wget xz-utils bzip2 gzip
bash build.sh
python3 -B -m unittest
bash smoke.sh
sudo bash test-install.sh
```

The last command uses a temporary chroot on the build host. The smoke test fixture under tests is only for QEMU. The board uses dist/sun5i-gr8-chip-pro.dtb. The build script downloads hash-pinned upstream Linux 6.12.85, U-Boot 2025.01 BusyBox 1.37.0, libnl 3.11.0 and wpa_supplicant 2.11 archives. The scripts describe the configuration changes and dist contains the resolved configs. See GPL-2.0.txt and upstream licenses. The static BusyBox uses the Ubuntu armhf glibc toolchain. For redistribution, include corresponding sources and satisfy all applicable license requirements.
