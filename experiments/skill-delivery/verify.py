"""Reproduce two published packages plus a tiny supervised model fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
EXPORT = SKILLS / "develop-executable-skill/scripts/release.py"


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def invoke(target, *args, failure=None):
    cmd = [sys.executable, "-ISB", EXPORT, "--out", target, *args]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if failure:
        verify(result.returncode and failure in result.stderr, result.stderr or "unexpected success")
        return
    verify(result.returncode == 0, result.stderr)
    receipt = json.loads((target / "evidence/receipt.json").read_text())
    for variant in ("standard", "stress"):
        verify(receipt[variant]["matched"] == 3, "missing comparison")
    print(receipt["package"], receipt["route"], receipt["weights"]["parameters"],
          "matched 6/6", "wins", receipt["standard"]["wins"], receipt["stress"]["wins"])
    return receipt


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def archived(out, name, task):
    previous = SKILLS / name
    meta = json.loads((previous / "manifest.json").read_text())
    args = ["--task", task, "--policy", previous / "scripts/policy.py",
            "--version", meta["version"], "--expected", meta["files"]["scripts/policy.py"],
            "--route", meta["route"]]
    if "symbol" in meta["weights"]:
        args += ["--weights", meta["weights"]["symbol"]]
    target = out / meta["route"]
    invoke(target, *args)
    invoke(target, *args, failure="FileExistsError")
    frozen = {p: (previous / p).read_bytes() for p in [*meta["files"], "manifest.json"]}
    verify(frozen == {k.as_posix(): v for k, v in snapshot(target / name).items()},
           "published package drift")


def model_fixture(out):
    # One RGB pixel, two labels. Exercise packaging, not generalization.
    task = out / "task"
    task.mkdir()
    info = dict(id="sensor", title="双色读数", width=1, height=1, limit=1,
                rules="根据一个 RGB 像素输出类别 0 或 1", legend="两类传感器读数")
    (task / "task.json").write_text(json.dumps(info))
    (task / "judge.py").write_text("""class Sensor:
    def __init__(self, seed, variant):
        self.case_id = f"{variant}-{seed}"
        self.label = seed % 2
        self.status = "playing"
        self.score = 0
        self.extra = 35 if variant == "stress" else 0

    def image(self):
        v = [190 - self.extra, 40, 30 + self.extra]
        return bytes(v if self.label == 0 else v[::-1])

    def step(self, action):
        if type(action) is not int or action not in (0, 1):
            raise ValueError("invalid")
        self.status = "won" if action == self.label else "lost"
        self.score = int(self.status == "won")

def make(seed, variant):
    return Sensor(seed, variant)
""")
    training = [[(210, 30, 20), (170, 50, 40)], [(30, 40, 160), (50, 60, 200)]]
    means = [[sum(channel)/len(group) for channel in zip(*group)] for group in training]
    policy = out / "sensor-policy.py"
    policy.write_text(f"CENTERS = {means!r}\n" + """
def decide(rgb):
    distance = [sum((x-y)**2 for x,y in zip(rgb,c)) for c in CENTERS]
    return distance.index(min(distance)), "nearest centroid"
""")
    digest = hashlib.sha256(policy.read_bytes()).hexdigest()
    args = ["--task", task, "--policy", policy, "--route", "model", "--version", "fixture"]
    good = [*args, "--weights", "CENTERS", "--expected", digest]
    receipt = invoke(out / "model", *good)
    verify(receipt["weights"]["parameters"] == 6, "wrong parameter count")
    verify(all(receipt[v]["wins"] == 3 for v in ("standard", "stress")), "fixture changed")
    rejected = out / "rejected"
    invoke(rejected, *args, "--expected", digest, failure="declare a weight")
    invoke(rejected, *good, "--max-parameters", "5", failure="too many parameters")
    policy.write_text(policy.read_text() + "# changed after selection\n")
    invoke(rejected, *good, failure="selection digest mismatch")
    policy.write_text('def decide(rgb): return 42, "invalid"\n')
    invoke(rejected, "--task", task, "--policy", policy, "--route", "code",
           "--version", "invalid", "--expected", hashlib.sha256(policy.read_bytes()).hexdigest(),
           failure="CalledProcessError")
    verify(not rejected.exists(), "failed release left a package")


def main(out):
    out.mkdir(parents=True)
    archived(out, "play-twin-halls", "experiments/crossover/task")
    archived(out, "play-delta-water-pacts", "experiments/method/tasks/1")
    model_fixture(out)
    print("OK: 2 byte-identical archives, 1 model fixture, negative checks passed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="keep checks in this new directory")
    target = cli.parse_args().out
    if target is None:
        with tempfile.TemporaryDirectory() as tmp:
            main(Path(tmp) / "check")
    else:
        main(target.resolve())
