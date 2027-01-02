"""Reconstruct the pinned project in a new working tree. No changes to the driver."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REV = "a3221527030f01614720f0ba94da8bd1d80275fc"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pins():
    return {line.split()[1]: line.split()[0] for line in (ROOT/"pinned.sha256").read_text().splitlines()}


def verify(src):
    rev = subprocess.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip()
    if rev != REV:
        raise ValueError(rev)
    for name, digest in pins().items():
        if sha(src/name) != digest:
            raise ValueError(name)


def replace(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(anchor)
    return text.replace(anchor, replacement)


def prepare(src, dest, observe=True):
    verify(src)
    dest.mkdir()
    for name in pins():
        if not name.startswith(("drivers/", "sim/")) and name != "run.py":
            continue
        p = dest/name
        p.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src/name, p)
    if not observe:
        return
    p = dest/"sim/bench.py"
    text = p.read_text()
    # A neutral directory for the child. No suite names, project paths or judge files.
    text = replace(text, "proc = subprocess.Popen(", """import tempfile
import shutil
private = Path(tempfile.mkdtemp())
shutil.copyfile(base / "execute.py", private / "execute.py")
shutil.copyfile(goal / "driver.py", private / "driver.py")
proc = subprocess.Popen(""")
    text = replace(text, 'str(base / "execute.py"), str(goal / "driver.py")',
                   '"execute.py", "driver.py"')
    text = replace(text, "cwd=str(goal)", "cwd=str(private)")
    # Persist observations on the Supervisor side. Each tick is sampled after
    # setting wheel speeds but before advancing physics.
    text = replace(text, "                for j in range(5):", """                with (folder / "rgb.raw").open("ab") as raw:
                    raw.write(img[:, :, ::-1].tobytes())
                with (folder / "ticks.jsonl").open("a") as ticks:
                    print(json.dumps([i, s.getTime(), cam.getSamplingPeriod(),
                                      *[m.getVelocity() for m in motors],
                                      hashlib.sha256(img).hexdigest()]), file=ticks)
                for j in range(5):""")
    p.write_text(text)
    p = dest/"sim/execute.py"
    text = replace(p.read_text(), "    spec.loader.exec_module(module)", """    code = spec.loader.get_code(spec.name)
    import numpy.ma, numpy.linalg
    close_access()
    exec(code, module.__dict__)""")
    p.write_text((ROOT/"guard.py").read_text()+"\n"+text)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
