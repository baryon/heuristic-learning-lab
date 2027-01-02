"""Secondary audit. Compare action-ranking inputs at the nominated decision."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import runtime,task,read,KEYS,actions,digest
from confirm import OUT,job,rgb


def keys(k,game,t):
    if k=="A":
        return tuple((abs(game.head-parts[0])+int(game.last>=0 and i!=game.last),-len(parts),i)
                     for i,parts in enumerate(game.tapes) if parts)
    if k=="K":
        props=[v for v,_ in game.cues]
        if props[t] in game.stands:
            return ((0,0,2),)
        return tuple((int(v in props[t+1:t+3]),max([i for i,x in enumerate(props[:t+1]) if x==v],default=-1),a)
                     for a,v in enumerate(game.stands+[props[t]]))
    assert k=="L"
    d=game.p[t]
    h=3+d%5
    offset=0 if d<5 else h-2
    ranks=[]
    for a,start in enumerate(game.bottom):
        y=start
        while set(range(y+offset,y+offset+2)).intersection(game.occupied):
            y+=1
        ranks.append((y+h,y-start,a))
    return tuple(ranks)


def signature(k,p,record):
    g=runtime.load_task(task(k)).Game(p.copy())
    ranks=[]
    for i,u in enumerate(actions(record)):
        key=keys(k,g,i)
        assert min(key)[2]==u
        ranks.append(key)
        g.step(u)
    assert g.status==record["row"]["status"] and g.score==record["row"]["score"]
    return ranks


def compute():
    samples=read(OUT/"sample.json")
    gates=read(OUT/"gates.json")
    summary=read(HERE/"summary.json")
    table={}
    for n,item in samples.items():
        if item["state"]!="valid":
            continue
        k=n[0]
        t=item["claim"]["t"]
        rows=[]
        for i,pair in enumerate(item["pairs"]):
            record=job(n,i,"bb")
            keys=signature(k,pair["pair"][1],record)
            assert len(keys)>t
            rows.append(dict(layer=pair["layer"],counted=i in summary["rows"][n]["review"]["pairs"],
                             gate=gates[n]["pairs"][i]["status"],rgb=rgb(record),
                             decision=keys[t],all_ranks=digest(keys),actions=actions(record)))
        for row in rows:
            row["same_t"]=row["decision"]==rows[0]["decision"]
            row["same_actions"]=row["actions"]==rows[0]["actions"]
        table[n]=rows
    return table


if __name__=="__main__":
    data=compute()
    dest=HERE/"features.json"
    if "--write" in sys.argv:
        runtime.dump(dest,data)
    from lab import encode
    assert encode(read(dest))==encode(data)
    for k in KEYS+"*":
        for layer in "FHX":
            rows=[r for n,rs in data.items() if k=="*" or n.startswith(k) for r in rs if r["layer"]==layer]
            print(k,layer,len(rows),sum(r["same_t"] for r in rows),sum(r["same_actions"] for r in rows),
                  sum(r["counted"] for r in rows))
