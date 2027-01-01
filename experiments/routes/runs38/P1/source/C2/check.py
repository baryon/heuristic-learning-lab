"""运行 python3 -B 2/check.py。按题面回放，只输出汇总。"""
from time import process_time
start = process_time()
from base64 import b64decode
from collections import Counter
import json
import policy

edges = replay = 0
stats = Counter()
times = []

def counted(values):
    global edges
    for index, item in enumerate(values):
        edges += 1
        assert edges < 1400000
        yield index, item


def play(g):
    global replay
    rgb = bytearray(b64decode(g["frames"][0][0]))
    for t in range(14):
        if t:
            assert policy._plan[-1][:2] == (14-t, rgb[:240:3])
        then = process_time()
        act, reason = policy.decide(bytes(rgb))
        if not t:
            times.append(process_time()-then)
        assert type(act) is int and 0 <= act <= 4 and reason
        replay += 1
        if act < 4:
            active = [act]
            if rgb[60*act+27] == 255:
                active.append((act+1)%4)
            for i in active:
                s = i*60
                rgb[s:s+30] = rgb[s+27:s+30] + rgb[s:s+27]
        j = 13-t
        index = 240 + (j//7)*30 + (j%7)*3
        rgb[index:index+3] = bytes((80,92,112))
    k = sum(rgb[i] == 255 and rgb[i+30] == 70
            for row in range(0,240,60) for i in range(row,row+30,3))
    assert not policy._plan
    stats["same"] += 100*k//12 == g["score"]
    stats["non_full"] += k<12



policy.enumerate = counted
try:
    for g in json.load(open('feedback0.json'))["games"]:
        play(g)
    print(stats)
finally:
    print('edges',edges,'replay',replay,'total',edges+replay,'cpu',process_time()-start)
    if times:
        print('P95',sorted(times)[(95*len(times)-1)//100])
