"""Drive the real ARM editor in QEMU from Ubuntu."""
import os, select, subprocess, time
from pathlib import Path
p = subprocess.Popen(["bash","emu.sh"],cwd=Path(__file__).resolve().parent,
                     stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
buf = b""
def send(keys):
    p.stdin.write(keys)
    p.stdin.flush()
def expect(text, timeout=35):
    global buf
    end=time.monotonic()+timeout
    while text not in buf:
        if not select.select([p.stdout],[],[],max(0,end-time.monotonic()))[0]:
            raise AssertionError((text,buf[-400:]))
        chunk=os.read(p.stdout.fileno(),4096)
        if not chunk:
            raise AssertionError((text,buf[-400:]))
        buf+=chunk
    buf=buf.split(text,1)[1]
try:
    expect(b"microtuxy# ")
    def command(line, result):
        send(line+b"\r")
        expect(result)
        expect(b"microtuxy# ")
    command(b"mtc cmndio /apps/mano.rs.mtx", b"mano is already installed")
    command(b"mtc cmndio /apps/hello.rs.mtx", b"Ready: hello")
    command(b"hello", b"Hello from Rust")
    command(b"mtc cmndio /apps/hello.py.mtx", b"Command already in use")
    command(b"mtc cmndio /apps/hello.py.mtx cd", b"Command already in use")
    command(b"echo 'import sys;print(sys.argv[1:])' > /tmp/a.py", b"/tmp/a.py")
    command(b"mtc build /tmp/a.py /apps/exampleapp.mtx", b"Built /apps/exampleapp.mtx")
    command(b"mtc cmndio /apps/exampleapp.mtx", b"Ready: exampleapp")
    command(b"exampleapp 'two words' three", b"['two words', 'three']")
    print("PASS: cmndio, arguments, name collisions and built-in Mano")
    send(b"mano demo.py\r")
    expect(b"^X Exit")
    send(b"print('mno')\x1b[D\x1b[D\x1b[D\x1b[Da\x13")
    expect(b"Saved in RAM")
    send(b"\x18")
    expect(b"microtuxy# ")
    send(b"python /tmp/demo.py\r")
    expect(b"\nmano\r")
    expect(b"microtuxy# ")
    send(b"mano demo.py\r")
    expect(b"^X Exit")
    send(b"x\x18")
    expect(b"Save changes?")
    send(b"n")
    expect(b"microtuxy# ")
    send(b"cat /tmp/demo.py\r")
    expect(b"print('mano')")
    print("PASS: editing, arrows, save, shell restore, Python execution, reopen and discard")
finally:
    if p.poll() is None:
        send(b"\x01x")
        p.wait(timeout=5)
