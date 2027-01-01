"""执行双向搜索策略，按集合独立转移动作。"""
import time
begin = time.process_time()
import json
import base64
import resource
import policy

counts = [0,0]
calls = steps = 0
first, later = [], []
next_layer = policy._next


def count(front, triggers, back):
    counts[back] += 4*front.bit_count()
    return next_layer(front, triggers, back)


policy._next = count


def play(game, turns):
    global calls, steps
    raw = bytearray(base64.b64decode(game["frames"][0][0]))
    rows = [{x for x in range(10) if raw[30*y+3*x] == color}
            for y, color in enumerate([255,70]*4)]
    moves, target = rows[::2], rows[1::2]
    for i in range(turns,14):
        p = 240 + 30*(i//7) + 3*(i%7)
        raw[p:p+3] = bytes((80,92,112))
    for t in range(turns):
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
        pos = turns-1-t
        p = 240 + 30*(pos//7) + 3*(pos%7)
        raw[p:p+3] = bytes((80,92,112))
    k = sum(len(a & b) for a, b in zip(moves, target))
    assert k == policy._hits
    return 100*k//12


try:
    data = json.load(open("../feedback0.json"))
    summary = {}
    # 每侧每个分数最多扩展一万个状态、每状态四条边。
    for game in data['games']:
        if sum(counts)+steps+560014 > 1400000:
            break
        score = play(game, 14)
        row = summary.setdefault(game['variant'], [0]*4)
        row[0] += 1
        row[1] += score>=91
        row[2] += score
        row[3] += score != game["score"]
    print('games wins sum different', summary)
    for turns in (1,5,9,13):
        if sum(counts)+steps+560014 <= 1400000:
            play(data['games'][0],turns)
    for times in first, later:
        print('us P95 max', sorted(times)[(95*len(times)-1)//100], max(times))
    print('peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
finally:
    print('calls', calls, 'steps', steps, 'edges', counts, 'total', sum(counts)+steps, 'cpu', time.process_time()-begin)
