"""T4 campaign execution. Default rerun compares bytes, never overwrites results."""
import argparse
import secrets
import select
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ROOT, PROG, REC, WORK, LABS, check, check_start, csv_bytes, digest,
                    dump, get_cohort, load, manifest, now, world, write)

SOURCES = {"Fixed":ROOT/"private/reference.py","Select":ROOT/"private/reference.py",
           **{f"{r}{j}": PROG/f"{r}-v{j}.py" for r in LABS for j in (1,2)}}
HEADER = ("stream","actions","alarms","status")
LOG = ("stream","t","a","b","c","d","action","y","alarm")
PILOT = ["B1","C1"]


def receive(worker):
    if not select.select([worker.stdout], [], [], 2)[0]:
        raise TimeoutError
    row = worker.stdout.readline()
    check(row in (b"0\n",b"1\n",b"2\n",b"3\n"), "invalid response")
    return int(row)


class Channel:
    def __init__(self, tag):
        self.tag, self.process = tag, None

    def close(self):
        if self.process:
            self.process.kill()
            self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def play(self, inputs):
        moves, flags, state = "", "", "ok"
        try:
            if self.process is None:
                name = self.tag if self.tag in ("Fixed","Select") else "Policy"
                self.process = subprocess.Popen(
                    [sys.executable, "-ISB", str(ROOT/"channel.py"), str(SOURCES[self.tag]),name],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
                check(select.select([self.process.stdout], [], [], 5)[0] and
                      self.process.stdout.readline() in (b"seccomp\n",b"audit\n"), "worker failed")
            p = self.process
            p.stdin.write(b"!")
            for x,y,_ in inputs:
                p.stdin.write(bytes(48+v for v in x))
                moves += str(receive(p))
                p.stdin.write(bytes([48+y]))
                flags += str(receive(p))
        except (ValueError, TimeoutError, OSError) as error:
            state = type(error).__name__
            self.close()
        return moves, flags, state


def play(tag, stage):
    pipe = Channel(tag)
    records = []
    if stage == "grid":
        for x in world.GRID:
            records.append(("".join(map(str,x)),*pipe.play([(x,world.truth(x),0)])))
    else:
        for stream, (_,kind,seed,first) in get_cohort(stage).items():
            records.append((stream,*pipe.play(world.samples(kind,seed,first))))
    pipe.close()
    return records


def pilot_log(records):
    rows = []
    for (stream, data), (s, moves, flags, _) in zip(get_cohort("pilot").items(),records,strict=True):
        check(s==stream,"wrong stream")
        for i, ((x,y,_), action, alarm) in enumerate(zip(world.samples(*data[1:]),moves,flags),1):
            rows.append((stream,i,*x,action,y,alarm))
    return csv_bytes(LOG,rows)


def lock(stage, tags, create):
    path = REC/f"{stage}.json"
    hashes = manifest({SOURCES[t] for t in tags})
    if create:
        for t in tags:
            if t[0] in LABS:
                entry = load(REC/f"{t[0]}-stage{2*int(t[1])}.json")
                check(all(digest(ROOT/p)==h for p,h in entry["files"].items()), t)
        freeze = now()
        seed = secrets.randbits(128)
        dump(path, dict(freeze=freeze, files=hashes, seed=seed, draw=now()))
    check(load(path)["files"] == hashes,"policy lock mismatch")


def evaluate(stage, create=False):
    tags = PILOT if stage=="pilot" else list(SOURCES)
    if stage != "grid":
        lock(stage,tags,create)
    with ThreadPoolExecutor(max_workers=len(tags)) as pool:
        results = {t:pool.submit(play,t,stage) for t in tags}
        for tag, future in results.items():
            records = future.result()
            failed = sum(row[-1]!="ok" for row in records)
            print(stage,tag,len(records),"streams",failed,"errors",flush=True)
            payload = csv_bytes(HEADER,records)
            target = REC/f"{stage}-{tag}.csv"
            if create:
                write(target,payload)
            check(payload==target.read_bytes(), str(target))
            if stage == "pilot":
                data = pilot_log(records)
                dest = REC/f"{tag[0]}-pilot.csv"
                if create:
                    write(dest,data)
                    write(WORK/LABS[tag[0]]/"pilot.csv",data)
                check(data == dest.read_bytes(), "pilot differs")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=["pilot","test","rerun"],nargs="?",default="rerun")
    args = cli.parse_args()
    check_start()
    if args.stage!="test":
        evaluate("pilot", args.stage=="pilot")
    if args.stage!="pilot":
        evaluate("test", args.stage=="test")
        evaluate("grid", args.stage=="test")
