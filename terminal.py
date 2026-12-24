"""Windows RAM boot and USB terminal for Microtuxy."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from serial import Serial
from serial.tools import list_ports, miniterm

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
USB = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "usbipd-win" / "usbipd.exe"


def run(*cmd, data=None):
    p = subprocess.run(cmd, cwd=ROOT, input=data, capture_output=True, text=True, timeout=75)
    if p.returncode:
        raise RuntimeError((p.stdout + p.stderr).strip() or "Command failed")
    return p.stdout


def console():
    ports = [p.device for p in list_ports.comports()
             if (p.vid, p.pid) == (0x0525, 0xa4a7) and
             (p.serial_number or "").lower() == "microtuxypro"]
    if len(ports) > 1:
        raise RuntimeError("Connect only one Microtuxy board.")
    return ports[0] if ports else None


def boot():
    devices = [d for d in json.loads(run(USB, "state"))["Devices"]
               if d["BusId"] and d["InstanceId"].upper().startswith("USB\\VID_1F3A&PID_EFE8")]
    if len(devices) != 1:
        raise RuntimeError("Connect one C.H.I.P. Pro in FEL mode, then reopen the terminal.")
    device = devices[0]
    bus = device["BusId"]
    if not device["PersistedGuid"]:
        raise RuntimeError(f"First share the FEL device in administrator PowerShell with usbipd bind --busid {bus}")
    linux = ["wsl.exe", "-d", "Ubuntu", "-u", "root", "--"]
    print(run(*linux, "python3", "-B", "flash.py", "check").strip())
    attached = not device["ClientIPAddress"]
    if attached:
        run(USB, "attach", "--wsl", "--busid", bus)
        time.sleep(1)
    try:
        probe = run(*linux, "python3", "-B", "flash.py", "probe")
        line = next(s for s in probe.splitlines() if s.startswith("USB device "))
        print(line)
        trusted = ROOT / "board.local"
        sid = line.split()[-1]
        if not (trusted.exists() and len(sid) == 35 and trusted.read_text().strip() == sid):
            if input("Confirm this is a C.H.I.P. Pro. Type CHIP PRO RAM > ") != "CHIP PRO RAM":
                raise RuntimeError("Cancelled.")
        print("Loading Microtuxy into RAM...", flush=True)
        run(*linux, "python3", "-B", "flash.py", "boot", "--expect-device", line,
            data="CHIP PRO RAM\n")
    finally:
        if attached:
            try:
                run(USB, "detach", "--busid", bus)
            except RuntimeError:
                pass  # Device may already have re-enumerated.
    print("Transfer complete. Waiting for the USB shell...", flush=True)
    for _ in range(45):
        port = console()
        if port:
            return port
        time.sleep(1)
    raise RuntimeError("No USB shell detected. Boot unconfirmed. No automatic retry.")


def main():
    print("Microtuxy   /   C.H.I.P. Pro   /   RAM only")
    port = console() or boot()
    with Serial(port, 115200, timeout=0.3) as link:
        link.write(b"\r")
        response = b""
        for _ in range(25):
            response += link.read(512)
            if b"microtuxy#" in response:
                print("Linux shell confirmed on", port)
                break
        else:
            print("USB serial connected. No shell prompt yet.")
    if "--check-shell" in sys.argv:
        if b"microtuxy#" not in response:
            raise RuntimeError("Shell unconfirmed")
        return
    print("Press Enter for a prompt. Ctrl+] exits. Try wifi scan or wifi connect.")
    sys.argv = ["miniterm", port, "115200", "--raw", "--eol", "CR"]
    miniterm.main()


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as error:
        print("Stopped.", error)
        if "--check-shell" not in sys.argv:
            input("Press Enter to close.")
        sys.exit(1)
