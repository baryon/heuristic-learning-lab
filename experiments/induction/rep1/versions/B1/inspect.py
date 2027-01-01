import json,time
start=time.process_time()
parent={}
exec(open('0/policy.py').read(),parent)
record=json.load(open('feedback.json'))
for idx,count in [(5,8),(0,9),(1,9)]:
    game=record['games'][idx]
    samples=game['visible'][:count]
    candidates,ok=parent['compatible'](dict(samples))
    print('game',idx,'after',count,'measured','size',len(candidates))
    for table in candidates:
        print(*[''.join(str(x) for x in table[j:j+7]) for j in range(0,49,7)])
print('cpu',time.process_time()-start)
