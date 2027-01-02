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
import oracle
import probe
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
                if i not in sent and sum(v["charge"] for v in sent.values())+lab.cost(m)>lab.N:
                    rows.append({"error":"budget"})
                    continue
                item = d["ledger.json"][i]
                if i in sent and digest(m) != item["sha"]:
                    rows.append({"error": "conflict"})
                    continue
                if i not in sent:
                    assert item["sequence"] == 1 + len(sent)
                    assert c["received"] <= item["time"] <= item["end"] <= end
                sent[i] = item
                assert item["body"] == m and item["sha"] == digest(m) and item["charge"] == lab.cost(m)
                assert type(m["id"]) is int and 1 <= m["id"] <= lab.MAX_ID
                if item["state"] == "done":
                    lab.validate(path.stem[0],m,sent)
                elif item["state"] == "invalid":
                    try:
                        lab.validate(path.stem[0],m,sent)
                    except ValueError as e:
                        assert str(e)==item["reason"]
                    else:
                        raise AssertionError("valid inputs rejected")
                rows.append(lab.result(item))
            assert c["reply"] == {"batch": rows}
        else:
            receipt = d["receipt.json"]
            assert c == calls[-1] and c["received"] <= receipt["time"] <= end
            assert json.loads(commands["seal.json"]) == receipt["body"]
            assert digest(receipt["body"]) == receipt["sha"] == d["closed"]
            assert c["reply"] == {"receipt": d["closed"]}
    if kind == "dev":
        assert sent == d["ledger.json"] and sum(r["charge"] for r in sent.values())<=lab.N
        if "receipt.json" in d:
            assert "seal.json" in calls[-1]["commands"]
        else:
            assert "closed" not in d
            proof=read(path.with_suffix(""))
            assert proof["state"]=="missing" and proof["reason"]=="deadline"
            assert proof["journal"]==digest(raw) and proof["start"]==start
            assert proof["observed"]>max(end,start+seconds+180)
            COUNTS["missing"]+=1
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
        rng = random.Random(470100 + ord(k))
        rows = read(HERE/f"checks/{k}.json")
        assert len(rows) == 64
        scores = []
        for r in rows:
            assert r["params"] == [rng.randrange(10) for _ in range(10)]
            oracle.check(k,r)
            scores.append(tuple(r[v]["row"]["status"] for v in ("baseline","reference")))
            for driver in ("baseline", "reference"):
                replay(k, r["params"], driver, r[driver], enabled)
        assert ("lost", "won") in scores
        assert read(HERE/"checks/index.json")[k]["example"] == scores.index(("won", "won"))
        print(k, Counter(scores))
    delivery.check(HERE/"delivery")


def developers(enabled):
    arms = lab.accounts()
    for k in lab.KEYS:
        for v in (0,2):
            assert sorted(arms[k+str(i)] for i in (v,v+1)) == ["B","C"]
    for name, arm in arms.items():
        k = name[0]
        packet = lab.packet(k,arm)
        account(HERE/f"developers/{name}.json.gz","dev",packet)
        d = lab.dossier(name)
        if "receipt.json" in d:
            assert d["receipt.json"]["body"] == read(HERE/f"developers/{name}.json")
        for row in d["ledger.json"].values():
            m = row["body"]
            if row["charge"] == 2:
                for q in "ab":
                    if q in row:
                        replay(k,m[q],"baseline",row[q],enabled)
            elif "b" in row:
                orig = d["ledger.json"][str(m["source"])]
                if enabled:
                    run = lab.worker_run(k,orig["body"]["b"],override=(m["t"],m["u"]),expected=orig["b"])
                    assert probe.stable(run)==probe.stable(row["b"])
                COUNTS["episodes"] += 1
                COUNTS["steps"] += len(row["b"]["tape"])


def confirmation(enabled):
    folder = confirm.OUT
    draw = read(folder/"draw.json")
    assert set(draw["decks"]) == set(lab.accounts())
    for name,stamp in draw["decks"].items():
        d = lab.dossier(name)
        if stamp is None:
            assert "receipt.json" not in d and read(HERE/f"developers/{name}.json")["observed"]<draw["time"]
        else:
            assert d["closed"] == stamp and d["receipt.json"]["time"] < draw["time"]
    table = confirm.sample(replay=enabled)
    end = draw["time"]
    expected = set()
    for name,p,driver in confirm.schedule(table):
        record = read(folder/f"jobs/{name}.json")
        expected.add(name+".json")
        assert record["p"] == p and record["driver"] == driver and record["charge"] == 1
        assert end <= record["start"] <= record["end"]
        end = record["end"]
        replay(name[0],p,driver,record["result"],enabled)
    assert expected == {f.name for f in (folder/"jobs").glob("*.json")}
    gates = confirm.assess(table)
    assert gates == read(folder/"gates.json")
    for n,row in table.items():
        if row["state"] != "valid":
            continue
        pool = confirm.unpack(folder/f"{n}-pool.json.gz")
        COUNTS["probes"] += sum("probe" in v for v in pool)
        for j,pair in enumerate(row["pairs"]):
            if j:
                pre = pool[pair["index"]]["probe"]
                r = confirm.job(n,j,"bb")
                t = row["claim"]["t"]
                assert pre["prefix"] == lab.actions(r)[:t]
                assert pre["image"] == r["tape"][t][0]
            else:
                source = lab.dossier(n)["ledger.json"][str(row["claim"]["id"])]
                for side in "ab":
                    assert source[side]["tape"] == confirm.job(n,j,side+"b")["tape"]
    for k in lab.KEYS:
        order = read(HERE/f"review/{k}.json")
        assert sorted(order.values()) == sorted(n for n,g in gates.items() if n[0]==k and g["state"]=="valid")
        if not order:
            continue
        state,_ = account(HERE/f"review/panel{k}.json.gz","review",review.packet(k,order))
        assert normalize(state["verdict.md"]) == (HERE/f"review/{k}.md").read_text()
        notes = read(HERE/f"review/{k}-decisions.json")
        assert notes == json.loads(state["notes.md"]) and notes.keys() == order.keys()
        for code,verdict in notes.items():
            gate = gates[order[code]]
            assert verdict["status"] in ("stable","uncertain")
            pairs = set(verdict["pairs"])
            assert pairs <= {i for i,v in enumerate(gate["pairs"])
                             if v["status"]=="eligible" and v["layer"]!="X"}
            if verdict["status"] == "stable":
                assert gate["numeric"] and 0 in pairs and len(pairs)>=3 and verdict["mechanism"]
    print(len(expected),"confirmation episodes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay",action="store_true")
    parser.add_argument("--phase",choices=("preflight","development","all"),default="all")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("enable assertions")
    preflight(args.replay)
    if args.phase != "preflight":
        developers(args.replay)
    if args.phase == "all":
        confirmation(args.replay)
    print("replayed" if args.replay else "checked",dict(COUNTS))
