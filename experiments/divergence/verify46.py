"""Verify recorded packets, accounting, frozen inputs and replay determinism."""
from collections import Counter
from pathlib import Path
import argparse
import gzip
import json
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab
import desk
import confirm
import review
import delivery
import reach
import sanity
from lab import digest, read, encode

COUNTS = Counter()


def normalize(body):
    return "\n".join(line.rstrip() for line in body.rstrip().splitlines()) + "\n"


def account(path, kind, packet):
    raw = json.loads(gzip.decompress(path.read_bytes()))
    d = {k: json.loads(v) if k.endswith(".json") else v for k, v in raw.items()}
    assert packet == d["packet.json"]
    calls = [d[k] for k in sorted(d) if k.startswith("call-")]
    cap, seconds = desk.LIMITS[kind]
    assert 0 < len(calls) <= cap + (kind == "dev")
    state, sent = {}, {}
    start = end = calls[0]["time"]
    for n, c in enumerate(calls):
        files = dict(packet, **state)
        if kind == "dev":
            files["history.json"] = encode(sorted(map(lab.result, sent.values()), key=lambda r: r["id"]))
        assert c["sent"] == digest(files)
        assert end <= c["time"] <= c["end"]
        assert c["time"] - start <= seconds + (180 if kind == "dev" else 0)
        end = c["end"]
        assert len(c["code"].encode()) <= 40000
        state = c["work"]
        assert state.keys() <= desk.FILES[kind]
        assert sum(len(v.encode()) for v in state.values()) <= 80000
        if "witness" in c:
            w = c["witness"]
            assert w["uid"] == 1000 and w["env"] == 0 and w["net"] == ["lo"]
            assert set(w["mounts"]) == {"rootfs", "proc", "devtmpfs", "sysfs"}
            assert all(s.startswith("loop") for s in w["block"])
            assert len(c["log"]) <= 14000 and c["time"] <= c["received"] <= end
            COUNTS["witnesses"] += 1
        if "error" in c:
            COUNTS["entry_errors"] += 1
            continue
        assert "witness" in c
        if kind != "dev":
            continue
        commands = c["commands"]
        if not commands:
            assert c["reply"] == {}
        elif "send.json" in commands:
            assert n < cap and c["time"] - start <= seconds
            requests = json.loads(commands["send.json"])
            assert 1 <= len(requests) <= 4
            rows = []
            for m in requests:
                i = str(m["id"])
                item = d["ledger.json"][i]
                if i in sent and digest(m) != item["sha"]:
                    rows.append({"error": "conflict"})
                    continue
                if i not in sent:
                    assert item["sequence"] == 1 + len(sent)
                    assert c["received"] <= item["time"] <= item["end"] <= end
                sent[i] = item
                assert item["body"] == m and item["sha"] == digest(m) and item["charge"] == 1
                assert type(m["id"]) is int and 1 <= m["id"] <= 12
                if item["state"] == "done":
                    lab.validate(m)
                rows.append(lab.result(item))
            assert c["reply"] == {"batch": rows}
        else:
            receipt = d["receipt.json"]
            assert c == calls[-1] and c["received"] <= receipt["time"] <= end
            assert json.loads(commands["seal.json"]) == receipt["body"]
            assert digest(receipt["body"]) == receipt["sha"] == d["closed"]
            assert c["reply"] == {"receipt": d["closed"]}
    if kind == "dev":
        assert sent == d["ledger.json"] and len(sent) <= 12
        assert "seal.json" in calls[-1]["commands"]
    else:
        assert calls[-1]["log"].strip() == "SEAL" and d["closed"] == digest(state)
    print(path.stem, len(calls), "calls", round(end-start, 1), "s")
    return state, end


def replay(k, p, driver, record, enabled):
    assert record["row"]["mode"] == "seccomp"
    assert len(record["tape"]) == record["row"]["steps"] == len(record["step_us"])
    if enabled:
        actual = lab.play(k, p, driver)
        for key in ("row", "tape"):
            assert encode(actual[key]) == encode(record[key]), (k, p, driver, key)
    COUNTS["episodes"] += 1
    COUNTS["steps"] += len(record["tape"])


def preflight(enabled):
    for name, sha in read(HERE/"inputs.json").items():
        folder = lab.SKILL.parents[1] if name.startswith(".agents/") else HERE
        assert lab.runtime.sha(folder/name) == sha, name
    for k, direction in desk.DIRECTION.items():
        source = {"brief": (HERE/"author.md").read_text() + direction}
        state, _ = account(HERE/f"authors/set{k}.json.gz", "author", source)
        for name, body in state.items():
            if name != "scratch.py":
                assert normalize(body) == (lab.task(k)/name).read_text()
        rng = random.Random(460100 + ord(k))
        rows = read(HERE/f"checks/{k}.json")
        assert len(rows) == 64
        scores = []
        for r in rows:
            assert r["params"] == [rng.randrange(10) for _ in range(10)]
            scores.append(sanity.check(k, r))
            for driver in ("baseline", "reference"):
                replay(k, r["params"], driver, r[driver], enabled)
        assert ("lost", "won") in scores
        assert read(HERE/"checks/index.json")[k]["example"] == scores.index(("won", "won"))
        print(k, Counter(scores))
    delivery.check(HERE/"delivery")


def developers(enabled):
    arms = read(HERE/"allocation.json")
    for k in "SM":
        assert sorted(arms[k+i] for i in "01") == ["B", "C"]
    for name, arm in arms.items():
        k = name[0]
        packet = lab.packet(k, arm)
        account(HERE/f"developers/{name}.json.gz", "dev", packet)
        d = confirm.dossier(name)
        receipt = d["receipt.json"]["body"]
        assert normalize(receipt["report"]) == (HERE/f"developers/{name}.md").read_text()
        assert len(receipt["claims"]) <= 2
        for row in d["ledger.json"].values():
            for q in "ab":
                if q in row:
                    replay(k, row["body"][q], "baseline", row[q], enabled)
    assert reach.compute() == read(HERE/"reach.json")


def confirmation(enabled):
    folder = HERE/"confirmations"
    draw = read(folder/"draw.json")
    assert set(draw["decks"]) == set(read(HERE/"allocation.json"))
    for name, stamp in draw["decks"].items():
        d = confirm.dossier(name)
        assert d["closed"] == stamp and d["receipt.json"]["time"] < draw["time"]
    targets = confirm.expand(folder)
    assert targets == read(folder/"inputs.json")
    end = draw["time"]
    expected = {"draw.json", "inputs.json"}
    for name, p, driver in confirm.batches(targets):
        record = read(folder/(name+".json"))
        expected.add(name+".json")
        assert record["p"] == p and record["program"] == driver and record["charge"] == 1
        assert end <= record["at"] <= record["end"]
        end = record["end"]
        replay(name[0], p, driver, record["result"], enabled)
    assert expected == {f.name for f in folder.glob("*.json")}
    gates = confirm.assess(folder)
    assert gates == read(HERE/"gates.json")
    for k in "SM":
        order = read(HERE/f"review/{k}.json")
        assert sorted(order.values()) == sorted(g for g in gates if g[0] == k)
        state, _ = account(HERE/f"review/panel{k}.json.gz", "review", review.packet(k, order))
        assert normalize(state["verdict.md"]) == (HERE/f"review/{k}.md").read_text()
        notes = read(HERE/f"review/{k}-decisions.json")
        assert notes == json.loads(state["notes.md"]) and notes.keys() == order.keys()
        for code, verdict in notes.items():
            gate = gates[order[code]]
            assert verdict["status"] in ("stable", "uncertain")
            pairs = set(verdict["pairs"])
            assert pairs <= {i for i, v in enumerate(gate["pairs"]) if v["status"] == "eligible"}
            if verdict["status"] == "stable":
                assert gate["numeric"] and 0 in pairs and len(pairs) >= 3 and verdict["mechanism"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--phase", choices=("preflight", "development", "all"), default="all")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("enable assertions")
    preflight(args.replay)
    if args.phase != "preflight":
        developers(args.replay)
    if args.phase == "all":
        confirmation(args.replay)
    print("replayed" if args.replay else "checked", dict(COUNTS))
