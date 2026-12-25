# Microtuxy for Next Thing Co. C.H.I.P. Pro

For a Git checkout, follow **Build and tests** first to create dist. For a prebuilt ZIP, start with the offline check. The USB loader runs a temporary Linux system and leaves the original installation in place. Only the optional on-board installer writes files to internal storage. Neither path replaces the bootloader.

## Register an app as a command

Mano is built in. Run `mano notes.txt` immediately after boot.

Use `mtc cmndio /apps/exampleapp.mtx` to register an existing app as `exampleapp`. Commands forward arguments to the app using the same unprivileged launcher as `mtc run`. A real example with the included Rust app is

```sh
mtc cmndio /apps/hello.rs.mtx
hello
```

The default name drops .mtx and any trailing .rs, .py or .micro.py. To pick another name use `mtc cmndio /apps/hello.py.mtx greet`, then `greet`. Names start with an ASCII letter and may contain letters, numbers, underscores and hyphens. Existing commands are protected. Register only trusted files in /apps. Registrations last until power-off or reboot. Mano is included in the RAM image on every boot.

## Mano editor

Start a fresh RAM boot with this bundle. Run `mano hello.py` at the Microtuxy prompt. Type directly, with no insert mode. Relative paths use **/tmp** because the editor runs as an unprivileged MTC app. To try the saved file run `python /tmp/hello.py` or `mtc build /tmp/hello.py /tmp/hello.mtx` followed by `mtc run /tmp/hello.mtx`.

| Keys | Action |
| --- | --- |
| Arrows, Home, End, Page Up/Down | Move around |
| Ctrl+S | Save |
| Ctrl+O | Save as. Edit the name, then press Enter. Ctrl+C cancels. |
| Ctrl+X or Ctrl+Q | Exit. For unsaved changes, Y saves, N discards, Ctrl+C cancels. |
| Ctrl+K, Ctrl+U | Cut a line, paste the last cut line |
| Backspace, Delete, Tab | Remove text or indent with spaces |

Use an 80 by 24 terminal or larger for USB serial. The editor is for small UTF-8 files up to 256 KiB. It displays non-ASCII characters as question marks and existing tabs as > while retaining their original values. Save a copy before disconnecting power. Files live only in RAM.

The Rust source is in mano.rs. To rebuild, move the old apps/mano.rs.mtx outside apps first and run `bash mtc.sh mano.rs` in Ubuntu. Run `python3 test-mano.py` for the QEMU editor test.

## Microtuxy apps

Use this developer bundle as a unit. The older RC3 loader expects a smaller RAM image. Close any older emulator or USB terminal before starting the new one. A fresh RAM boot clears session files, so save work first.

### Try the examples

Launch Emulator.cmd, or use Microtuxy.exe for the Pro. Inside the Microtuxy shell run

```sh
ls /apps
mtc run /apps/hello.rs.mtx
mtc run /apps/hello.py.mtx
mtc run /apps/blink.micro.py.mtx
```

### Create an app in either terminal

```sh
echo 'print("Hello from my app")' > /tmp/demo.py
mtc build /tmp/demo.py /tmp/demo.mtx
mtc info /tmp/demo.mtx
mtc run /tmp/demo.mtx
```

For MicroPython use a filename ending in .micro.py. You can edit files with vi, or enter the interactive interpreters with `python` and `micropython`. Ctrl+D leaves the interpreter. The image includes a reduced CPython 3.13.5 standard library and a minimal MicroPython 1.25 Unix port. No pip, TLS stack for Python, or MicroPython hardware-specific machine module is included. MicroPython packages execute by importing the app module, so use top-level statements. Apps are single-file programs. Keep copies of your source on the PC.

### Compile on the PC and load into either target

In PowerShell in the extracted folder run `wsl -d Ubuntu`. Use the following commands in Ubuntu. The current development PC already has these build tools. On a new computer install python3, qemu-user, gcc-arm-linux-gnueabihf, cpio, gzip and u-boot-tools. For Rust, install rustup and use `rustup target add armv7-unknown-linux-musleabihf` with Rust 1.90.0.

```sh
echo 'fn main() { println!("My first Rust app"); }' > demo.rs
bash mtc.sh demo.rs
```

The command compiles with rustc, creates apps/demo.rs.mtx and repacks dist for the next RAM boot. It also accepts .py and .micro.py. Restart the emulator or boot the Pro from FEL, then run `mtc run /apps/demo.rs.mtx`. Rust compilation takes place on Ubuntu to save RAM. This supports single-file Rust using the standard library. No Cargo workspace support is included.

The compiler refuses overwrites. For another build, rename or remove only the old output in apps, then repeat the command. To repack after removing apps run `bash package.sh`. Each compiled payload is limited to 4 MiB and the entire compressed root filesystem to 16 MiB. Check the result with `python3 flash.py check`.

### Execution boundary

MTC wraps compiled ARM ELF, CPython bytecode or MicroPython bytecode in a versioned, compressed .mtx container with a SHA-256 corruption check. There is no executable header or PC file association. The launcher checks the ARMv7 platform, device tree, kernel command line and Microtuxy image marker. It drops root and supplementary groups, limits virtual address space to 64 MiB and runs in temporary storage. Direct interpreter commands from the root shell do not have those restrictions.

This is an accidental-launch safeguard. The format is public, the marker can be imitated, and the checksum proves no authorship. Someone can extract or port a program. Apps share an unprivileged user and can access the network and readable files. Never compile or run untrusted sources or apps. The emulator has no host filesystem share. The Windows terminal and build tools themselves are PC programs.

Run `bash test-apps.sh` in Ubuntu for the QEMU app checks. The hardware test of RC2 predates this developer build.

## Windows USB terminal

Extract the complete **Microtuxy-Mano-Commands.zip** folder and keep Microtuxy.exe beside flash.py and dist. Use a trusted PC. The USB port exposes an unauthenticated root shell.

In RC2 the bare Pro booted Linux 6.12.85 over USB, returned a shell, detected wlan0 and reported about 8.3 MiB used at idle. Wi-Fi association and DHCP are unverified.

1. Install usbipd-win and WSL2 with the distribution named Ubuntu. Inside Ubuntu run `sudo apt install python3 sunxi-tools`.
2. Connect one Pro in FEL mode using a data cable. In administrator PowerShell run `usbipd list`. Identify the FEL device (1f3a:efe8) and run `usbipd bind --busid BUSID` once with its actual bus ID.
3. Double-click Microtuxy.exe. It attaches the device, verifies the RAM image and asks you to type `CHIP PRO RAM` for an unrecognized board. Confirm only for a physical C.H.I.P. Pro. It then waits for the Windows USB serial port and opens the shell. No UART adapter is required for the Linux shell.
4. Press Enter for a prompt. Press **Ctrl+]** to close the terminal. Reopen the app to reconnect without rebooting. Losing power clears this session. A blank board needs a fresh RAM boot each time.

To build the Windows executable with Python 3.13, install `pyserial==3.5` and `pyinstaller==6.22.3`, then run `python -m PyInstaller --onefile --console --name Microtuxy --distpath . terminal.py`.

## Shell commands

| Task | Commands |
| --- | --- |
| Wi-Fi | `wifi scan`, `wifi connect`, `wifi status`, `wifi off` |
| Network | `ifconfig wlan0`, `route -n`, `ping -c 3 1.1.1.1`, `nslookup example.com` |
| System | `uname -a`, `uptime`, `free`, `ps`, `top`, `dmesg` |
| Files | `pwd`, `ls`, `cd /tmp`, `cat`, `vi`, `cp`, `mv`, `mkdir`, `df`, `du` |
| Help | `busybox --list` lists 73 applets. Try `ping --help` for usage. |

The Wi-Fi helper, WPA tools and shell built-ins are separate from the BusyBox list.

## Try it without connecting the board

From this folder in PowerShell run `python flash.py check`. This validates the SHA-256 manifest, formats, board strings and RAM layout without USB access. These checks detect corruption. Use only trusted bundles since the checksums are bundled with the code.

### Interactive emulator

On Windows with Ubuntu in WSL2, extract the entire ZIP and double-click **Emulator.cmd**, or run `wsl -d Ubuntu -- bash emu.sh` from PowerShell in this folder. On Linux run `bash emu.sh`. If QEMU is missing, install it in Ubuntu with `sudo apt update && sudo apt install qemu-system-arm`.

Wait for `microtuxy#` and try `uname -a`, `free`, or `busybox --list`. To quit, press **Ctrl+A**, release, then press **X**. This session uses RAM only and requires no physical board. The included emulator has no Wi-Fi radio. The separate simulated WPA2 test used a test-only kernel and virtual access point.

For an automated test run `wsl -d Ubuntu -- bash smoke.sh`. It starts a related Cubieboard A10 machine with a test device tree, limits Linux to 256 MiB, runs diagnostics and exits. The included kernel and initramfs reached the shell and reported about 8.6 MiB used. Emulation skips the Pro SPL, U-Boot, USB and actual board peripherals. The unrelated emulated Ethernet and reserved memory warnings are expected in this configuration.

## First boot over USB

1. Confirm that the board is a **C.H.I.P. Pro with GR8**. Stop if uncertain. Disconnect other FEL devices. Shut down the installed OS cleanly. Use a known good data cable and stable power. Never interrupt a running storage write.
2. On the official Pro Developer's Kit use its USB0 + UART1 connector. Hold FEL while connecting power, then release. Open the kit's UART1 serial port at **115200 8N1**, no flow control. On a bare Pro, the USB shell becomes available after Linux starts. Early boot logs require UART1. Do not guess pin connections. See the [Pro Developer's Kit guide](https://docs.getchip.cc/chip_pro_devkit).
3. Use Linux with Python 3 and sunxi-tools. On Ubuntu these are available via `sudo apt install python3 sunxi-tools`. On Windows, WSL2 needs USB passthrough. See [Microsoft's USB guide](https://learn.microsoft.com/en-us/windows/wsl/connect-usb). Keep Ubuntu running, use `usbipd list` in PowerShell, identify only the FEL device (1f3a:efe8), run `usbipd bind --busid BUSID` as administrator once, then `usbipd attach --wsl --busid BUSID` with its actual bus ID. Keep the serial adapter on Windows. If in doubt, stop.
4. In Ubuntu, from the project directory, run `sudo python3 flash.py probe`. This checks FEL identification. A13 is the expected family identifier and is shared with other boards. If identification fails, stop and check the cable, permissions and board model.
5. Run `sudo python3 flash.py boot` and type `CHIP PRO RAM` only after confirming the physical board. Leave the serial terminal idle through the U-Boot countdown. Look for `microtuxy#`. A successful USB transfer alone does not confirm boot.
6. Try `free`, `ps`, `uname -a`, `vi` and `busybox --list`. All session files are temporary. If an OS is installed, to return to it, power cycle the RAM session without holding FEL. If boot stalls, capture the serial log, remove power and retry normal boot. Do not erase NAND or save U-Boot variables.

The RAM path uses [sunxi FEL](https://docs.u-boot.org/en/latest/board/allwinner/sunxi.html) to start the Pro SPL and U-Boot. Both U-Boot and Linux have MTD disabled. No graphical desktop, package manager or persistent user data. The local serial shell has unrestricted root access. Use in a trusted setting only.

## Wi-Fi

The [Pro](https://docs.getchip.cc/chip_pro) uses RTL8723DS over SDIO. Use a visible 2.4 GHz WPA2-Personal network with AES/CCMP. In the serial shell run `wifi scan`, then `wifi connect`. Enter the exact network name and the passphrase at the hidden prompt. DHCP supplies IPv4 and DNS. Check `wifi status` or disconnect with `wifi off`. Credentials stay in RAM and disappear on disconnect or power loss. No automatic login, WPA3-only or enterprise support.

RC3 removes unsupported shell arithmetic and restores the ARM time system calls required by wpa_supplicant. Boot the updated RAM image to use it. The emulator checks the tools, missing-radio handling and loopback. Real radio association and DHCP still need verification on the Pro. If wlan0 is missing, check `dmesg` for SDIO and firmware errors. Keep the loader and image together because the larger root filesystem requires the updated script address.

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
ubifsload 0x44000000 /microtuxy/boot.scr
source 0x44000000
```

No saveenv is needed. Restart normally to return to the original OS. To reclaim space there, inspect /microtuxy and remove only the four installed files and the empty directory.

## Build and tests

To build on Ubuntu with a Linux filesystem for the source cache, install the following dependencies and run the scripts from this directory.

```sh
sudo apt install pkg-config build-essential gcc-arm-linux-gnueabihf libc6-dev-armhf-cross bison flex bc libssl-dev libgnutls28-dev swig python3-dev python3-setuptools python3-pyelftools libelf-dev qemu-user qemu-system-arm cpio u-boot-tools device-tree-compiler wget xz-utils bzip2 gzip dpkg-dev
bash build.sh
python3 -B -m unittest
bash smoke.sh
sudo bash test-install.sh
```

The last command uses a temporary chroot on the build host. The smoke test fixture under tests is only for QEMU. The board uses dist/sun5i-gr8-chip-pro.dtb. The build script downloads hash-pinned upstream Linux 6.12.85, U-Boot 2025.01 BusyBox 1.37.0, libnl 3.11.0 and wpa_supplicant 2.11 archives. The scripts describe the configuration changes and dist contains the resolved configs. See GPL-2.0.txt and upstream licenses. The static BusyBox uses the Ubuntu armhf glibc toolchain. For redistribution, include corresponding sources and satisfy all applicable license requirements.

## Contributors

- **Joshua ([@sillyjoshua](https://github.com/sillyjoshua))** created Microtuxy and tested it on the C.H.I.P. Pro.
- **OpenAI Codex** provided AI assistance with the Linux build, USB loader, MTC compiler, Mano editor, documentation and emulator tests.
