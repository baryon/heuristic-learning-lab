"""Verify the experiment and recalculate all table cells. Python 3.9+, standard library."""
import json, hashlib, csv, sys
from pathlib import Path
from collections import Counter
from statistics import median

d=Path(sys.argv[1] if len(sys.argv)>1 else '.')
p=json.loads((d/'paired_plan.json').read_text())
log=[json.loads(s) for s in (d/'paired.jsonl').read_text().splitlines()]
if (d/'SHA256SUMS').exists():
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        assert hashlib.sha256((d/name).read_bytes()).hexdigest()==h,name
tasks=p['tasks']
plan=[tuple(a) for a in p['plan']]
assert plan==[(0,0),(2,0),(5,0),(-5,0),(5,5)]
assert p['N']==50 and int(p['root'])==2138156935421755597
assert tasks==['jepa','cube','marker','buds','push']
assert len(log)==1250
seen=set()
for r in log:
    t=r['task']
    i=tasks.index(t)
    j=r['case']
    assert 0<=j<50
    assert int(r['seed'])==(int(p['root'])<<36 | j<<4 | i<<1 | 1)
    a,b=r['camera_delta_mm'], r['policy_delta_mm']
    assert (a,b) in plan and (a,b,t,j) not in seen
    seen.add((a,b,t,j))
    assert r['ok']==(not r['errors'])
    assert 'actions' in r or 'Error' in str(r['errors'])
assert len(set(r['seed'] for r in log))==250
print('camera delta, assumed delta (mm),', *tasks,'total out of 250')
for a,b in plan:
    sub=[r for r in log if r['camera_delta_mm']==a and r['policy_delta_mm']==b]
    ns=[sum(x['ok'] for x in sub if x['task']==t) for t in tasks]
    assert len(sub)==250 and all(sum(x['task']==t for x in sub)==50 for t in tasks)
    print(a,b,*ns, sum(ns),f'({sum(ns)*100/250:g}%)')
    print(' Error flags (multiple possible):', Counter(e for r in sub for e in r['errors']))
    print(' Median final-window worst position error, mm:',[round(median(x['worst'][0]*1000 for x in sub if x['task']==t and 'worst' in x),3) for t in tasks])
if len(sys.argv)>2:
    root=Path(sys.argv[2])
    assert len(p['files'])==22
    for name,h in p['files'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name
    print('All 22 benchmark files match.')
