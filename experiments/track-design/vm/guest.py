"""Guest init helper. Only ordinary UTF-8 desk files cross a reset."""
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback
import io
import platform


def main():
    os.environ.clear()
    os.chdir("/work")
    os.setgroups([])
    os.setgid(1000)
    os.setuid(1000)
    resource.setrlimit(resource.RLIMIT_AS,(112<<20,112<<20))
    resource.setrlimit(resource.RLIMIT_FSIZE,(512<<10,512<<10))
    resource.setrlimit(resource.RLIMIT_NPROC,(2,2))
    signal.alarm(22)
    request=json.load(open("/request"))
    for name,body in request["files"].items():
        Path(name).write_text(body)
    witness=dict(uid=os.getuid(), env=len(os.environ), net=sorted(os.listdir("/sys/class/net")),
                 block=sorted(os.listdir("/sys/block")), kernel=platform.release(),
                 mounts=sorted(set(x.split()[2] for x in open("/proc/mounts"))))
    sys.path.insert(0,".")
    log=io.StringIO()
    sys.stderr=sys.stdout=log
    try:
        exec(compile(request["code"],"<desk>","exec"),{"__name__":"__main__"})
    except BaseException:
        traceback.print_exc()
    sys.stdout=sys.__stdout__
    files={}
    for p in sorted(Path(".").iterdir()):
        if p.is_file() and not p.is_symlink() and p.stat().st_size<=131072:
            files[p.name]=p.read_text()
    print("@@RESULT@@"+json.dumps(dict(witness=witness,log=log.getvalue()[:14000],files=files),
                                   separators=(",",":"),ensure_ascii=True),flush=True)


main()
