#!/usr/bin/python3.13 -IS
"""Microtuxy compiler and app launcher. Only use trusted sources and apps."""
import os
import sys
import struct
import hashlib
import zlib
import subprocess
import tempfile

MAGIC = b'MTX\x00ARM7\x01'
HEADER = struct.Struct('<9sBII32s')
LIMIT = 4 << 20
PY, MICRO, RUST = 1, 2, 3
USAGE = """mtc build FILE.py|FILE.micro.py|FILE.rs [OUTPUT.mtx]
mtc run FILE.mtx [arguments...]
mtc info FILE.mtx
mtc cmndio /apps/FILE.mtx [COMMAND]
Use the PC cross-compiler for Rust. Only run trusted apps."""
COMPILE = """import sys,marshal,os
src=sys.argv[1]
code=compile(open(src,'rb').read(),os.path.basename(src),'exec')
sys.stdout.buffer.write(marshal.dumps(code))"""


def guest():
    if not sys.platform.startswith('linux') or os.uname().machine != 'armv7l':
        return False
    try:
        with open('/proc/device-tree/compatible','rb') as f:
            board = f.read().split(b'\0')[0]
        with open('/proc/cmdline') as f:
            args = f.read().split()
        return (board in (b'nextthing,chip-pro', b'cubietech,a10-cubieboard')
                and 'microtuxy.app=1' in args and os.path.isfile('/etc/microtuxy'))
    except OSError:
        return False


def build(source, output):
    source = os.path.abspath(source)
    if not output.endswith('.mtx') or os.path.exists(output) or os.path.islink(output):
        raise ValueError('Choose a new .mtx output name. Existing files are never replaced.')
    on_board = guest()
    with tempfile.TemporaryDirectory() as tmp:
        target = os.path.join(tmp,'program')
        if source.endswith('.rs'):
            if on_board:
                raise ValueError('Compile Rust in Ubuntu on your PC with bash mtc.sh FILE.rs')
            kind = RUST
            subprocess.run(['rustc','--edition=2021','--crate-name','microapp',
                            '--target=armv7-unknown-linux-musleabihf',
                            '-Clinker=arm-linux-gnueabihf-gcc','-Copt-level=s',
                            '-Cstrip=symbols','-Cpanic=abort',source,'-o',target],check=True)
        elif source.endswith('.py'):
            micro = source.endswith('.micro.py')
            kind = MICRO if micro else PY
            if on_board:
                compiler = ['/bin/mpy-cross' if micro else '/usr/bin/python3.13']
            else:
                sdk = os.path.join(tmp,'sdk')
                os.mkdir(sdk)
                archive = os.path.join(os.path.dirname(os.path.abspath(__file__)),'dist','sdk.tar.gz')
                subprocess.run(['tar','xzf',archive,'-C',sdk],check=True)
                compiler = (['qemu-arm',sdk+'/bin/mpy-cross'] if micro else
                            ['qemu-arm','-L',sdk,'-E','PYTHONHOME='+sdk+'/usr',sdk+'/usr/bin/python3.13'])
            if micro:
                subprocess.run(compiler+['-o',target,source],check=True)
            else:
                with open(target,'wb') as f:
                    subprocess.run(compiler+['-S','-c',COMPILE,source],stdout=f,check=True)
        else:
            raise ValueError('Expected .rs, .py or .micro.py')
        with open(target,'rb') as f:
            data = f.read(LIMIT+1)
    if not 0 < len(data) <= LIMIT:
        raise ValueError('Compiled payload must be 1 byte to 4 MiB')
    packed = zlib.compress(data,9)
    header = HEADER.pack(MAGIC,kind,len(data),len(packed),hashlib.sha256(bytes([kind])+packed).digest())
    with open(output,'xb') as f:
        f.write(header+packed)
    print('Built',output)


def read_app(name):
    if not name.endswith('.mtx'):
        raise ValueError('Expected a .mtx app')
    with open(name,'rb') as f:
        header = f.read(HEADER.size)
        if len(header) != HEADER.size:
            raise ValueError('Truncated app')
        magic,kind,size,length,digest = HEADER.unpack(header)
        if magic != MAGIC or kind not in (PY,MICRO,RUST) or not 0 < size <= LIMIT or length > LIMIT+65536:
            raise ValueError('Unsupported Microtuxy app')
        raw = f.read(length+1)
    if len(raw) != length or hashlib.sha256(bytes([kind])+raw).digest() != digest:
        raise ValueError('Damaged app')
    dec = zlib.decompressobj()
    code = dec.decompress(raw,size+1)
    if not dec.eof or dec.unused_data or len(code) != size:
        raise ValueError('Invalid payload')
    return kind,code


def run(name, args):
    if not guest():
        raise ValueError('Refusing to run outside Microtuxy on ARMv7')
    kind,data = read_app(name)
    import resource
    if os.geteuid()==0:
        os.setgroups([])
        os.setgid(65534)
        os.setuid(65534)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_AS,(64<<20,64<<20))
    os.umask(0o077)
    os.chdir('/tmp')
    os.environ.clear()
    os.environ.update(PATH='/bin:/usr/bin',HOME='/tmp',TERM='vt100')
    if kind == PY:
        import marshal
        sys.argv=[name]+args
        exec(marshal.loads(data),{'__name__':'__main__','__file__':name})
        return
    if kind == RUST:
        if data[:6]!=b'\x7fELF\x01\x01' or data[18:20]!=b'\x28\x00':
            raise ValueError('Expected ARM ELF inside Rust app')
        fd=os.memfd_create('mtx',0)
        with os.fdopen(fd,'wb',closefd=False) as f:
            f.write(data)
        os.execv('/proc/self/fd/'+str(fd),[name]+args)
    with tempfile.TemporaryDirectory() as d:
        with open(d+'/app.mpy','wb') as f:
            f.write(data)
        sys.exit(subprocess.call(['/bin/micropython','-c','import app',*args],cwd=d))


def command_name(filename):
    if not filename.endswith('.mtx'):
        raise ValueError('Expected a .mtx app')
    stem = filename[:-4]
    for suffix in ('.micro.py', '.py', '.rs'):
        if stem.endswith(suffix):
            return stem[:-len(suffix)]
    return stem


def cmndio(path, alias=None):
    if not guest() or os.geteuid() != 0:
        raise ValueError('Register commands from the Microtuxy root shell')
    path = os.path.abspath(path)
    if os.path.dirname(path) != '/apps' or os.path.islink(path) or not os.path.isfile(path):
        raise ValueError('Choose a regular app in /apps')
    stem = command_name(os.path.basename(path))
    name = stem if alias is None else alias
    if (not name or len(name) > 64 or not name.isascii() or not name[0].isalpha()
            or any(not (ch.isalnum() or ch in "_-") for ch in name)):
        raise ValueError('Choose a command starting with a letter, using letters, digits, - or _')
    read_app(path)
    import shlex
    script = '#!/bin/sh\nexec /bin/mtc run ' + shlex.quote(path) + ' "$@"\n'
    destination = '/bin/' + name
    if os.path.isfile(destination) and not os.path.islink(destination):
        with open(destination, 'rb') as f:
            if f.read(len(script.encode()) + 1) == script.encode():
                print(name, 'is already installed')
                return
    # This minimal ash build lacks "command -v". Reserve builtins and keywords too.
    reserved = set(("alias bg break case cd command continue do done echo elif else "
                    "esac eval exec exit export false fc fg fi for getopts hash help "
                    "if in jobs kill local printf pwd read readonly return set shift "
                    "source test then time times trap true type ulimit umask unalias "
                    "unset until wait while").split())
    if name in reserved or any(os.path.lexists(folder + '/' + name)
                               for folder in ('/bin', '/sbin', '/usr/bin', '/usr/sbin')):
        raise ValueError('Command already in use. Pass a different name after the app path.')
    with open(destination, 'x', encoding='utf-8') as f:
        f.write(script)
    os.chmod(destination, 0o755)
    print('Ready:', name, '(this RAM session)')


def main(args):
    if len(args)>=2:
        cmd,name,*rest=args
        if cmd=='build' and len(rest)<=1:
            return build(name,rest[0] if rest else os.path.splitext(name)[0]+'.mtx')
        if cmd=='cmndio' and len(rest)<=1:
            return cmndio(name,*rest)
        if cmd=='run':
            return run(name,rest)
        if cmd=='info' and not rest:
            kind,data=read_app(name)
            print('Microtuxy ARMv7',('','Python 3.13','MicroPython 1.25','Rust')[kind],len(data),'bytes')
            return
    sys.exit(USAGE)


if __name__=='__main__':
    try:
        main(sys.argv[1:])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error) as e:
        sys.exit('mtc: '+str(e))
