"""Execute any T17 serialized rule with a fresh predictor namespace for each model."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (ALL,ROLES,REC,REPS,engine,encoded,load,valid,prediction,read,check)


def replay(author,kind,batch,tape):
    check(1<=len(tape)<=12 and valid(tape,len(tape)),"use 1 to 12 digits in 01234")
    rows = []
    for j in range(3):
        d = load(REC/f"phase{j}.json")[f"{batch}-{kind}-{author}"]
        row = dict(phase=j,status=d["status"])
        if d["status"]=="ok":
            for key in ("primary","rival"):
                model = json.loads(encoded(d[key]))
                row[key] = prediction(engine(author)["predict"],model,tape)
        rows.append(row)
    return dict(tape=tape,actual=read(tape,kind),versions=rows)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("author",choices=ROLES)
    cli.add_argument("kind",choices=ALL)
    cli.add_argument("batch",type=int,choices=range(REPS))
    cli.add_argument("tape")
    args = cli.parse_args()
    print(json.dumps(replay(args.author,args.kind,args.batch,args.tape),indent=2))
