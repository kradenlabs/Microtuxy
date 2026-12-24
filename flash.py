"""Microtuxy USB FEL loader. No persistent storage operations."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DIST = Path(__file__).resolve().parent / "dist"
SPL = "u-boot-sunxi-with-spl.bin"
DTB = "sun5i-gr8-chip-pro.dtb"
LOAD = {"zImage": 0x42000000, DTB: 0x42F00000,
        "rootfs.gz": 0x43000000, "boot.scr": 0x43800000}


def verify(folder):
    names = [SPL, *LOAD]
    lines = (folder / "SHA256SUMS").read_text("ascii").splitlines()
    if len(lines) != len(names):
        raise ValueError("Incomplete manifest")
    files = {}
    for name, line in zip(names, lines):
        blob = (folder / name).read_bytes()
        if not blob or line != hashlib.sha256(blob).hexdigest() + "  " + name:
            raise ValueError("Checksum mismatch for " + name)
        files[name] = blob
    for name, end in zip(LOAD, [LOAD[DTB], LOAD["rootfs.gz"], LOAD["boot.scr"], 0x43900000]):
        if LOAD[name] + len(files[name]) > end:
            raise ValueError("RAM slot too small for " + name)
    if (files[SPL][4:12] != b"eGON.BT0" or len(files[SPL]) > 0x100000
            or b"nextthing,chip-pro\0" not in files[SPL]
            or b"nextthing,chip-pro\0nextthing,gr8\0" not in files[DTB]
            or files["zImage"][36:40] != bytes.fromhex("18286f01")
            or not files["rootfs.gz"].startswith(b"\x1f\x8b")
            or not files["boot.scr"].startswith(bytes.fromhex("27051956"))
            or not files["boot.scr"].endswith(
                ("bootz 0x42000000 0x43000000:0x%x 0x42f00000\n" %
                 len(files["rootfs.gz"])).encode())):
        raise ValueError("Unexpected boot image or board")
    return files


def detect():
    listing = subprocess.check_output(["sunxi-fel", "-l"], text=True).strip()
    match = re.fullmatch(r"USB device (\d{3}:\d{3}) +Allwinner A13(?: +[0-9a-fA-F:]+)?", listing)
    if not match:
        raise ValueError("Expected exactly one A13-family FEL device. Found " + repr(listing))
    port = match[1]
    version = subprocess.check_output(["sunxi-fel", "-d", port, "version"], text=True)
    if not version.startswith("AWUSBFEX soc=00001625(A13) "):
        raise ValueError("Unexpected FEL version " + repr(version))
    return port, listing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "probe", "boot"], nargs="?", default="check")
    parser.add_argument("--expect-device")
    args = parser.parse_args()
    action = args.action
    files = verify(DIST)
    print("Verified C.H.I.P. Pro RAM bundle (%d bytes)." % sum(map(len, files.values())))
    if action == "check":
        return
    port, listing = detect()
    if args.expect_device and listing.split() != args.expect_device.split():
        raise ValueError("FEL device changed before transfer")
    print(listing, "\nThis chip ID cannot prove the board model.")
    if action == "probe":
        return
    if input("Confirm the physical board. Type CHIP PRO RAM to boot > ").rstrip("\r") != "CHIP PRO RAM":
        raise ValueError("Cancelled")
    with tempfile.TemporaryDirectory() as tmp:
        for name, blob in files.items():
            (Path(tmp) / name).write_bytes(blob)
        if detect() != (port, listing):
            raise ValueError("USB device changed")
        cmd = ["sunxi-fel", "-d", port, "uboot", SPL]
        for name, address in LOAD.items():
            cmd.extend(["write", hex(address), name])
        subprocess.run(cmd, cwd=tmp, check=True)
    print("Transfer finished. Check USB serial or UART1 at 115200 8N1 for the microtuxy# prompt.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Stopped. {exc}")
