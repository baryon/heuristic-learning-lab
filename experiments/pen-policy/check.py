"""Probe two frozen, reviewed policy functions. No model or physics simulation."""
import argparse
import hashlib
import json
import math
import runpy
from collections import Counter
from pathlib import Path

HASH = {
    "365b.py": "03f54aafa3c4c2de609832a572a0e46242929403bbbad74af00d6ce09f8cab3b",
    "365b-thick.py": "856e02999b8ace66e52a9cb970f21fcc03d5f7cbc7e811b0c8d4696e3ff6c19e",
}
EDGE = 0.1236172616481781


def load(directory, name):
    path = directory / name
    data = path.read_bytes()
    if len(data) != 365 or hashlib.sha256(data).hexdigest() != HASH[name]:
        raise ValueError(f"Unexpected upstream file: {name}")
    return runpy.run_path(str(path))["play"]


def poses(play, z, x, y, a=0.0, b=0.0):
    intro, loop = play([a, b, z, x, y, 0.0])
    frames = [tuple(frame) for frame in loop]
    if intro or len(frames) != 48 or any(len(frame) != 22 for frame in frames):
        raise ValueError("Unexpected timeline")
    if sorted(Counter(frames).values()) != [6] * 8:
        raise ValueError("Expected eight poses and six ticks per pose")
    changes = [i for i in range(48) if frames[i] != frames[i-1]]
    if len(changes) != 8 or len({i % 6 for i in changes}) != 1:
        raise ValueError("Expected periodic pose transitions")
    return frames


def probe(play):
    flips = shifts = 0
    for i in range(16):
        z = (10 + i * 15) / 1000
        for j in range(64):
            theta = math.tau * j / 64
            x, y = math.cos(theta), math.sin(theta)
            f = poses(play, z, x, y)
            flips += f != poses(play, z, -x, -y)
            shifts += f != poses(play, z, x, y, 0.01, -0.01)
    f1 = poses(play, EDGE, 1.0, 0.0)
    f2 = poses(play, EDGE, -1.0, 0.0)
    return {
        "grid_pairs": 1024,
        "different_after_flip": flips,
        "different_after_xy_shift": shifts,
        "edge_z": EDGE,
        "edge_different_ticks_zero_based": [i for i in range(48) if f1[i] != f2[i]],
    }


def compare(directory):
    base, thick = (load(directory, name) for name in HASH)
    # The reference input aligns the two pose tables. Each pose occurs six times.
    a, b = (poses(fn, 0.12, 1.0, 0.0) for fn in (base, thick))
    if any((a[i] == a[i-1]) != (b[i] == b[i-1]) for i in range(48)):
        raise ValueError("Pose boundaries are not aligned")
    deltas = [[abs(x-y) for x,y in zip(a[i],b[i])] for i in range(0,48,6)]
    return {
        "sha256": HASH,
        "base": probe(base),
        "thick": probe(thick),
        "changed_pose_entries_of_176": sum(d > 0 for row in deltas for d in row),
        "changed_joints_of_22": sum(any(col) for col in zip(*deltas)),
        "max_abs_change_radians": round(max(map(max, deltas)), 6),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unitree", type=Path, help="Directory with both original 365-byte files")
    args = parser.parse_args()
    print(json.dumps(compare(args.unitree), indent=2))
