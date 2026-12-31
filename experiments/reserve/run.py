"""T8. Apply an external schedule between decide() and the T5 worker."""
import argparse
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REC = ROOT / "record"
T7 = ROOT.parent / "relapse"
sys.path.insert(0, str(T7))
import campaign as t7
from campaign import check, digest, dump, load, now, write

SIZE = 512
KINDS = ("recover", "relapse")
ROLES = ("B", "C")
MODES = ("auto", "hold", "neutral", "check")
ACTIONS = [r + "1-" + m for r in ROLES for m in MODES] + ["B0-auto", "C0-auto"]
PREVIOUS = [T7 / "record" / f"{k}.json" for k in ("dev", "test")]


def overlay(mode):
    """Append an adapter. The submitted methods and inputs remain unchanged."""
    check(mode in MODES, "unknown schedule")
    if mode == "auto":
        return ""
    return f"""

class Policy(Policy):
    def decide(self, x, t, left):
        move, ask, z = super().decide(x, t, left)
        if t < 64 and left == 1:
            ask = False
        if t == 64 and {mode!r} != "hold":
            ask = True
            z = (2, 0, 1, 1) if {mode!r} == "check" else (0, 0, 0, 0)
        return move, ask, z
"""


def lock():
    files = [ROOT / "protocol.md", Path(__file__).resolve(), T7 / "campaign.py",
             T7 / "score.py", T7 / "record/lock.json", T7 / "record/freeze.json",
             *PREVIOUS, *t7.OLD, *[t7.source(k) for k in t7.TAGS]]
    dump(REC / "lock.json", dict(time=now(), files=t7.hashes(files)))
    old = [v for path in PREVIOUS for v in load(path)["items"]]
    items = t7.draw(SIZE, old)
    dump(REC / "seeds.json", dict(time=now(), items=items))


def samples():
    t7.samples()
    info = load(REC / "lock.json")
    for k, h in info["files"].items():
        check(digest(ROOT.parents[1] / k) == h, k)
    data = load(REC / "seeds.json")
    check(info["time"] < data["time"], "ordering")
    seeds = data["items"]
    check(len(seeds) == len(set(seeds)) == SIZE, "sample")
    for p in PREVIOUS + t7.OLD:
        check(set(seeds).isdisjoint(load(p)["items"]), "reused sample")
    return seeds


def path(tag, kind):
    return REC / f"{tag}-{kind}.csv"


def run(create, jobs):
    seeds = samples()
    with tempfile.TemporaryDirectory() as folder:
        programs = {}
        for tag in ACTIONS:
            name, mode = tag.split("-")
            src = t7.source(name)
            if mode == "auto":
                programs[tag] = src
            else:
                programs[tag] = Path(folder) / f"{tag}.py"
                write(programs[tag], src.read_bytes() + overlay(mode).encode())
        # Every worker executes a fresh Policy for each 96-step stream.
        old_source = t7.lab.source
        t7.lab.source = programs.__getitem__
        try:
            with ThreadPoolExecutor(max_workers=jobs) as pool:
                tasks = {(tag, k): [] for tag in ACTIONS for k in KINDS}
                for start in range(0, SIZE, 16):
                    for (tag, k), queue in tasks.items():
                        group = [(i, seeds[i], k) for i in range(start, start + 16)]
                        queue.append(pool.submit(t7.run_chunk, tag, group))
                for (tag, k), queue in tasks.items():
                    rows = [row for future in queue for row in future.result()]
                    body = t7.serialize(t7.COLUMNS, rows)
                    target = path(tag, k)
                    if create:
                        write(target, body)
                    check(target.read_bytes() == body, target)
                    errors = sum(row["status"] != "ok" for row in rows)
                    print(tag, k, len(rows), errors, "errors", flush=True)
        finally:
            t7.lab.source = old_source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["collect", "rerun"], default="rerun", nargs="?")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    if args.stage == "collect":
        REC.mkdir(exist_ok=True)
        lock()
    run(args.stage == "collect", args.jobs)
