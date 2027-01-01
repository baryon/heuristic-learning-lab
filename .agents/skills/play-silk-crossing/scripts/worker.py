"""One trusted Python policy per episode. stdin contains only fixed-size RGB frames."""
import collections
import ctypes
import functools
import itertools
import json
import math
import sys
from pathlib import Path


def restrict():
    """Allow only basic computation and already-open descriptors on Linux."""
    if sys.platform != "linux":
        return "audit"
    try:
        lib = ctypes.CDLL("libseccomp.so.2")
    except OSError:
        return "audit"
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0x00050001))  # SCMP_ACT_ERRNO(EPERM)
    if not ctx:
        raise RuntimeError("seccomp init")
    for name in ("read write close fstat lseek brk mmap mremap munmap mprotect madvise "
                 "futex clock_gettime getpid gettid rt_sigaction rt_sigprocmask "
                 "rt_sigreturn sigaltstack exit exit_group").split():
        nr = lib.seccomp_syscall_resolve_name(name.encode())
        if nr >= 0 and lib.seccomp_rule_add(ctx, 0x7fff0000, nr, 0):
            raise RuntimeError("seccomp rule")
    if lib.seccomp_load(ctx):
        raise RuntimeError("seccomp load")
    return "seccomp"


def audit(event, args):
    if event == "open" or event.startswith(("socket.", "subprocess.", "ctypes.", "os.")):
        raise PermissionError(event)


def main():
    code = compile(Path(sys.argv[1]).read_bytes(), "<policy>", "exec")
    size = int(sys.argv[2])
    mode = restrict()
    sys.addaudithook(audit)
    namespace = {"__name__": "policy"}
    exec(code, namespace)
    print(mode, flush=True)
    while frame := sys.stdin.buffer.read(size):
        if len(frame) != size:
            raise ValueError("short RGB frame")
        action, why = namespace["decide"](frame)
        print(json.dumps([action, why], allow_nan=False), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error": type(error).__name__}), flush=True)
        sys.exit(1)
