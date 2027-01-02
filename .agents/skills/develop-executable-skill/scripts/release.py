"""Export one frozen RGB policy and compare its local package to the source.

Trusted tasks and policies only. This is a packaging check, not model selection.
"""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SKILLS = Path(__file__).resolve().parents[2]
BUNDLE = SKILLS / "build-adaptive-rgb/scripts/bundle.py"
sys.path.insert(0, str(SKILLS / "learn-observable-task/scripts"))
import run as runtime


def invoke(script, *args, cwd=None):
    subprocess.run([sys.executable, "-ISB", script, *args], cwd=cwd, check=True)


def compare(package, task, policy, evidence, variant, seed, count):
    """Run copied files alone, then compare all deterministic fields."""
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp)
        shutil.copytree(package, clean / package.name)
        (clean / "task").mkdir()
        for name in ("task.json", "judge.py"):
            shutil.copyfile(task / name, clean / "task" / name)
        scripts = Path(package.name) / "scripts"
        invoke(scripts / "check.py", cwd=clean)
        flags = ["--stress"] if variant == "stress" else []
        invoke(scripts / "run.py", "--task", "task", "--seed", str(seed),
               "--episodes", str(count), "--out", "results", *flags, cwd=clean)
        saved = runtime.load(clean / "results/episodes.json")
        rows = saved["results"]
        if (len(rows) != count or saved["variant"] != variant
                or saved["policy"] != runtime.sha(policy)):
            raise ValueError("Unexpected runtime metadata")
        source_task = runtime.load_task(task)
        for i, row in enumerate(rows):
            # trace hashes all RGB frames, actions and explanations in order.
            source, _ = runtime.episode(source_task, policy, seed + i, variant)
            for key, value in source.items():
                if row[key] != value:
                    raise ValueError(f"{variant} seed {seed+i} differs at {key}")
        shutil.copytree(clean / "results", evidence / variant)
        return {"matched": count, "wins": sum(r["status"] == "won" for r in rows),
                "worker_modes": sorted({r["mode"] for r in rows})}


def release(a):
    if os.path.lexists(a.out):
        raise FileExistsError(a.out)
    if a.episodes < 1:
        raise ValueError("episodes must be positive")
    if runtime.sha(a.policy) != a.expected:
        raise ValueError("selection digest mismatch")
    if (a.route == "code") != (a.weights is None):
        raise ValueError("declare a weight symbol exactly for model and hybrid")
    aux = runtime.sha(a.aux_report) if a.aux_report else None
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        root = Path(tmp).resolve() / "delivery"
        # bundle.py validates the ID. Reject path components before forming paths.
        task_id = runtime.load(a.task / "task.json")["id"]
        if not isinstance(task_id, str) or not task_id or "/" in task_id or "\\" in task_id:
            raise ValueError("invalid task id")
        package = root / ("play-" + task_id)
        flags = ["--weights", a.weights] if a.weights is not None else []
        # The frozen builder prints its task path in SKILL.md. Avoid publishing
        # a machine-specific absolute path. Keep canonical repository paths intact.
        task_arg = a.task
        cwd = None
        if (a.task.is_absolute() or ".." in a.task.parts
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", str(a.task))):
            task_arg = Path("task")
            cwd = root.parent
            (cwd / task_arg).mkdir()
            for name in ("task.json", "judge.py"):
                shutil.copyfile(a.task / name, cwd / task_arg / name)
        invoke(BUNDLE, "--task", task_arg, "--policy", a.policy.resolve(), "--expected", a.expected,
               "--version", a.version, "--route", a.route, "--out", package,
               "--max-parameters", str(a.max_parameters), "--max-bytes", str(a.max_bytes),
               *flags, cwd=cwd)
        meta = runtime.check_package(package)
        evidence = root / "evidence"
        evidence.mkdir()
        receipt = {
            "purpose": "public packaging checks only", "package": package.name,
            "policy_sha256": a.expected, "version": a.version, "route": a.route,
            "weights": meta["weights"], "task": meta["task"],
            "development_predictor_report_sha256": aux, "seed": a.seed,
            "manifest_sha256": runtime.sha(package / "manifest.json"),
        }
        for variant in ("standard", "stress"):
            receipt[variant] = compare(package, a.task, a.policy, evidence,
                                       variant, a.seed, a.episodes)
        if runtime.sha(a.policy) != a.expected or runtime.task_files(a.task) != meta["task"]:
            raise ValueError("source or task changed during release")
        runtime.dump(evidence / "receipt.json", receipt)
        if os.path.lexists(a.out):
            raise FileExistsError(a.out)
        root.rename(a.out)
    print("Verified", a.out / package.name, "Receipt", a.out / "evidence/receipt.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("task", "policy", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    cli.add_argument("--expected", required=True, help="preselected policy SHA-256")
    cli.add_argument("--version", required=True)
    cli.add_argument("--route", required=True, choices=("code", "model", "hybrid"))
    cli.add_argument("--weights", help="top-level numeric literal in the selected policy")
    cli.add_argument("--aux-report", type=Path, help="development predictor report, hashed only")
    cli.add_argument("--seed", default=0, type=int)
    cli.add_argument("--episodes", default=3, type=int, help="public checks per variant")
    cli.add_argument("--max-parameters", type=int, default=8192)
    cli.add_argument("--max-bytes", type=int, default=524288)
    release(cli.parse_args())
