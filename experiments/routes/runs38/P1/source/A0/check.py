"""手写规则抽查，不读取主机数据。仅记录汇总。"""
import json
import random
import resource
import sys
import time
import policy

start = time.process_time()
rng = random.Random(62388)
steps = decisions = edges = plans = 0
first, later = [], []


def account(frame, event, arg):
    # 仅在开发测试中统计策略规划时展开的内部边数。
    global edges, plans
    if event == 'return' and frame.f_code is policy._plan.__code__:
        f = frame.f_locals
        n = len(f['prev']) - len(f['following']) - len(f['layer'])
        if f['depth'] < f['left']:
            if f['hits'] == 12:
                rotation = tuple(masks.index(terminal) for masks, terminal in zip(f['masks'], f['final']))
                n += f['layer'].index(rotation)
                if f['best'] not in f['layer'] and not hasattr(account, 'first_failure'):
                    assert f['node'] not in f['layer']
                    account.first_failure = True
                    print('previous_interruption',steps, decisions, edges + n*4, plans + 1)
            else:
                n += len(f['layer'])
        edges += n * 4
        plans += 1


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


def oracle(rows, goals, left):
    if left:
        return max(oracle(apply(rows, a), goals, left - 1) for a in range(5))
    return sum(len(row & goal) for row, goal in zip(rows, goals))


def check(rows, goals, limit):
    global decisions
    policy._pending.clear()
    expected = oracle(rows, goals, limit) if limit <= 5 else None
    for i in range(limit, 0, -1):
        rgb = render(rows, goals, i)
        sys.setprofile(account)
        t = time.perf_counter()
        a, reason = policy.decide(rgb)
        elapsed = 1000 * (time.perf_counter() - t)
        sys.setprofile(None)
        (first if i == limit else later).append(elapsed)
        assert type(a) is int and 0 <= a <= 4 and isinstance(reason, str)
        assert len(json.dumps([a, reason]).encode()) < 8192
        if expected is None:
            expected = next(iter(policy._pending.values()))[1]
        rows = apply(rows, a)
        decisions += 1
    assert oracle(rows, goals, 0) == expected


# 一步从第四条带联动第一条，第一条的凸钉不能触发二次联动。
sample = (frozenset((2, 6, 9)),) * 4
check(sample, (shifted(sample[0], 1), sample[1], sample[2], shifted(sample[3], 1)), 1)
check(sample, sample, 14)
for horizon in [2]*5 + [3]*7 + [4]*4 + [5] + [14]*32:
    rows = tuple(frozenset(rng.sample(range(10), 3)) for _ in range(4))
    low = rng.choice([0, 2])
    goals = tuple(shifted(row, rng.randrange(low, 10)) for row in rows)
    check(rows, goals, horizon)
assert plans == len(first)
print('cases', len(first), 'sim_steps', steps, 'decisions', decisions, 'internal_edges', edges)
print('max_ms', max(first), max(later), 'peak_kib', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print('cpu', time.process_time() - start)
