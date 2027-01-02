"""Reviewer runs replay() on anonymous pairs constructed outside this process."""
import json
from pathlib import Path
from bench import Bench,short

def replay():
    b=Bench(Path("."))
    cases=json.load(open("cases.json"))
    results={}
    for code,x in cases.items():
        rows=[]
        for row in x["inputs"]:
            ep=b.check(row["pair"])
            status=" ".join(map(short,ep)) or "invalid"
            flags=[i.get("witness") is not None for i in ep]
            rows.append(dict(status=status,results=ep,proofs=flags,new=row["new"]))
        results[code]=rows
        print(code,[(r["status"],r["new"],r["proofs"]) for r in rows])
    Path("replay.json").write_text(json.dumps(results,separators=(",",":"),ensure_ascii=False))
    return results

if __name__=="__main__": replay()
