"""Resume a small, agent-driven study of trusted local RGB tasks."""
import argparse
import csv
import io
import math
import os
import platform
import secrets
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from metrics import describe, paired, ranking
from run import check_package, dump, episode, load, load_task, replay, sha, task_files

RUNTIME = ("run.py", "viewer.html", "worker.py")
CORE = (*RUNTIME, "lab.py", "metrics.py", "../SKILL.md")
DEFAULTS = {"train": 100, "confirm": 30, "validation": 100, "test": 300, "stress": 100}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def core_hashes():
    return {name: sha(HERE / name) for name in CORE}


def keep(path, data):
    if path.exists():
        require(load(path) == data, f"inconsistent archive: {path}")
    else:
        dump(path, data)


def snapshot(folder, version, source):
    target = folder / (version + ".py")
    compile(source.read_bytes(), "<policy>", "exec")
    if target.exists():
        require(sha(target) == sha(source), f"cannot replace {version}")
    else:
        shutil.copyfile(source, target)
    return sha(target)


def prepare(args):
    root = args.study
    require(not root.exists() or not any(root.iterdir()), "study directory must be empty")
    sizes = {key: getattr(args, key) for key in DEFAULTS}
    require(min(sizes.values()) > 0 and 0 <= args.rounds <= 6, "invalid budget")
    info = load(args.task / "task.json")
    require(all(type(info[k]) is int and info[k] > 0 for k in ("width","height","limit")),
            "bad task dimensions")
    versions = root / "versions"
    versions.mkdir(parents=True)
    initial = {v: snapshot(versions, v, getattr(args, v)) for v in ("base", "v0")}
    dump(root / "plan.json", {"created": now(), "task_path": os.path.relpath(args.task, root),
        "task": task_files(args.task), "core": core_hashes(), "versions": initial,
        "rounds": args.rounds, "sizes": sizes, "python": platform.python_version(),
        "ranking": ["wins", "total_score"]})


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for key in ("seed", "steps", "score"):
            row[key] = int(row[key])
    return rows


def archive_hashes(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != "archive.json" and "__pycache__" not in p.parts}


class Study:
    def __init__(self, root, verify=False, rerun=False):
        self.root = root
        self.verify = verify
        self.rerun = rerun
        self.plan = load(root / "plan.json")
        self.task_dir = root / self.plan["task_path"]
        require(core_hashes() == self.plan["core"], "generator changed")
        require(task_files(self.task_dir) == self.plan["task"], "task changed")
        self.versions = self.plan["versions"].copy()
        self.task = None
        self.cases = {}
        self.used = set()
        self.seeds = set()
        for path in sorted(root.glob("cases/*.json")):
            self.register(path.stem, load(path))
        for v, digest in self.versions.items():
            require(sha(self.policy(v)) == digest, f"changed {v}")

    def policy(self, v):
        return self.root / "versions" / (v + ".py")

    def judge(self):
        if self.task is None:
            self.task = load_task(self.task_dir)
        return self.task

    def register(self, split, data):
        size = self.plan["sizes"][split.split("-")[0]]
        require(len(data["pairs"]) == size, "wrong split size")
        for seed, identity in data["pairs"]:
            require(seed not in self.seeds and identity not in self.used, "duplicate case or seed")
            self.seeds.add(seed)
            self.used.add(identity)
        self.cases[split] = data["pairs"]

    def cases_for(self, split):
        if split not in self.cases:
            require(not self.verify, "missing cases")
            task = self.judge()
            size = self.plan["sizes"][split.split("-")[0]]
            pairs, ids, seeds = [], set(), set()
            for _ in range(size * 100):
                seed = secrets.randbits(63)
                if seed in self.seeds or seed in seeds:
                    continue
                game = task.make(seed, "stress" if split == "stress" else "standard")
                if game.case_id in ids or game.case_id in self.used:
                    continue
                ids.add(game.case_id)
                seeds.add(seed)
                pairs.append([seed, game.case_id])
                if len(pairs) == size:
                    break
            data = {"drawn": now(), "pairs": pairs}
            self.register(split, data)
            folder = self.root / "cases"
            folder.mkdir(exist_ok=True)
            dump(folder / (split + ".json"), data)
        return self.cases[split]

    def evaluate(self, split, version, policy=None):
        pairs = self.cases_for(split)
        path = self.root / "results" / (split + "." + version + ".csv")
        policy = policy or self.policy(version)
        require(sha(policy) == self.versions[version], f"changed {version}")
        if self.verify:
            require(path.is_file(), f"missing {path}")
        if not path.exists() or self.rerun:
            started = time.monotonic()
            rows, timing = [], []
            for seed, identity in pairs:
                variant = "stress" if split == "stress" else "standard"
                row, elapsed = episode(self.judge(), policy, seed, variant)
                require(row["case"] == identity, "judge changed")
                rows.append(row)
                timing.extend(elapsed)
            if self.rerun:
                saved = read_rows(path)
                for row, old in zip(rows, saved):
                    row["mode"] = old["mode"]  # isolation support varies between hosts
                require(rows == saved, f"trajectory mismatch: {path}")
            else:
                path.parent.mkdir(exist_ok=True)
                timing.sort()
                latency = {f"p{q}_us": timing[math.ceil(len(timing)*q/100)-1] if timing else None
                           for q in (50, 95)}
                dump(path.with_suffix(".json"), dict(latency, seconds=round(time.monotonic()-started, 3),
                                                    completed=now(), policy=self.versions[version]))
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
                tmp = path.with_suffix(".part")
                tmp.write_text(buf.getvalue(), encoding="utf-8")
                tmp.replace(path)
                print(split, version, ranking(rows), flush=True)
        rows = read_rows(path)
        require([[r["seed"], r["case"]] for r in rows] == pairs, "case pairing mismatch")
        require(load(path.with_suffix(".json"))["policy"] == self.versions[version], "wrong policy")
        return rows

    def train(self):
        for v in ("base", "v0"):
            self.evaluate("train", v)

    def proposal(self, i):
        return self.root / f"proposal-{i}.json"

    def decision(self, i):
        return self.root / f"decision-{i}.json"

    def progress(self):
        self.train()
        best = "v0"
        for i in range(1, self.plan["rounds"] + 1):
            if not self.decision(i).exists():
                return i, best
            best = self.compare(i, best)
        return self.plan["rounds"] + 1, best

    def propose(self, hypothesis):
        i, best = self.progress()
        require(not (self.root / "freeze.json").exists(), "already frozen")
        require(i <= self.plan["rounds"] and not self.proposal(i).exists(), "no proposal slot")
        require(hypothesis.strip(), "empty hypothesis")
        dump(self.proposal(i), {"time": now(), "parent": best, "hypothesis": hypothesis})

    def compare(self, i, best, source=None):
        require(load(self.proposal(i))["parent"] == best, "incorrect proposal parent")
        candidate = f"v{i}"
        record = self.root / f"candidate-{i}.json"
        if source:
            require(not (self.root / "freeze.json").exists(), "already frozen")
            digest = snapshot(self.root / "versions", candidate, source)
            keep(record, {"sha256": digest})
        self.versions[candidate] = load(record)["sha256"]
        comparison = {}
        for split in ("train", f"confirm-{i}"):
            old, new = self.evaluate(split, best), self.evaluate(split, candidate)
            comparison[split] = {"parent": ranking(old), "candidate": ranking(new),
                                 "paired": paired(old, new)}
        promoted = all(x["candidate"] > x["parent"] for x in comparison.values())
        chosen = candidate if promoted else best
        keep(self.decision(i), {"comparison": comparison, "selected": chosen})
        return chosen

    def freeze(self):
        i, best = self.progress()
        require(not self.proposal(i).exists(), "unfinished proposal")
        old = self.evaluate("validation", "v0")
        new = self.evaluate("validation", best) if best != "v0" else old
        winner = best if ranking(new) > ranking(old) else "v0"
        data = {"versions": self.versions, "selected": winner, "validation": paired(old, new),
                "challenger": best, "v0_rank": ranking(old), "challenger_rank": ranking(new)}
        keep(self.root / "freeze.json", data)
        return winner

    def package(self, target, winner):
        info = load(self.task_dir / "task.json")
        skill = "play-" + info["id"]
        require(target.name == skill, f"output directory must be named {skill}")
        target.mkdir(parents=True, exist_ok=True)
        scripts = target / "scripts"
        scripts.mkdir(exist_ok=True)
        for name in RUNTIME + ("policy.py",):
            src = self.policy(winner) if name == "policy.py" else HERE / name
            dst = scripts / name
            if not dst.exists():
                shutil.copyfile(src, dst)
            require(sha(src) == sha(dst), f"refusing to overwrite {dst}")
        content = f"""---
name: {skill}
description: 在随附的本地「{info['title']}」任务上运行冻结 RGB 策略，批量游玩并保存离线回放。
---

# {info['title']}

用户可说“用 ${skill} 连续玩 10 局，保存回放”。需要 Python 3.10+ 和对应的可信任务目录。
用一次命令启动整批，策略逐步看 RGB 决策。禁止在局内接管或改策略。

```sh
python3 -ISB <本技能目录>/scripts/run.py --task <任务目录> --episodes 10 --seed 3
```

省略种子则随机抽样，`--stress` 进入压力组，`--out` 指定新目录。默认写入 runs/。
读取 episodes.json 和 replay.html 报告胜负与异常。摘要不符时停止，检查 manifest.json。
只支持此版本的本地任务。若缺少任务目录，先定位包含匹配 task.json 和 judge.py 的目录。
"""
        guide = target / "SKILL.md"
        if not guide.exists():
            guide.write_text(content, encoding="utf-8")
        require(guide.read_text(encoding="utf-8") == content, "skill guide changed")
        files = {"scripts/" + k: sha(scripts / k) for k in RUNTIME + ("policy.py",)}
        files["SKILL.md"] = sha(guide)
        keep(target / "manifest.json", {"version": winner, "task": self.plan["task"], "files": files})
        check_package(target)
        return scripts / "policy.py"

    def finish(self, target=None):
        winner = self.freeze()
        exported = self.package(target, winner) if target else None
        summary = {"selected": winner}
        for split in ("test", "stress"):
            base = self.evaluate(split, "base")
            v0 = self.evaluate(split, "v0")
            final = self.evaluate(split, winner, exported) if winner != "v0" else v0
            summary[split] = {"base": describe(base), "v0": describe(v0),
                              "final": describe(final), "paired": paired(v0, final)}
        keep(self.root / "summary.json", summary)
        keep(self.root / "archive.json", archive_hashes(self.root))
        print(summary)

    def view(self, split, names, indices, out):
        framesets = []
        for index in indices:
            seed, identity = self.cases[split][index]
            series = {}
            for name in names:
                require(name == "base" or (name.startswith("v") and name[1:].isdigit()), "invalid version")
                saved = read_rows(self.root / "results" / f"{split}.{name}.csv")[index]
                frames = []
                variant = "stress" if split == "stress" else "standard"
                row, _ = episode(self.judge(), self.policy(name), seed, variant, frames)
                row["mode"] = saved["mode"]
                require(row == saved and row["case"] == identity, "replay diverged")
                series[name] = [row, frames]
            framesets.append(series)
        out.mkdir(parents=True, exist_ok=False)
        dump(out / "frames.json", framesets)
        replay(out / "replay.html", self.judge().info, framesets)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    subs = {}
    for cmd in ("prepare", "train", "propose", "compare", "finish", "verify", "replay"):
        sub = subs[cmd] = commands.add_parser(cmd)
        sub.add_argument("study", type=Path)
    for name in ("task", "base", "v0"):
        subs["prepare"].add_argument(name, type=Path)
    for name, default in dict(DEFAULTS, rounds=2).items():
        subs["prepare"].add_argument("--" + name, type=int, default=default)
    subs["propose"].add_argument("hypothesis")
    subs["compare"].add_argument("source", type=Path)
    subs["finish"].add_argument("output", type=Path)
    subs["verify"].add_argument("--rerun", action="store_true")
    subs["replay"].add_argument("output", type=Path)
    subs["replay"].add_argument("--split", default="train")
    subs["replay"].add_argument("--versions", nargs="+", default=["v0"])
    subs["replay"].add_argument("--indices", type=int, nargs="+", default=[0])
    args = cli.parse_args()
    cmd = args.command
    if cmd == "prepare":
        return prepare(args)
    if cmd == "verify":
        require(load(args.study / "archive.json") == archive_hashes(args.study), "archive changed")
        return Study(args.study, True, args.rerun).finish()
    lab = Study(args.study)
    if cmd == "train":
        lab.train()
    elif cmd == "propose":
        lab.propose(args.hypothesis)
    elif cmd == "compare":
        print("selected", lab.compare(*lab.progress(), args.source))
    elif cmd == "finish":
        lab.finish(args.output)
    elif cmd == "replay":
        lab.view(args.split, args.versions, args.indices, args.output)


if __name__ == "__main__":
    main()
