"""Post-freeze, known-probability Bellman gaps on observed decisions."""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import HERE, REC, OUT, load, read_rows, require, snapshots, task

NEIGHBORS = [(s-1 if s%8 else s, min(s+8, s if s>=56 else 63),
              s+1 if s%8<7 else s, s-8 if s>=8 else s) for s in range(64)]


def optimal(grid, p, horizon=200):
    active = [(s, *NEIGHBORS[s]) for s, x in enumerate("".join(grid)) if x in "FS"]
    side = (1-p)/2
    layers = [[0.0]*63 + [1.0]]
    for _ in range(horizon):
        prev = layers[-1]
        layer = prev.copy()
        for s,l,d,r,u in active:
            layer[s] = max(p * max(prev[l],prev[r]) + side*(prev[d]+prev[u]),
                           p * max(prev[u],prev[d]) + side*(prev[l]+prev[r]))
        layers.append(layer)
    return layers


def gap(moves, layers, p):
    result = 0.0
    for i in range(0, len(moves), 3):
        s, a = int(moves[i:i+2]), int(moves[i+2])
        t = len(layers)-1-i//3
        adj, v = NEIGHBORS[s], layers[t-1]
        value = p*v[adj[a]] + (1-p)/2*(v[adj[a-1]] + v[adj[(a+1)%4]])
        regret = layers[t][s] - value
        require(regret >= -1e-13, "negative Bellman gap")
        result += max(0., regret)
    return result


def validate_path(row, grid, randoms, p):
    # Reconstruct all moves independently. Gymnasium samples the negative
    # perpendicular, forward, positive perpendicular transitions in that order.
    moves = row["moves"]
    state = 0
    for j in range(0, len(moves), 3):
        require(int(moves[j:j+2]) == state, "position does not match motion")
        action = int(moves[j+2])
        u = randoms[j//3]
        offset = -1 if u < (1-p)/2 else 0 if u < (1-p)/2+p else 1
        state = NEIGHBORS[state][(action+offset) % 4]
        if grid[state//8][state%8] in "HG":
            require(j+3==len(moves), "move after terminal")
    expected = {"won": "G", "hole": "H", "expired": "FS"}[row["status"]]
    require(grid[state//8][state%8] in expected, "termination differs")
    if row["status"] == "expired":
        require(len(moves) == 600, "early expiry")
    return str(state)


def calculate(group):
    p = load(REC / "calibration.json")["p"]
    require(load(REC / "freeze.json")["versions"] == snapshots(), "policies changed")
    rows = {v: read_rows(OUT / f"{group}.{v}.csv") for v in snapshots() if not v.endswith("_1")}
    for i, (seed, state) in enumerate(load(REC / f"{group}.json")["items"]):
        grid, identity = task().layout(seed, group == "stress")
        require(identity == state, "incorrect map")
        layers = optimal(grid, p)
        data = {"case": state, "map": "".join(grid), "optimal": f"{layers[-1][0]:.10f}"}
        # Gymnasium consumes one sample for the start even on a one-start map.
        randoms = task().np.random.default_rng(seed % 2**63).random(201)[1:]
        for name, series in rows.items():
            row = series[i]
            require(row["case"] == state, "unpaired loss")
            data[name] = (f"{gap(row['moves'], layers, p):.10f}"
                          if row["status"] in ("won","hole","expired") else "")
            data[name + "_last"] = (validate_path(row, grid, randoms, p) if data[name] else "")
        yield data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    for group in ("test", "stress"):
        rows = list(calculate(group))
        path = HERE / f"gaps-{group}.csv"
        if args.write:
            with path.open("x", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        with path.open(newline="") as f:
            require(rows == list(csv.DictReader(f)), "diagnostic changed")
        print(group, "checked", len(rows))
