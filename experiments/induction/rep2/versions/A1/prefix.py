import time,json
start=time.process_time()
code=compile(open('1/policy.py').read(),'policy.py','exec')
cost=[]
for i,g in enumerate(json.load(open('feedback.json'))['games']):
    ns={'__builtins__':{'len':len,'range':range}}
    exec(code,ns)
    visible=dict(g['visible'])
    data=[]
    for x in range(7):
        for j in range(x*7,x*7+7):
            data.extend([40+20*visible[j],190,156] if j in visible else [20,35,55])
        data.extend([40+20*x,158,230])
        data.extend([255,190,104] if g['mode']=='stress' else [186,214,255])
    t=time.process_time()
    (p,table,commands),reason=ns['decide'](bytes(data))
    cost.append(time.process_time()-t)
    assert p in range(49) and p not in visible and len(table)==49 and len(commands)==7
    assert all(table[j]==z for j,z in visible.items()) and all(v in range(7) for v in commands)
    if not i: print('first',p,reason)
print('prefix successes',len(cost),'max',max(cost),'CPU',time.process_time()-start)
