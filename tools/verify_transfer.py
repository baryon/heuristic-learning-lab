"""Verify the T1 archives, optionally replay the trials or exercise clean exports."""
import argparse
import base64
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"
DATA = ROOT / "experiments/transfer"
sys.path.insert(0, str(SKILLS / "learn-observable-task/scripts"))
from lab import RUNTIME, Study, archive_hashes, core_hashes, read_rows, require
from run import Worker, check_package, episode, load, sha


def replay_rgb(policy, frames):
    """Only pass the public images to a fresh worker. Compare replies in the parent."""
    images = [base64.b64decode(row[0], validate=True) for row in frames]
    worker = Worker(policy, len(images[0]))
    try:
        mode = worker.receive().decode()
        require(mode in ("audit", "seccomp"), "worker failed to start")
        decisions = [worker.decide(image) for image in images]
    finally:
        worker.close()
    require(decisions == [row[1:] for row in frames], "RGB-only replay diverged")
    return len(decisions)


def clean_test(folder, package, study, winner, start):
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        shutil.copytree(package, home / "skill")
        shutil.copytree(folder / "task", home / "task")
        command = [sys.executable, "-ISB", "skill/scripts/run.py", "--task", "task",
                   "--episodes", "10", "--seed", str(start), "--out", "batch"]
        subprocess.run(command, cwd=home, env={}, stdin=subprocess.DEVNULL, check=True,
                       stdout=subprocess.PIPE, timeout=90)
        batch = load(home / "batch/episodes.json")
        html = (home / "batch/replay.html").read_text(encoding="utf-8")
        info, episodes = json.JSONDecoder().raw_decode(html.split("const [info,episodes]=", 1)[1])[0]
        source = study.policy(winner)
        require(info == study.judge().info and batch["policy"] == sha(source), "wrong task or policy")
        require(batch["variant"] == "standard", "wrong batch variant")
        rows = batch["results"]
        require(len(rows) == len(episodes) == 10, "incomplete batch")
        total = 0
        for i, (row, series) in enumerate(zip(rows, episodes)):
            require(set(series) == {winner}, "wrong replay version")
            result, frames = series[winner]
            # Compare both export artifacts with an independently executed pre-export policy.
            source_frames = []
            expected, _ = episode(study.judge(), source, start+i, trace=source_frames)
            require(frames == source_frames and
                    result == expected == {k: v for k, v in row.items() if k != "latency_us"},
                    "export diverged from frozen source")
            require(row["status"] in ("won", "lost") and len(frames) == row["steps"] == len(row["latency_us"]),
                    "failed episode")
            total += replay_rgb(home / "skill/scripts/policy.py", frames)
        print(f"  clean export: 10 episodes matched source, {total} actions matched from RGB frames")


def check_replay(folder, study):
    html = (folder / "replay.html").read_text(encoding="utf-8")
    info, episodes = json.JSONDecoder().raw_decode(html.split("const [info,episodes]=", 1)[1])[0]
    require(info == load(folder / "task/task.json") and episodes, "incorrect replay format")
    versions = set(study.versions) - {"base"}
    for series in episodes:
        require(set(series) == versions, "replay version missing")
        require(len({result["case"] for result, _ in series.values()}) == 1, "unpaired replay")
        for name, (result, frames) in series.items():
            require(result in read_rows(study.root / "results" / f"train.{name}.csv"), "unknown trial")
            replay_rgb(study.policy(name), frames)
            actual = []
            row, _ = episode(study.judge(), study.policy(name), result["seed"], trace=actual)
            row["mode"] = result["mode"]
            require(row == result and actual == frames, "stored replay differs from judge")


def check_regressions(folder, group):
    """Decompose V1 to V2 losses by the outcome of the same sequence under V0."""
    versions = [read_rows(folder / f"{group}.v{i}.csv") for i in range(3)]
    original = rescued = 0
    for v0, v1, v2 in zip(*versions, strict=True):
        require(v0["case"] == v1["case"] == v2["case"], "unpaired comparison")
        won0, won1, won2 = (r["status"] == "won" for r in (v0, v1, v2))
        require(not won0 or won1, "V1 dropped a V0 win despite single-gap invariant")
        if won1 and not won2:
            if won0:
                original += 1
            else:
                rescued += 1
    expected = load(folder / "summary.json")[group]["v1_to_v2"]["regression"]
    require(original + rescued == expected, "inconsistent regression count")
    print(f"{group} V1 to V2: lost {original} original V0 wins and {rescued} wins rescued by V1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="rerun all T1 cases and clean exports")
    parser.add_argument("--smoke", action="store_true", help="test clean exports and saved replays")
    args = parser.parse_args()
    require(load(DATA / "generator-lock.json")["core"] == core_hashes(), "generator lock changed")
    for name in ("beacons", "racks"):
        folder = DATA / name
        root = folder / "study"
        require(archive_hashes(root) == load(root / "archive.json"), "study archive changed")
        study = Study(root, verify=True, rerun=args.full)
        with contextlib.redirect_stdout(io.StringIO()):
            study.finish()
        meta = load(root / "freeze.json")
        winner = meta["selected"]
        package = SKILLS / ("play-" + name)
        manifest = check_package(package)
        require(manifest["task"] == study.plan["task"] and manifest["version"] == winner, "wrong export")
        for filename in RUNTIME:
            require(sha(package / "scripts" / filename) == study.plan["core"][filename], "runtime changed")
        require(sha(package / "scripts/policy.py") == meta["versions"][winner], "policy changed")
        data = load(root / "summary.json")
        for split in ("test", "stress"):
            item = data[split]
            print(name, split, item["v0"]["wins"], "->", item["final"]["wins"], "/", item["final"]["n"],
                  "gains", item["paired"]["gain"], "regressions", item["paired"]["regression"], flush=True)
        if args.smoke or args.full:
            check_replay(folder, study)
            clean_test(folder, package, study, winner, 20261231)
    sys.stdout.flush()
    cmd = [sys.executable, "-ISB", str(DATA / "ablation.py")]
    subprocess.run(cmd + (["--rerun"] if args.full else []), check=True, stdin=subprocess.DEVNULL)
    for group in ("standard", "stress"):
        check_regressions(DATA / "racks/ablation", group)
    print("T1 archive and exported policies match.")


if __name__ == "__main__":
    main()
