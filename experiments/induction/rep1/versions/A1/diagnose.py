import time
begin=time.process_time()
import json
feedback=json.load(open('feedback.json'))['games']
print(len(feedback),'failed games:',sum(g['decisions']==[[None,'NameError']] for g in feedback))
def frame(readings):
    data=[]
    for x in range(7):
        for y in range(7):
            k=x*7+y
            data.extend([40+readings[k]*20,190,156] if k in readings else [20,35,55])
        data.extend([40,158,230,255,190,104])
    return bytes(data)
d={}
exec(open('0/policy.py').read(),d)
cases=[len(d['matching'](g['visible'])) for g in feedback]
print('cases with 2+ fits', sum(n>=2 for n in cases),'range',min(cases),max(cases))
print('example',feedback[0],cases[0])
try: d['decide'](frame(dict(feedback[0]['visible'])))
except NameError as e: print('no injected math',e)
import math
d['math']=math
matched=d['matching'](feedback[0]['visible'])
p,t,_=d['decide'](frame(dict(feedback[0]['visible'])))[0]
print('with math',p,t[p], 'counts',[[r[p] for r in matched].count(v) for v in range(10)])
print('cpu_seconds',time.process_time()-begin)
