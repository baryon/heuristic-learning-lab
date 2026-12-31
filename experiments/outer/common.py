"""T4 archive IO and deterministic validation helpers."""
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REC = ROOT / "record"
PROG = ROOT / "programs"
PUBLIC = ROOT / "public"
WORK = ROOT.parents[1] / "runs/outer"
LABS = {"B": "birch", "C": "maple"}
sys.path.insert(0, str(ROOT / "private"))
import world


def check(condition, message):
    if not condition:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, content):
    with path.open("xb") as f:
        f.write(content)


def dump(path, data):
    write(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def load(path):
    return json.loads(path.read_bytes())


def csv_bytes(header, rows):
    import io
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue().encode()


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def manifest(paths):
    return {str(p.relative_to(ROOT)): digest(p) for p in sorted(paths)}


def check_start():
    start = load(REC / "start.json")
    for name, h in start["files"].items():
        check(digest(ROOT / name) == h, name)
    hist = csv_bytes("abcdy", world.history(start["seed"]))
    check(hist == (PUBLIC / "history.csv").read_bytes(), "history mismatch")


def get_cohort(stage):
    return world.cohort(load(REC / (stage + ".json"))["seed"],
                        4 if stage == "pilot" else 300, stage == "pilot")


def answer(plan, n, pilot):
    items = []
    for key in ("given","derived","hypothesis","rival","design","reject"):
        check(type(plan[key]) is str and plan[key].strip(), key)
    questions = plan["queries"]
    check(type(questions) is list and (n == 2 or len(questions)) and len(questions) <= 12, "budget")
    if n == 2:
        chosen = plan["suspect"]
        check(type(chosen) is list and set(chosen) <= set(pilot), "unknown stream")
    seen = set()
    for q in questions:
        x = tuple(q["x"])
        check(len(x) == 4 and all(type(v) is int and v in range(4) for v in (*x,q["h"],q["r"])), "invalid probe")
        station = q["stream"] if n == 2 else ""
        key = (station, x)
        check(key not in seen, "duplicate")
        seen.add(key)
        label = world.truth(x, pilot[station][1] if n == 2 else "same")
        items.append(([station] if n == 2 else []) + [*x,q["h"],q["r"],label])
    return csv_bytes((["stream"] if n == 2 else []) + list("abcdhry"), items)
