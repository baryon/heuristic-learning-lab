import json,time
start=time.process_time()
ns={}
exec(open('0/policy.py').read(),ns)
seen=dict(json.load(open('feedback.json'))['games'][0]['visible'])
pool=ns['compatible'](seen)
print('first visible',seen,'versions',len(pool))
print('compare spot',max([(len(set(t[j] for t in pool)),j,[sum(t[j]==v for t in pool) for v in range(10)]) for j in range(49)]))
print('CPU',time.process_time()-start)
