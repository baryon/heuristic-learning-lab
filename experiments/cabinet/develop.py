"""Freeze submissions before disclosing the material for the next stage."""
import argparse
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import (DEV, ROOT, REC, PROGRAMS, RUNTIME, ROLES, BLOCKS, Runner, world, check,
                 digest, draw, dump, hashes, load, now, table, verify, write)


def start():
    public = [ROOT/"brief.md", ROOT/"history.csv"]
    write(public[1], table(list(world.history())))
    files = public+[ROOT/"protocol.md", RUNTIME]+[ROOT/(name+".py") for name in
                                               ("reference", "world", "channel", "run", "develop")]
    dump(REC/"lock.json", dict(time=now(), files=hashes(files)))
    for role in ROLES:
        for p in public:
            write(DEV/role/p.name, p.read_bytes())


def answer(plan, phase, dev):
    for k in ("given", "derived", "hypothesis", "rival", "design", "reject"):
        check(isinstance(plan[k], str) and plan[k].strip(), k)
    qs = plan["queries"]
    check(isinstance(qs, list) and (phase == 2 or qs) and len(qs) <= 4, "queries")
    if phase == 2:
        lines = plan["suspect"]
        check(isinstance(lines, list) and len(set(lines)) == len(lines) and
              all(type(x) is int and 1 <= x <= 12 for x in lines), "suspect")
    rows, used = [], set()
    for q in qs:
        line = q["line"] if phase == 2 else 0
        check(phase == 1 or (type(line) is int and 1 <= line <= 12), "line")
        text = q["tape"]
        for k in ("tape", "h", "r"):
            s = q[k]
            check(isinstance(s, str) and s and len(s) == len(text) and set(s) <= set(world.START), k)
        check((line, text) not in used, "duplicate")
        used.add((line, text))
        rule = "S" if line and dev["kinds"][line-1] == "swap" else "F"
        rows.append(dict(line=line, tape=text, slots=world.tape(text, rule)))
    check(sum(len(q["tape"]) for q in qs) <= 16, "budget")
    return table(rows, ("line", "tape", "slots"))


def pilot(role, dev):
    rows = []
    worker = Runner(role+"1")
    try:
        for i, (s, k) in enumerate(zip(dev["items"], dev["kinds"], strict=True), 1):
            seq = list(world.flow(s, k))
            r = worker.run(seq, "auto")
            check(r["status"] == "ok", "pilot failure")
            order = world.START
            for j, (x, seen, _, rule) in enumerate(seq):
                probe = r["actual"][j].replace("-", "")
                tool = probe or x
                rows.append(dict(line=i, t=j+1, x=x, guess=r["guesses"][j], probe=probe,
                                 value=order.index(tool) if probe or seen else "", alarm=r["alarms"][j]))
                order = world.put(order, tool, rule)
        return table(rows)
    finally:
        worker.close()


def deliver(role, name, data):
    write(REC / f"{role}-{name}", data)
    write(DEV / role / name, data)


def stage(step):
    verify(REC/"lock.json")
    for i in range(1, step):
        verify(REC/f"stage{i}.json")
    phase = (step+1)//2
    dev = load(REC/"pilot.json") if step >= 3 else None
    files = [REC/"pilot.json"] if dev else []
    pairs = []
    for role in ROLES:
        folder = DEV / role
        for p in (ROOT/"brief.md", ROOT/"history.csv"):
            check(digest(folder/p.name) == digest(p), p)
        for p in [*REC.glob(role+"-*"), *PROGRAMS.glob(role+"?.py")]:
            name = "v"+p.name[1:] if p.parent == PROGRAMS else p.name[2:]
            check(digest(folder/name) == digest(p), name)
            files.append(p)
        if step % 2:
            name = f"plan{phase}.json"
            answer(load(folder/name), phase, dev)
            pairs.append((folder/name, REC/f"{role}-{name}"))
        else:
            review = f"review{phase}.md"
            py = folder / f"v{phase}.py"
            check(py.stat().st_size <= 10000, "oversize")
            compile(py.read_bytes(), "<submission>", "exec")
            check((folder/review).read_text().strip(), review)
            pairs.extend([(folder/review, REC/f"{role}-{review}"), (py, PROGRAMS/f"{role}{phase}.py")])
    for a, b in pairs:
        write(b, a.read_bytes())
        files.append(b)
    dump(REC/f"stage{step}.json", dict(time=now(), files=hashes(files),
                                     submitted={str(b.relative_to(ROOT)):a.stat().st_mtime_ns
                                                for a,b in pairs}))
    if step % 2:
        for role in ROLES:
            data = answer(load(REC/f"{role}-plan{phase}.json"), phase, dev)
            deliver(role, f"answer{phase}.csv", data)
    elif step == 2:
        kinds = ["stable"]*4 + ["hot"]*3 + ["swap"]*5
        secrets.SystemRandom().shuffle(kinds)
        dev = dict(time=now(), items=draw(12), kinds=kinds)
        dump(REC/"pilot.json", dev)
        for role in ROLES:
            deliver(role, "pilot.csv", pilot(role, dev))
    else:
        dump(REC/"test.json", dict(time=now(), items=draw(2*BLOCKS, dev["items"])))


def audit():
    verify(REC/"lock.json")
    check(table(list(world.history())) == (ROOT/"history.csv").read_bytes(), "history")
    dev = load(REC/"pilot.json")
    for role in ROLES:
        for i in (1, 2):
            data = answer(load(REC/f"{role}-plan{i}.json"), i, dev)
            check(data == (REC/f"{role}-answer{i}.csv").read_bytes(), "answer")
        check(pilot(role, dev) == (REC/f"{role}-pilot.csv").read_bytes(), "pilot")
    print("Development history, answers and pilot actions match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("start", "1", "2", "3", "4", "audit"), default="audit", nargs="?")
    arg = parser.parse_args().step
    if arg == "start":
        start()
    elif arg == "audit":
        audit()
    else:
        stage(int(arg))
