"""根据反馈首帧复现状态，独立执行新策略的动作，仅汇总。"""
import time
start = time.process_time()
import json
import base64
import resource
import policy

edges = steps = calls = 0
first, later = [], []
original = policy._expand


def counted(front, trigger):
    global edges
    edges += 4*front.bit_count()
    return original(front, trigger)


policy._expand = counted


def play(game):
    global steps, calls
    raw = bytearray(base64.b64decode(game["frames"][0][0]))
    rows = [{x for x in range(10) if raw[30*y+3*x] == color}
            for y, color in enumerate([255,70]*4)]
    moves, target = rows[::2], rows[1::2]
    for t in range(14):
        for i, row in enumerate(moves):
            for x in range(10):
                p = 60*i+3*x
                raw[p:p+3] = bytes((255,180,60) if x in row else (32,44,64))
        rgb = bytes(raw)
        before = time.perf_counter_ns()
        calls += 1
        a, why = policy.decide(rgb)
        (first if t == 0 else later).append((time.perf_counter_ns()-before)/1000)
        assert type(a) is int and 0 <= a <= 4 and len(json.dumps([a, why]).encode()) < 8192
        steps += 1
        if a != 4:
            acting = [a]
            if 9 in moves[a]:
                acting.append((a+1)%4)
            for i in acting:
                moves[i] = {(x+1)%10 for x in moves[i]}
        pos = 13-t
        p = 240 + 30*(pos//7) + 3*(pos%7)
        raw[p:p+3] = bytes((80,92,112))
    k = sum(len(a & b) for a, b in zip(moves, target))
    assert k == policy._total
    return 100*k//12


try:
    data = json.load(open("../feedback0.json"))
    summary = {}
    for game in data['games']:
        if edges+steps+40014 > 1500000:
            break
        score = play(game)
        row = summary.setdefault(game['variant'], [0]*4)
        row[0] += 1
        row[1] += score>=91
        row[2] += score
        row[3] += score != game["score"]
    print('games wins sum different', summary)
    for times in first, later:
        print('us P95 max', sorted(times)[(95*len(times)-1)//100], max(times))
    print('peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
finally:
    print('calls', calls, 'steps', steps, 'edges', edges, 'total', edges+steps, 'cpu', time.process_time()-start)
