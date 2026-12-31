"""Inspect a T3 first disagreement and count repeated training observations offline."""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/failure"))
from diagnostic import NEIGHBORS, optimal
from study import HERE, OUT, PAIRS, REC, SIZES, load, read_rows, require


def feedback_counts():
    layouts, paths = set(), set()
    shown = 0
    for i in PAIRS:
        for name in (f"A{i}", f"C{i}_1"):
            text = (REC / f"examples-{name}.txt").read_text(encoding="utf-8")
            for block in text.split("训练索引 ")[1:]:
                _, *grid, moves = block.splitlines()
                require(len(grid) == 8 and all(len(row) == 8 for row in grid), "invalid sample")
                layout = "".join(grid)
                layouts.add(layout)
                paths.add((layout, moves))
                shown += 1
    return shown, len(layouts), len(paths)


def inspect(group, pair, index):
    with (HERE / f"gaps-{group}.csv").open(newline="") as stream:
        info = list(csv.DictReader(stream))[index]
    grid = info["map"]
    rows = {}
    for arm in "BC":
        name = f"{arm}{pair}_2"
        row = read_rows(OUT / f"{group}.{name}.csv")[index]
        require(row["case"] == info["case"], "mismatched map")
        rows[name] = row
    b, c = (r["moves"] for r in rows.values())
    print(group, "pair", pair, "map", index)
    offset = next((k for k in range(0, min(len(b), len(c)), 3)
                   if b[k+2] != c[k+2]), None)
    if offset is None:
        print("No differing action")
        return
    require(b[:offset+2] == c[:offset+2], "position differs before actions diverge")
    state = int(b[offset:offset+2])
    step = offset//3 + 1
    print("step", step, "state", state, "row/column", divmod(state, 8))
    p = load(REC / "calibration.json")["p"]
    q = (1-p)/2
    limit = load(HERE / "task/task.json")["limit"]
    future = optimal(grid, p, limit-step)[-1]
    adj = NEIGHBORS[state]
    for name, row in rows.items():
        moves = row["moves"]
        a = int(moves[offset+2])
        value = p*future[adj[a]] + q*(future[adj[a-1]] + future[adj[(a+1)%4]])
        dest = int(moves[offset+3:offset+5] or info[name+"_last"])
        print(name, "左下右上"[a], "Q*", f"{value:.4%}", "landed", dest,
              "outcome", row["status"], "steps", row["steps"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--group", choices=("test", "stress"), default="test")
    cli.add_argument("--pair", type=int, choices=PAIRS, default=1)
    cli.add_argument("maps", type=int, nargs="*", default=[15, 79])
    args = cli.parse_args()
    print("feedback presentations, unique maps, unique map-paths", feedback_counts())
    for index in args.maps:
        if not 0 <= index < SIZES[args.group]:
            cli.error(f"map index must be in 0..{SIZES[args.group]-1}")
        inspect(args.group, args.pair, index)
