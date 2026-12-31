"""T3 coordinator. Use a clean checkout of the study to rerun existing programs."""
import argparse
import base64
import csv
import os
import secrets
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / ".agents/skills/learn-observable-task/scripts"))
from lab import core_hashes, read_rows, require
from run import dump, episode, load, load_task, sha

REC = HERE / "record"
OUT = HERE / "results"
SRC = HERE / "policies"
PAIRS = range(1, 7)
PROBS = [.60, .45, .75, 1/3, .90]
SIZES = {"cal": 60, **{f"train{i}": 60 for i in PAIRS}, "test": 300, "stress": 100}
TASK = None


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def task():
    global TASK
    if TASK is None:
        TASK = load_task(HERE / "task")
        require(TASK.gym.__version__ == "1.2.3" and TASK.np.__version__ == "2.4.1",
                "install pinned dependencies")
    return TASK


def inputs():
    paths = ["task/task.json", "task/judge.py", "protocol.md", "requirements.txt",
             "record/assignment.json", "record/initial.md", "record/revise.md"]
    require(core_hashes() == load(ROOT / "experiments/transfer/generator-lock.json")["core"],
            "T1 snapshot differs")
    return {"files": {f: sha(HERE / f) for f in paths}, "core": core_hashes(),
            "initial": {f"A{i}": sha(SRC / f"A{i}.py") for i in PAIRS}}


def draw(group):
    dest = REC / f"{group}.json"
    if dest.exists():
        return
    if group in ("test", "stress"):
        require((REC / "freeze.json").exists(), "freeze before drawing")
    taken, layouts = set(), set()
    for name in SIZES:
        path = REC / (name + ".json")
        if path.exists():
            for seed, identity in load(path)["items"]:
                taken.update((seed >> 63, seed % 2**63))
                layouts.add(identity)
    items = []
    while len(items) < SIZES[group]:
        m, t = secrets.randbits(63), secrets.randbits(63)
        seed = (m << 63) | t
        _, identity = task().layout(seed, group == "stress")
        if t != m and not {t, m} & taken and identity not in layouts:
            items.append([seed, identity])
            taken.update((m, t))
            layouts.add(identity)
    dump(dest, {"time": now(), "items": items})


def play(job):
    name, seed, case, stress, p = job
    trace = []
    row, _ = episode(task(), SRC / (name + ".py"), seed, (stress, p), trace)
    moves = []
    for frame, action, _ in trace:
        if frame is not None and type(action) is int and action in range(4):
            pos = base64.b64decode(frame)[::3].index(80)
            moves.append(f"{pos:02d}{action}")
    row["moves"] = "".join(moves)
    require(row["case"] == case, "unexpected map")
    return row


def evaluate(pool, group, versions, p, check=False, prefix=None):
    items = load(REC / f"{group}.json")["items"]
    jobs = []
    paths = {}
    hashes = {}
    for v in versions:
        f = OUT / f"{prefix or group}.{v}.csv"
        hashes[v] = sha(SRC / f"{v}.py")
        if check or not f.exists():
            jobs.extend((v, s, c, group == "stress", p) for s, c in items)
            paths[v] = f
    results = iter(pool.map(play, jobs, chunksize=2))
    for v, f in paths.items():
        rows = [next(results) for _ in items]
        require(hashes[v] == sha(SRC / f"{v}.py"), "policy changed")
        if group not in ("test", "stress"):
            for row in rows:
                row.pop("moves")
        if check:
            saved = read_rows(f)
            for a, b in zip(rows, saved, strict=True):
                a["mode"] = b["mode"]
            require(saved == rows, f"rerun mismatch {f}")
        else:
            tmp = f.with_suffix(".part")
            with tmp.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            dump(f.with_suffix(".json"), {"policy": hashes[v], "p": p, "finished": now()})
            tmp.replace(f)
        print(f.stem, sum(r["score"] for r in rows), "/", len(rows), flush=True)
    return {v: read_rows(OUT / f"{prefix or group}.{v}.csv") for v in versions}


def calibration(pool, check):
    counts = []
    for idx, p in enumerate(PROBS):
        data = evaluate(pool, "cal", [f"A{i}" for i in PAIRS], p, check, f"cal{idx}")
        wins = sum(r["score"] for rows in data.values() for r in rows)
        counts.append(wins)
        if 108 <= wins <= 252:
            break
    index = min(range(len(counts)), key=lambda j: abs(counts[j] - 180))
    choice = {"wins": counts, "n": 360, "p": PROBS[index]}
    path = REC / "calibration.json"
    if check or path.exists():
        require(load(path) == choice, "calibration mismatch")
    else:
        dump(path, choice)
    return choice["p"]


def failure_notes(v, rows, p, check=False):
    losses = [(idx, r) for idx, r in enumerate(rows) if r["status"] in ("hole", "expired")][:8]
    lines = ["本轮按开局顺序取真实败局，最多八条。地图用 S 起点、F 冰、H 洞、G 终点。"
             "路径为起始格编号，随后各项为意图方向和实际到达格编号。格号为 8×行+列。"
             "L、D、R、U 为左、下、右、上。hole 表示落洞，expired 表示耗尽步数。"]
    for idx, row in losses:
        trace = []
        replay, _ = episode(task(), SRC / f"{v}.py", row["seed"], (False, p), trace)
        require(replay["trace"] == row["trace"], "feedback replay differs")
        game = task().make(row["seed"], (False, p))
        path = [str(game.pos)]
        for frame, act, _ in trace:
            require(game.image() == base64.b64decode(frame), "feedback state differs")
            game.step(act)
            path.append("LDRU"[act] + str(game.pos))
        require(game.status == row["status"], "wrong failure")
        lines.extend([f"训练索引 {idx}，{game.status}", *game.grid, " ".join(path)])
    if not losses:
        lines.append("没有可用败局。")
    dest = REC / f"examples-{v}.txt"
    data = "\n".join(lines) + "\n"
    if check or dest.exists():
        require(dest.read_text(encoding="utf-8") == data, "feedback changed")
    else:
        dest.write_text(data, encoding="utf-8")


def versions(i):
    return [f"A{i}"] + [f"{arm}{i}_{j}" for arm in "BC" for j in (1, 2)]


def snapshots():
    return {f.stem: sha(f) for f in sorted(SRC.glob("*.py"))}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("start", "examples", "freeze", "test", "rerun"))
    cli.add_argument("names", nargs="*")
    cli.add_argument("--jobs", type=int, default=12)
    a = cli.parse_args()
    plan = REC / "plan.json"
    lock = REC / "freeze.json"
    if a.stage == "start" and not plan.exists():
        dump(plan, {"created": now(), "inputs": inputs(), "python": sys.version.split()[0]})
    require(load(plan)["inputs"] == inputs(), "initial contract changed")
    if a.stage == "freeze":
        require(not lock.exists(), "already frozen")
        require(set(snapshots()) == {v for i in PAIRS for v in versions(i)}, "missing submission")
        for src in SRC.glob("*.py"):
            compile(src.read_bytes(), str(src), "exec")
            require(src.stat().st_size <= 4096, "oversize file")
        dump(lock, {"time": now(), "versions": snapshots()})
        return
    check = a.stage == "rerun"
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        if a.stage == "start":
            require(not lock.exists(), "already frozen")
            draw("cal")
            p = calibration(pool, False)
            for i in PAIRS:
                group, name = f"train{i}", f"A{i}"
                draw(group)
                rows = evaluate(pool, group, [name], p)[name]
                failure_notes(name, rows, p)
            return
        p = load(REC / "calibration.json")["p"]
        if a.stage == "examples":
            require(not lock.exists(), "already frozen")
            for v in a.names:
                require(v in {f"C{i}_1" for i in PAIRS}, "forbidden feedback")
                rows = evaluate(pool, f"train{v[1]}", [v], p)[v]
                failure_notes(v, rows, p)
            return
        require(load(lock)["versions"] == snapshots(), "policies changed")
        if check:
            calibration(pool, True)
        for i in PAIRS:
            rows = evaluate(pool, f"train{i}", versions(i), p, check)
            for v in (f"A{i}", f"C{i}_1"):
                failure_notes(v, rows[v], p, True)
        for group in ("test", "stress"):
            if not check:
                draw(group)
            evaluate(pool, group, [v for v in snapshots() if not v.endswith("_1")], p, check)


if __name__ == "__main__":
    main()
