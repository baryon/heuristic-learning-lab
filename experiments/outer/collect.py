"""Record a developer handoff before responding. Only needed during development."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (REC, PROG, PUBLIC, WORK, LABS, answer, check, check_start,
                    digest, dump, get_cohort, load, manifest, now, write)


def collect(role, stage):
    check_start()
    work = WORK / LABS[role]
    for p in PUBLIC.iterdir():
        check(digest(p) == digest(work / p.name), p.name)
    n = (stage + 1)//2
    for i in range(1, stage):
        prev = load(REC / f"{role}-stage{i}.json")
        for src, h in prev["files"].items():
            check(digest(work / src.split("-",1)[1]) == h, src)
    inputs = {}
    for j in range(1, stage):
        name = ("answer" + str((j+1)//2) + ".csv") if j%2 else "pilot.csv"
        check(digest(work / name)==digest(REC / f"{role}-{name}"), "changed feedback")
        inputs[name] = digest(work / name)
    if stage%2:
        name = f"plan{n}.json"
        output = REC / f"{role}-{name}"
        plan = load(work / name)
        pilot = get_cohort("pilot") if n == 2 else {}
        payload = answer(plan,n,pilot)
        paths = {work / name: output}
    else:
        names = (f"review{n}.md", f"v{n}.py")
        source = work / names[1]
        compile(source.read_bytes(), "<submission>", "exec")
        check(source.stat().st_size <= 8192, "size")
        paths = {work / name: (REC if name.endswith(".md") else PROG) / f"{role}-{name}" for name in names}
    for p, out in paths.items():
        write(out, p.read_bytes())
    rec = dict(time=now(), files=manifest(paths.values()), inputs=inputs,
               modified_ns={p.name:p.stat().st_mtime_ns for p in paths})
    dump(REC / f"{role}-stage{stage}.json", rec)
    if stage%2:
        result = REC / f"{role}-answer{n}.csv"
        write(result, payload)
        write(work / f"answer{n}.csv", payload)
    print(role, stage, rec["time"])


if __name__=="__main__":
    for role in sys.argv[2:]:
        collect(role,int(sys.argv[1]))
