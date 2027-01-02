"""After submission, check the eight handwritten schedules on their original b sides."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import runtime, task, read
from confirm import claims, actions, dossier


def check():
    examples = {}
    for label, case, claim in claims():
        n = label[:2]
        p = case["body"]["b"]
        game = runtime.load_task(task(n[0])).Game(p.copy())
        s = claim["cause"] + claim["alternative"]
        if label == "M1-1":
            s = dossier(n)["receipt.json"]["body"]["report"].split("手算可行性依据")[-1].split("]")[0].replace(",", "")
        if label == "M1-2":
            seq = actions(case["a"])
        else:
            size = 16 if n[0] == "M" else 12
            target, = re.findall(r"(?<!\d)[0-6]{"+str(size)+r"}(?!\d)",s)
            seq = [int(u) for u in target]
        moves = []
        for u in seq:
            if game.status != "playing":
                break
            game.step(u)
            moves.append(u)
        baseline = actions(case["b"])
        t = next((i for i,(x,y) in enumerate(zip(seq,baseline)) if x!=y),None)
        row = dict(schedule=seq, status=game.status, score=game.score, used=len(moves), first_override=t)
        path = HERE/f"interventions/{n}-{claim['id']:02d}-{t:02d}-{seq[t]}.json"
        if path.is_file():
            applied = read(path)["result"]
            row["resume_status"] = applied["status"]
            row["same_with_resume"] = [v[3] for v in applied["tape"]] == seq
        examples[label] = row
    return examples


if __name__=="__main__":
    data = check()
    out = HERE/"examples.json"
    if "--write" in sys.argv:
        runtime.dump(out,data)
    assert data == read(out)
    print({key: (v["status"], v["first_override"],v.get("same_with_resume")) for key,v in data.items()})
