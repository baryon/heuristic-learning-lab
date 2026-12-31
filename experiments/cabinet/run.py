"""T9 online execution, independent branches and locked test design."""
import argparse
import csv
import io
import json
import secrets
import select
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import world

REC = ROOT / "record"
PROGRAMS = ROOT / "programs"
DEV = ROOT.parents[1] / "runs/cabinet"
RUNTIME = ROOT.parents[1] / ".agents/skills/learn-observable-task/scripts/worker.py"
ROLES = ("B", "C")
TAGS = ("Fixed", "Bank", "B1", "B2", "C1", "C2")
MODES = ("auto", "none", "fixed", "yoked", "random")
BLOCKS = 128
FIELDS = ("i", "mode", "guesses", "asks", "offers", "actual", "alarms", "status")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def hashes(paths):
    return {str(p.relative_to(ROOT.parents[1])):digest(p) for p in paths}


def verify(file):
    obj = load(file)
    for k, h in obj["files"].items():
        check(digest(ROOT.parents[1] / k) == h, k)
    return obj


def write(p, body):
    p.parent.mkdir(exist_ok=True, parents=True)
    with p.open("xb") as out:
        out.write(body)


def load(p):
    return json.loads(p.read_bytes())


def dump(p, obj):
    write(p, (json.dumps(obj, ensure_ascii=False, indent=2)+"\n").encode())


def table(rows, fields=None):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields or list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def draw(n, forbidden=()):
    used = set(forbidden)
    result = []
    while len(result) < n:
        s = secrets.randbits(96)
        if s not in used:
            used.add(s)
            result.append(s)
    return result


def modes(tag):
    return MODES if tag.endswith("2") else MODES[:1]


def source(tag):
    return PROGRAMS / f"{tag}.py" if tag[0] in ROLES and len(tag) == 2 else ROOT / "reference.py"


class Runner:
    def __init__(self, tag):
        self.tag = tag
        self.child = None

    def close(self):
        if self.child:
            p = self.child
            p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()
            self.child = None

    def receive(self, n):
        p = self.child
        if not select.select([p.stdout], [], [], 3)[0]:
            raise TimeoutError()
        row = p.stdout.read(n)
        check(len(row) == n, "worker ended")
        return row

    def reset(self):
        if self.child is None:
            cls = self.tag if self.tag in ("Fixed", "Bank") else "Policy"
            self.child = subprocess.Popen(
                [sys.executable, "-ISB", str(ROOT/"channel.py"), str(source(self.tag)), cls],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
            p = self.child
            check(select.select([p.stdout], [], [], 5)[0] and
                  p.stdout.readline() in (b"seccomp\n", b"audit\n"), "start")
        self.child.stdin.write(b"!")

    def run(self, seq, mode, schedule=()):
        order = world.START
        guesses = asks = offers = actual = alarms = ""
        status = "ok"
        left = world.LIMIT
        try:
            self.reset()
            for t, (x, seen, random_tool, rule) in enumerate(seq, 1):
                self.child.stdin.write(bytes((int(x), t, left)))
                g, ask, z = self.receive(3)
                use = ask if mode == "auto" else t in schedule
                if use:
                    check(left > 0, "budget")
                    left -= 1
                tool = (random_tool if mode == "random" else str(z)) if use else x
                y = order.index(tool)
                self.child.stdin.write(bytes((int(tool) if use else 5, y if use or seen else 5)))
                alarm, = self.receive(1)
                order = world.put(order, tool, rule)
                guesses += str(g)
                asks += str(ask)
                offers += str(z)
                actual += tool if use else "-"
                alarms += str(alarm)
        except (OSError, TimeoutError, ValueError) as exc:
            status = type(exc).__name__
            self.close()
        return dict(guesses=guesses, asks=asks, offers=offers, actual=actual,
                    alarms=alarms, status=status)


def schedule(row):
    return [i for i, z in enumerate(row["actual"], 1) if z != "-"]


def batch(tag, kind, seeds, offset):
    worker = Runner(tag)
    rows = []
    try:
        for i in range(0, len(seeds), 2):
            plans = []
            for mode in modes(tag):
                for side in (0, 1):
                    j = i+side
                    times = (plans[1-side] if mode == "yoked" else plans[side] if mode == "random"
                             else (18, 36, 54) if mode == "fixed" else ())
                    row = worker.run(world.flow(seeds[j], kind), mode, times)
                    if mode == "auto":
                        plans.append(schedule(row))
                    rows.append(dict(i=j+offset, mode=mode, **row))
        return rows
    finally:
        worker.close()


def exact(tag):
    worker = Runner(tag)
    rows = []
    try:
        for chars in product(world.START, repeat=5):
            text = "".join(chars)
            row = worker.run([(x, False, "0", "F") for x in chars], "none")
            rows.append(dict(tape=text, guesses=row["guesses"], status=row["status"]))
        return table(rows)
    finally:
        worker.close()


def samples():
    start = verify(REC / "lock.json")
    dev = load(REC / "pilot.json")
    test = load(REC / "test.json")
    stages = [verify(REC / f"stage{i}.json") for i in range(1, 5)]
    timeline = [start, *stages[:2], dev, *stages[2:], test]
    times = [obj["time"] for obj in timeline]
    check(times == sorted(set(times)), "timeline")
    seeds = test["items"]
    check(len(seeds) == BLOCKS*2 and len(set(dev["items"]+seeds)) == 12+len(seeds), "sampling")
    check(sorted(dev["kinds"]) == sorted(["stable"]*4+["hot"]*3+["swap"]*5), "pilot")
    return seeds


def collect(jobs, create):
    seeds = samples()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        initial = {tag:pool.submit(exact, tag) for tag in TAGS[2:]}
        tasks = {(tag, k):[] for tag in TAGS for k in world.KINDS}
        for i in range(0, len(seeds), 16):
            for (tag, kind), queue in tasks.items():
                queue.append(pool.submit(batch, tag, kind, seeds[i:i+16], i))
        for tag, future in initial.items():
            data = future.result()
            path = REC / f"{tag}-initial.csv"
            if create:
                write(path, data)
            check(path.read_bytes() == data, path)
        for (tag, k), queue in tasks.items():
            rows = [r for future in queue for r in future.result()]
            data = table(rows, FIELDS)
            path = REC / f"{tag}-{k}.csv"
            if create:
                write(path, data)
            check(path.read_bytes() == data, path)
            print(tag, k, len(rows), sum(r["status"] != "ok" for r in rows), "errors", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("collect", "rerun"), default="rerun", nargs="?")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    collect(args.jobs, args.mode == "collect")
