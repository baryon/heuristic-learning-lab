"""Linux x86-64 clean-room launcher. Refuse to execute if either guard fails."""
import ctypes as ct
import errno
import json
import os
from pathlib import Path
import platform
import socket
import sys

libc = ct.CDLL(None,use_errno=True)


def syscall(n,*args):
    rc = libc.syscall(n,*args)
    if rc<0:
        raise OSError(ct.get_errno(),os.strerror(ct.get_errno()))
    return rc


def restrict_files():
    if platform.machine()!="x86_64" or sys.platform!="linux":
        raise RuntimeError("need Linux x86-64")
    abi = syscall(444,0,0,1)
    if abi<3:
        raise RuntimeError("need Landlock ABI 3")
    mask = ct.c_uint64((1<<15)-1)
    fd = syscall(444,ct.byref(mask),ct.sizeof(mask),0)

    class Beneath(ct.Structure):
        _layout_ = "ms"
        _pack_ = 1
        _fields_ = [("access",ct.c_uint64),("fd",ct.c_int)]

    paths = {}
    for p,access in ((Path.cwd(),mask.value & ~1),(Path(sys.executable).resolve(),5),
                     (Path("/dev/null"),6),(Path("/etc/ld.so.cache"),4),(Path("/usr/lib/x86_64-linux-gnu"),13),
                     (Path("/usr/lib64"),13),(Path("/usr/lib/python%d.%d"%sys.version_info[:2]),12)):
        if not p.exists():
            continue
        sub = os.open(p,os.O_PATH|os.O_CLOEXEC)
        try:
            rule = Beneath(access,sub)
            syscall(445,fd,1,ct.byref(rule),0)
        finally:
            os.close(sub)
        paths["." if p==Path.cwd() else str(p)] = access
    if libc.prctl(38,1,0,0,0):
        raise OSError("no_new_privs")
    syscall(446,fd,0)
    os.close(fd)
    return dict(landlock=abi,allowed=paths)


def restrict_net():
    so = ct.CDLL("libseccomp.so.2")
    so.seccomp_init.restype = ct.c_void_p
    ctx = ct.c_void_p(so.seccomp_init(0x7fff0000))
    if not ctx:
        raise RuntimeError("seccomp unavailable")
    # The unmodified runner requires a private socketpair for stdin/stdout.
    denied = "socket connect bind listen accept accept4 sendmmsg recvmmsg io_uring_setup ptrace process_vm_readv process_vm_writev pidfd_getfd".split()
    for name in denied:
        nr = so.seccomp_syscall_resolve_name(name.encode())
        if nr<0 or so.seccomp_rule_add(ctx,0x50000|errno.EPERM,nr,0):
            raise RuntimeError(name)
    if so.seccomp_load(ctx):
        raise RuntimeError("load")
    return denied


def check_denial(fn):
    try:
        fn()
    except PermissionError as exc:
        return exc.errno
    raise RuntimeError("operation was not blocked")


if __name__=="__main__":
    import time,resource,signal,hashlib,io
    root=Path(__file__).resolve().parent
    area=root/"desk"
    request=sys.stdin.buffer.read(65537)
    if len(request)>65536: raise SystemExit("input length")
    log=root/"calls"
    log.mkdir(exist_ok=True)
    n=len(list(log.glob("*.py")))
    name=log/f"{n:02}"
    data=json.loads((root/"limits").read_text())
    if n>=data["calls"] or (log/"00.py").exists() and time.time()-(log/"00.py").stat().st_mtime>data["seconds"]:
        raise SystemExit("budget spent")
    name.with_suffix(".py").write_bytes(request)
    logstream=open(name.with_suffix(".txt"),"w")
    os.chdir(area)
    os.environ.clear()
    resource.setrlimit(resource.RLIMIT_AS,(384<<20,384<<20))
    resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608))
    signal.alarm(45)
    status=restrict_files()
    status["seccomp"]=restrict_net()
    status["blocked"]=[check_denial(lambda:socket.socket()),check_denial(lambda:root.joinpath("limits").read_bytes())]
    print(json.dumps(status),file=logstream,flush=True)
    if not request.strip(): request=b'print(open("brief").read())'
    class Output:
        def __init__(self): self.n=0
        def write(self,s):
            buf=s[:max(0,data["output"]-self.n)]
            self.n+=len(buf)
            logstream.write(buf)
            return len(s)
        def flush(self): logstream.flush()
    sys.stdout=sys.stderr=Output()
    try:
        exec(compile(request,"<input>","exec"),{"__name__":"__main__"})
    except BaseException as e:
        print(type(e).__name__,str(e)[:300])
    sys.stdout.flush()
    sys.stdout,sys.stderr=sys.__stdout__,sys.__stderr__
    logstream.close()
