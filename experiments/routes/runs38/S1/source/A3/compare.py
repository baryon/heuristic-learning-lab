"""按公开规则复播两档已有训练序列。只输出聚合指标。"""
import time
start=time.process_time()
from evaluate import moves, frame
import base64, json, policy, resource, sys
f=json.load(open('../feedback2.json'))
for mode in ('stress','standard'):
    count=win=total=gain=loss=0
    times=[]
    for g in f['games']:
        if g['variant']!=mode:continue
        count += 1
        policy._moves.cache_clear()
        policy._tail.cache_clear()
        for key in ("_gains","_raw_tail","_distribution","_kernel","_second","_suffix","_blocks"):
            getattr(policy,key).cache_clear()
        cd=(0,)*4
        score=0
        for t,(raw,*_) in enumerate(g['frames']):
            rgb=bytearray(base64.b64decode(raw))
            for j,c in enumerate(cd):
                rgb[j*60:j*60+12]=bytes.fromhex('F25F5C')*c+bytes.fromhex('101B30')*(4-c)
            rgb[300:]=bytes.fromhex('61D995')*score+bytes.fromhex('101B30')*(100-score)
            tick=time.process_time()
            a,_=policy.decide(bytes(rgb))
            times.append(1000*(time.process_time()-tick))
            cd=dict(moves(cd))[a]
            if a:
                score += rgb[60*a-45:60*a-30].count(255)
        gain += score>=76>g['score']
        loss += g['score']>=76>score
        win += score>=76
        total += score
    print(mode,count,win,total,'gain,loss',gain,loss,'steps',len(times),'p95,max ms',sorted(times)[int(.95*len(times))],max(times),flush=True)
print('CPU',time.process_time()-start,'peak',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
