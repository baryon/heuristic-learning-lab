"""按反馈回放和比较，只输出汇总。"""
import time
start = time.process_time()
import base64
import collections
import itertools
import json
import policy

def decode(rgb, x, y):
    i = 3*(x+21*y)
    color = rgb[i:i+3]
    pattern = tuple(rgb[i+d:i+d+3] == color for d in (-66,-63,-3))
    return color, pattern

def transitions(cols):
    # 每种进度的可达尾珠，恰为四列中进度非零者各自刚取出的珠子，去重。
    total = 0
    for p in itertools.product(range(5), repeat=4):
        tails = {col[k-1] for col,k in zip(cols,p) if k}
        total += max(1,len(tails)) * (4-p.count(4))
    return total

def run():
    global moves, edges
    games = json.load(open("../feedback0.json"))["games"]
    summary = collections.defaultdict(collections.Counter)
    timing = [[],[]]
    for game in games:
        rgb = base64.b64decode(game['frames'][0][0])
        tail = decode(rgb,2,2)
        cols = [[decode(rgb,x,y) for y in (7,12,17,22)] for x in (2,7,12,17)]
        edges += transitions(cols)
        prev = score = 0
        for t,(raw,expected,_) in enumerate(game["frames"]):
            rgb = base64.b64decode(raw)
            tick = time.perf_counter_ns()
            move,reason = policy.decide(rgb)
            timing[int(t>0)].append((time.perf_counter_ns()-tick)/1e6)
            moves += 1
            assert move == expected and reason and len(json.dumps([move,reason]))<8192
            bead = cols[move].pop(0)
            a,b = tail[0]==bead[0],tail[1]==bead[1]
            link = 0 if a==b else a+2*b
            if link:
                score += 4+2*(prev!=link)
            tail,prev = bead,link
        points = score*100//96
        assert points == game["score"]
        summary[game["variant"]].update(n=1,wins=int(points>=75),score=points)
    print(dict(summary))
    for samples in timing:
        print('ms p95,max',sorted(samples)[(len(samples)*95-1)//100],max(samples))

moves = edges = 0
try:
    run()
finally:
    print("moves, edges, cpu",moves,edges,time.process_time()-start)
