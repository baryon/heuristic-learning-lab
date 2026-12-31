"""Matched development study. The coordinator alone runs this file."""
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

RECORD = HERE / "record"
RESULTS = HERE / "results"
POLICIES = HERE / "policies"
TASK = HERE / "task"
SIZES = {"train": 100, "test": 300, "stress": 100}
JUDGE = None


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def contract():
    require(core_hashes() == load(ROOT / "experiments/transfer/generator-lock.json")["core"],
            "T1 runtime changed")
    files = ("task/task.json", "task/judge.py", "protocol.md", "requirements.txt", "policies/A.py")
    return {"core": core_hashes(), "study": {f: sha(HERE / f) for f in files}}


def judge():
    global JUDGE
    if JUDGE is None:
        JUDGE = load_task(TASK)
        require(JUDGE.gym.__version__ == "1.2.3" and JUDGE.np.__version__ == "2.4.1",
                "install the pinned Gymnasium and NumPy versions")
    return JUDGE


def variant(group):
    return "stress" if group == "stress" else "standard"


def cases(group, draw=False):
    path = RECORD / (group + ".json")
    if not path.exists() and draw:
        require(group == "train" or (RECORD / "freeze.json").exists(), "policies not sealed")
        prior = [item for g in SIZES if (RECORD / (g + ".json")).exists() for item in cases(g)]
        seeds, states = {r[0] for r in prior}, {r[1] for r in prior}
        items = []
        while len(items) < SIZES[group]:
            seed = secrets.randbits(63)
            game = judge().make(seed, variant(group))
            state = game.case_id
            game.env.close()
            if seed not in seeds and state not in states:
                items.append([seed, state])
                seeds.add(seed)
                states.add(state)
        dump(path, {"created": now(), "items": items})
    data = load(path)["items"]
    require(len(data) == SIZES[group], "sample size changed")
    return data


def snapshots():
    return {f.stem: sha(f) for f in sorted(POLICIES.glob("*.py"))}


def run_one(args):
    version, group, seed, case = args
    row, _ = episode(judge(), POLICIES / (version + ".py"), seed, variant(group))
    require(row["case"] == case, "initial observation changed")
    return row


def evaluate(version, group, pool, rerun=False):
    path = RESULTS / f"{group}.{version}.csv"
    source = POLICIES / (version + ".py")
    digest = sha(source)
    if group != "train":
        require(load(RECORD / "freeze.json")["versions"][version] == digest, "changed policy")
    samples = cases(group)
    if rerun or not path.exists():
        jobs = [(version, group, seed, case) for seed, case in samples]
        rows = list(pool.map(run_one, jobs, chunksize=3))
        require(sha(source) == digest, "policy changed during evaluation")
        if rerun:
            saved = read_rows(path)
            for row, original in zip(rows, saved, strict=True):
                row["mode"] = original["mode"]
            require(rows == saved, f"trajectory mismatch in {path}")
        else:
            tmp = path.with_suffix(".part")
            with tmp.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            dump(path.with_suffix(".json"), {"finished": now(), "policy": digest})
            tmp.replace(path)
    saved = read_rows(path)
    require([[r["seed"], r["case"]] for r in saved] == samples, "unpaired cases")
    require(load(path.with_suffix(".json"))["policy"] == digest, "wrong policy")
    return saved


def feedback(version, rows):
    """The only training information given to a feedback developer."""
    worst = max(rows, key=lambda r: 501 - r["score"])
    trace = []
    repeated, _ = episode(judge(), POLICIES / (version + ".py"), worst["seed"], trace=trace)
    require(repeated["trace"] == worst["trace"], "feedback trajectory changed")
    steps = [501 - r["score"] for r in rows]
    lines = [f"训练 {len(rows)} 局，完成 {sum(x<=500 for x in steps)}，"
             f"100 步内完成 {sum(x<=100 for x in steps)}，平均罚步 {sum(steps)/len(steps):.2f}，"
             f"最少 {min(steps)}，最多 {max(steps)}。",
             f"最差局为训练索引 {rows.index(worst)}，状态 {worst['status']}。"
             "以下为动作前公开画面还原的读数，按 1 起算。列为步、cos1、sin1、cos2、sin2、角速度1、角速度2、动作。"]
    for i, (frame, action, _) in enumerate(trace):
        if frame is None or (i >= 10 and i % max(1, len(trace)//32) and i < len(trace) - 8):
            continue
        rgb = base64.b64decode(frame)
        values = []
        for j, scale in enumerate(judge().SCALES):
            x = rgb[j*771:(j+1)*771].index(judge().TICK) // 3
            values.append(f"{(x-128)*scale/128:.3f}")
        lines.append(" ".join([str(i+1), *values, str(action)]))
    out = RECORD / f"feedback-{version}.txt"
    text = "\n".join(lines) + "\n"
    if out.exists():
        require(out.read_text(encoding="utf-8") == text, "feedback mismatch")
    else:
        out.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "feedback", "seal", "test", "rerun"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jobs", type=int, default=8)
    a = parser.parse_args()
    plan = RECORD / "plan.json"
    lock = RECORD / "freeze.json"
    if a.mode == "prepare":
        require(not plan.exists(), "already prepared")
        dump(plan, {"created": now(), "python": sys.version.split()[0], "contract": contract()})
        cases("train", draw=True)
        return
    require(load(plan)["contract"] == contract(), "protocol changed")
    if a.mode == "seal":
        require(not lock.exists(), "already sealed")
        require(a.names and len(set(a.names)) == len(a.names), "specify unique paired runs")
        expected = {"A"} | {f"{arm}{i}_{r}" for i in a.names for arm in "BC" for r in (1, 2)}
        require(set(snapshots()) == expected, "incomplete development pair")
        for name in expected:
            path = POLICIES / f"{name}.py"
            compile(path.read_bytes(), str(path), "exec")
            require(path.stat().st_size <= 4096, "policy too large")
        dump(lock, {"created": now(), "pairs": a.names, "versions": snapshots()})
        return
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        if a.mode == "feedback":
            require(not lock.exists(), "already sealed")
            for name in a.names:
                require(name == "A" or name.startswith("C") and name.endswith("_1"), "blind arm")
                feedback(name, evaluate(name, "train", pool))
            return
        frozen = load(lock)
        require(frozen["versions"] == snapshots(), "source mismatch")
        rerun = a.mode == "rerun"
        for group in SIZES:
            cases(group, draw=not rerun)
            for version in frozen["versions"]:
                if group != "train" and version.endswith("_1"):
                    continue
                rows = evaluate(version, group, pool, rerun)
                print(group, version, len(rows), "checked" if rerun else "done", flush=True)
                if rerun and group == "train" and (version == "A" or
                                                   version.startswith("C") and version.endswith("_1")):
                    feedback(version, rows)


if __name__ == "__main__":
    main()
