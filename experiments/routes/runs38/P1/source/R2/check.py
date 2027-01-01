"""对照首版和新策略的全局终分，统计开发成本。"""
import time
start = time.process_time()
import importlib.util
import json
import random
import resource
import sys
from pathlib import Path
import policy

spec = importlib.util.spec_from_file_location('parent', Path(__file__).parents[1] / "0/policy.py")
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
def shifted(row, k):
    return frozenset((x + k) % 10 for x in row)


def apply(rows, a):
    global steps
    steps += 1
    if a == 4:
        return rows
    out = list(rows)
    out[a] = shifted(rows[a], 1)
    if 9 in rows[a]:
        b = (a + 1) % 4
        out[b] = shifted(rows[b], 1)
    return tuple(out)


def render(rows, goals, left):
    buf = bytearray(300)
    for i in range(4):
        for x in range(10):
            offset = i * 60 + 3 * x
            buf[offset:offset+3] = bytes((255,180,60) if x in rows[i] else (32,44,64))
            buf[offset+30:offset+33] = bytes((70,214,208) if x in goals[i] else (32,44,64))
    for i in range(14):
        offset = 240 + 30*(i//7) + 3*(i%7)
        buf[offset:offset+3] = bytes((240,244,255) if i < left else (80,92,112))
    return bytes(buf)


steps = 0
losses = [0, 0]
plans = [0, 0]
edges = [0, 0]
times = [[], []]
later = [[], []]


def account(frame, event, arg):
    if event != "return":
        return
    if frame.f_code is policy._possible.__code__:
        if arg:
            edges[1] += 4
    elif frame.f_code is policy._plan.__code__:
        f = frame.f_locals
        plans[1] += 1
        if f["left"] == 14 and f["hits"] < 11:
            losses[0] += 1
            if not any(f["first"][0, 0][k] + f["second"][0, 0][11 - k] <= 14 for k in (5, 6)):
                losses[1] += 1
    elif frame.f_code is parent._plan.__code__:
        f = frame.f_locals
        plans[0] += 1
        n = len(f['prev']) - len(f['following']) - len(f['layer'])
        if f['depth'] < f['left']:
            if f['hits'] == 12:
                target = tuple(row.index(final) for row, final in zip(f['masks'], f['final']))
                n += f['layer'].index(target)
            else:
                n += len(f['layer'])
        edges[0] += 4 * n


def one(rows, goals, left, idx):
    solver = (parent, policy)[idx]
    solver._pending.clear()
    for k in range(left, 0, -1):
        rgb = render(rows, goals, k)
        sys.setprofile(account)
        t = time.perf_counter()
        a, reason = solver.decide(rgb)
        elapsed = 1000 * (time.perf_counter() - t)
        sys.setprofile(None)
        (times if k == left else later)[idx].append(elapsed)
        assert type(a) is int and 0 <= a <= 4 and isinstance(reason, str)
        assert len(json.dumps([a, reason]).encode()) < 8192
        if k == left:
            expected = next(iter(solver._pending.values()))[1]
        rows = apply(rows, a)
    actual = sum(len(row & goal) for row, goal in zip(rows, goals))
    assert actual == expected
    return actual


def compare(rows, goals, left):
    assert one(rows, goals, left, 0) == one(rows, goals, left, 1)


rng = random.Random(6442)
sample = (frozenset((1, 6, 9)),) * 4
compare(sample, sample, 14)
compare(sample, (shifted(sample[0], 1), sample[1], sample[2], shifted(sample[3], 1)), 1)
for horizon in [2, 5, 7, 9] + [14] * 16:
    rows = tuple(frozenset(rng.sample(range(10), 3)) for _ in range(4))
    low = rng.choice([0, 2])
    goals = tuple(shifted(row, rng.randrange(low, 10)) for row in rows)
    compare(rows, goals, horizon)

print("losses,ruled_out", losses)
print('sim_steps', steps, 'plans', plans, 'edges', edges)
print('profiled_ms', [(sum(t)/len(t), max(t), max(l)) for t, l in zip(times, later)])
print('peak_kib', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print('cpu', time.process_time() - start)
