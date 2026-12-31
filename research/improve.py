"""Reproduce a one-round program change and paired evaluation, without an LLM."""
import csv,sys,statistics,hashlib,json,importlib.util,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'.agents/skills/play-drift-blocks/scripts'))
from engine import Game
old=(root/'drift_v0.py').read_text(encoding='utf8')
d={'v0':'','A':' - sum(h*h for h in heights) // 3',
   'B':' - 4 * sum(max(0, min(a,c)-b-2) for a,b,c in zip([height]+heights,heights,heights[1:]+[height]))'}
d['C']=d['A']+d['B']
def source(v):return old.replace(' - 2 * base\n',' - 2 * base'+d[v]+'\n')
def run(pair):
    v,seeds=pair
    path=root/('drift_'+v+'.py')
    spec=importlib.util.spec_from_file_location('candidate',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows=[]
    for i in seeds:
        g=Game(i,80)
        n=0
        while not g.done:
            ac,_=module.decide(g.observe());g.step(ac);n+=1
        rows.append([i,v,int(g.status=='won'),g.score,n,g.cleared])
    return rows
def stats(rows):
    scores=[r[3] for r in rows]
    return [sum(r[2] for r in rows),statistics.mean(scores),statistics.median(scores),len(rows)]
if __name__=='__main__':
    for v in ['A','B','C']:(root/('drift_'+v+'.py')).write_text(source(v),encoding='utf8')
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        train=dict(zip(d,pool.map(run,[(v,range(100)) for v in d])))
        best=max(d,key=lambda v:stats(train[v])[:2])
        result={'dev':{v:stats(t) for v,t in train.items()},'selected':best,'sha256':hashlib.sha256(source(best).encode()).hexdigest()}
        (root/'selection.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        print(result,flush=True)
        test={v:[] for v in dict.fromkeys(['v0',best])}
        for rows in pool.map(run,[(v,range(i,i+50)) for v in test for i in range(50300,50600,50)]):test[rows[0][1]].extend(rows)
    print('Holdout',{v:stats(t) for v,t in test.items()})
    with (root/'drift_results.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['seed','version','won','score','turns','cleared'])
        for split in [train,test]:
            for rows in split.values():writer.writerows(rows)
