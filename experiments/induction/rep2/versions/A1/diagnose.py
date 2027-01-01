import json,time,math
start=time.process_time()
rows=json.load(open('feedback.json'))['games']
print('NameError',sum(row['decisions']==[[None,'NameError']] for row in rows))
ns={}
exec(open('0/policy.py').read(),ns)
first=dict(rows[0]['visible'])
pool=ns['compatible'](first)
print('first',first,'survivors',len(pool))
try:ns['prediction'](pool,[j for j in range(49) if j not in first])
except NameError as e:print('missing preload:',str(e))
print('nonempty',sum(bool(ns['compatible'](dict(row['visible']))) and bool(ns['_remaining']) for row in rows))
print('CPU',time.process_time()-start)
