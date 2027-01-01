"""Run one exported RGB policy on its local, trusted task. Python 3.10+."""
import argparse
import base64
import hashlib
import importlib.util
import json
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMEOUT = 2.0


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def task_files(folder):
    return {name: sha(folder / name) for name in ("task.json", "judge.py")}


def load_task(folder):
    spec = importlib.util.spec_from_file_location("judge", folder / "judge.py")
    task = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(task)
    task.info = load(folder / "task.json")
    return task


class Worker:
    def __init__(self, policy, size):
        self.temp = tempfile.TemporaryDirectory()
        self.channel, child = socket.socketpair()
        self.channel.settimeout(TIMEOUT)
        self.reader = self.channel.makefile("rb")
        with child:
            self.process = subprocess.Popen(
                [sys.executable, "-ISB", HERE / "worker.py", policy.resolve(), str(size)],
                stdin=child, stdout=child, stderr=subprocess.DEVNULL, env={}, cwd=self.temp.name,
            )

    def receive(self):
        data = self.reader.readline(8192)
        if not data.endswith(b"\n"):
            raise ValueError("incomplete or oversized response")
        return data.strip()

    def decide(self, rgb):
        self.channel.sendall(rgb)
        reply = json.loads(self.receive())
        if isinstance(reply, dict) and "error" in reply:
            raise ValueError(reply["error"])
        if not isinstance(reply, list) or len(reply) != 2 or not isinstance(reply[1], str):
            raise ValueError("invalid response")
        return reply

    def close(self):
        self.reader.close()
        self.channel.close()
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.temp.cleanup()


def episode(task, policy, seed, variant="standard", trace=None):
    game = task.make(seed, variant)
    info = task.info
    size = 3 * info["width"] * info["height"]
    digest = hashlib.sha256()
    elapsed = []
    worker = Worker(policy, size)
    status, mode, score = "error", "unknown", 0
    try:
        mode = worker.receive().decode()
        if mode not in ("audit", "seccomp"):
            raise ValueError("worker initialization failed")
        for _ in range(info["limit"]):
            rgb = game.image()
            if type(rgb) is not bytes or len(rgb) != size:
                raise RuntimeError("invalid judge frame")
            start = time.perf_counter_ns()
            action, reason = worker.decide(rgb)
            elapsed.append((time.perf_counter_ns() - start) // 1000)
            payload = json.dumps([action, reason], sort_keys=True, ensure_ascii=True)
            digest.update(rgb + payload.encode() + b"\n")
            if trace is not None:
                trace.append([base64.b64encode(rgb).decode(), action, reason])
            try:
                game.step(action)
            except ValueError:
                status = "illegal"
                break
            if game.status != "playing":
                status, score = game.status, game.score
                break
        else:
            status = "limit"
    except TimeoutError:
        status = "timeout"
    except (OSError, ValueError) as error:
        status = "error"
        if trace is not None:
            trace.append([None, None, str(error)])
    finally:
        worker.close()
    return {"seed": seed, "case": game.case_id, "status": status, "score": score,
            "steps": len(elapsed), "trace": digest.hexdigest(), "mode": mode}, elapsed


def replay(out, info, episodes):
    html = (HERE / "viewer.html").read_text(encoding="utf-8")
    data = json.dumps([info, episodes], ensure_ascii=True).replace("<", "\\u003c")
    out.write_text(html.replace("/*DATA*/", data), encoding="utf-8")


def check_package(folder):
    meta = load(folder / "manifest.json")
    for name, expected in meta["files"].items():
        if sha(folder / name) != expected:
            raise ValueError(f"package file changed: {name}")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, type=Path)
    parser.add_argument("--episodes", default=1, type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--stress", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.episodes < 1:
        parser.error("episodes must be positive")
    meta = check_package(HERE.parent)
    if task_files(args.task) != meta["task"]:
        parser.error("task differs from frozen contract")
    task = load_task(args.task)
    out = args.out or Path("runs") / (task.info["id"] + "-" + secrets.token_hex(5))
    out.mkdir(parents=True, exist_ok=False)
    seed = args.seed if args.seed is not None else secrets.randbits(62)
    variant = "stress" if args.stress else "standard"
    episodes, results = [], []
    for i in range(args.episodes):
        frames = []
        result, times = episode(task, HERE / "policy.py", seed + i, variant, frames)
        episodes.append({meta["version"]: [result, frames]})
        results.append(dict(result, latency_us=times))
    dump(out / "episodes.json", {"variant": variant, "policy": meta["files"]["scripts/policy.py"],
                                 "results": results})
    replay(out / "replay.html", task.info, episodes)
    wins = sum(r["status"] == "won" for r in results)
    print(f"{task.info['id']} {wins}/{args.episodes}  {out / 'replay.html'}")
    if any(r["status"] not in ("won", "lost") for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
