"""Stock Linux in disposable QEMU TCG, no host mounts, disks or NIC."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
INIT=b"""#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox chmod 777 /work
/usr/bin/python3.14 -ISB /guest.py
/bin/busybox poweroff -f
"""


def archive(files):
    stream=bytearray()
    def append(b):
        stream.extend(b)
        stream.extend(bytes(-len(stream)%4))
    for ino,(name,(mode,data)) in enumerate([*files.items(),("TRAILER!!!",(0,b""))],1):
        nums=[ino,mode,0,0,1,0,len(data),0,0,0,0,len(name)+1,0]
        append(b"070701"+b"".join(b"%08x"%n for n in nums)+name.encode()+b"\0")
        append(data)
    return bytes(stream)


def build(target):
    files={}
    def put(name,data=None,mode=0o755):
        name=name.lstrip("/")
        if name in files: return
        if "/" in name: put(name.rsplit("/",1)[0])
        files[name]=((stat.S_IFDIR if data is None else stat.S_IFREG)|mode,data or b"")
    for d in ("dev","proc","sys","work","tmp"): put(d)
    put("init",INIT)
    put("bin/busybox",Path("/usr/bin/busybox").read_bytes())
    put("guest.py",(HERE/"guest.py").read_bytes())
    lib=Path("/usr/lib/python3.14")
    for f in sorted(lib.rglob("*.py")):
        if not set(f.parts)&{"test","tests","idlelib","tkinter","ensurepip","turtledemo"}:
            put(str(f),f.read_bytes(),0o644)
    so=[Path("/usr/bin/python3.14"),*sorted((lib/"lib-dynload").glob("*.so"))]
    for f in so:
        put(str(f),f.read_bytes())
    for line in subprocess.check_output(["ldd",*so],text=True).splitlines():
        m=re.search(r"(/[^ ]+) \(0x",line)
        if m:
            k=m.group(1)
            put(k,Path(k).read_bytes())
    target.write_bytes(archive(files))


def boot(root,files,code):
    if any(not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",n) or n in (".","..") for n in files):
        raise ValueError("desk name")
    prefix=root/"tools"
    usr=prefix/"usr"
    kernel,=(prefix/"boot").glob("vmlinuz-*")
    packet=json.dumps(dict(files=files,code=code),ensure_ascii=False).encode()
    if len(packet)>420000: raise ValueError("payload")
    with tempfile.TemporaryDirectory() as d:
        disk=Path(d)/"boot.cpio"
        disk.write_bytes((root/"base.cpio").read_bytes()+archive({"request":(stat.S_IFREG|0o444,packet)}))
        args=[usr/"bin/qemu-system-x86_64","-L",usr/"share/qemu","-bios",usr/"share/seabios/bios-256k.bin",
              "-machine","pc,accel=tcg","-cpu","max","-m","512","-smp","1","-nodefaults","-no-user-config",
              "-display","none","-monitor","none","-serial","stdio","-nic","none","-no-reboot",
              "-kernel",kernel,"-initrd",disk,"-append",
              "console=ttyS0 earlyprintk=serial quiet loglevel=2 panic=-1 rdinit=/init"]
        env=dict(LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
        r=subprocess.run(args,env=env,cwd=d,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,timeout=40)
    lines=r.stdout.decode(errors="replace").splitlines()
    replies=[x for x in lines if x.startswith("@@RESULT@@")]
    if r.returncode or len(replies)!=1:
        raise RuntimeError(str(lines[-12:])[:1200])
    res=json.loads(replies[0][10:])
    w=res["witness"]
    if w["uid"]!=1000 or w["env"] or set(w["net"])-{"lo"} or set(w["mounts"])-{"rootfs","tmpfs","devtmpfs","sysfs","proc","ramfs"}:
        raise ValueError(w)
    return res


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    build(root/"base.cpio")
    print(boot(root,{"hi":"hello"},"print(open('hi').read())"))
