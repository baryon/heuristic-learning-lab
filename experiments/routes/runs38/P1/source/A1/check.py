"""在反馈初帧上按公开规则重放独立候选，保留汇总。"""
import time
t = time.process_time()
import base64
import json
import resource
import sys
import statistics
from collections import Counter
import policy

edges = steps = plans = 0
first = []
later = []
results = Counter()
def profile(frame, event, arg):
    global plans, edges
    if event == 'return' and frame.f_code == policy._solve.__code__:
        plans += 1
        values = frame.f_locals
        layers = values['layers']
        edges += sum(layer.bit_count() * 4 for layer in layers[:-1])
        if len(layers) <= values['count'] and not values['seen'] & values['groups'][12]:
            edges += layers[-1].bit_count() * 4


def replay(g):
    global steps
    rgb = bytearray(base64.b64decode(g['frames'][0][0]))
    policy._next.clear()
    for r in range(14, 0, -1):
        sys.setprofile(profile)
        ts = time.perf_counter()
        act, reason = policy.decide(bytes(rgb))
        (first if r == 14 else later).append((time.perf_counter() - ts)*1000)
        sys.setprofile(None)
        assert type(act) is int and act in range(5) and isinstance(reason, str)
        assert len(json.dumps([act, reason]).encode()) < 8192
        steps += 1
        if act < 4:
            p = act * 60
            rows = [p]
            if rgb[p+27] == 255:
                rows.append((p + 60) % 240)
            for offset in rows:
                strip = rgb[offset:offset+30]
                rgb[offset:offset+30] = strip[-3:] + strip[:-3]
        slot = 240 + (r-1)//7 * 30 + (r-1)%7 * 3
        rgb[slot:slot+3] = bytes((80,92,112))
    hits = sum(rgb[p+3*x] == 255 and rgb[p+30+3*x] == 70
               for p in range(0,240,60) for x in range(10))
    return hits*100//12


try:
    games = json.load(open('feedback0.json'))['games']
    for game in sorted(games, key=lambda g: g['status'] != 'lost'):
        if edges > 1360000:
            break
        score = replay(game)
        results[(game['variant'],score-game['score'])] += 1
    assert len(first) == plans
finally:
    print(results)
    print('cpu', time.process_time() - t, 'steps', steps, 'edges', edges, 'plans', plans)
    if first and later:
        print('first median max /later max ms', statistics.median(first), max(first), max(later))
    print('peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
