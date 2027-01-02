"""Inserted into the frozen dispatcher after it has read the trusted driver file."""
import ctypes as ct
import json
import os
import platform
import socket
import sys


def close_access():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise RuntimeError("expected Linux x86-64")
    libc = ct.CDLL(None, use_errno=True)
    so = ct.CDLL("libseccomp.so.2")
    abi = libc.syscall(444, 0, 0, 1)
    if abi < 3:
        raise RuntimeError("Landlock ABI 3 or newer required")
    mask = ct.c_uint64((1 << 15) - 1)
    fd = libc.syscall(444, ct.byref(mask), ct.sizeof(mask), 0)
    if fd < 0 or libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0):
        raise OSError(ct.get_errno(), "Landlock")
    os.close(fd)
    denied = ("socket socketpair connect bind listen accept accept4 sendto sendmsg "
              "io_uring_setup ptrace process_vm_readv process_vm_writev pidfd_getfd "
              "execve execveat").split()
    so.seccomp_init.restype = ct.c_void_p
    ctx = ct.c_void_p(so.seccomp_init(0x7fff0000))
    for name in denied:
        nr = so.seccomp_syscall_resolve_name(name.encode())
        if nr < 0 or so.seccomp_rule_add(ctx, 0x50001, nr, 0):
            raise RuntimeError(name)
    if so.seccomp_load(ctx):
        raise RuntimeError("seccomp")
    os.environ.clear()
    probes = []
    for action in (lambda: open("driver.py", "rb"), lambda: socket.socket()):
        try:
            action()
        except PermissionError as e:
            probes.append(e.errno)
    if probes != [13, 1]:
        raise RuntimeError("guard failure")
    print(json.dumps(dict(abi=abi, denied=probes, env=len(os.environ))), file=sys.stderr, flush=True)
