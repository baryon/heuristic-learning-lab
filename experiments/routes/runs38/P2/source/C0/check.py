"""用集合而非位串独立转移。短程穷举含空等，完整局核验预报及动作。
运行方式为在 0 目录下执行 python3 -B check.py。只输出汇总数据。
"""
import time

begin = time.process_time()
import json
import random
import resource
import policy

rng = random.Random(916252)
edges = transfers = calls = 0
first, later = [], []
moves = policy._moves


def counted(state, rotate):
    global edges
    edges += 4
    return moves(state, rotate)


policy._moves = counted


def shift(row, n):
    return frozenset((x+n) % 10 for x in row)


def sample(stress):
    start = [frozenset(rng.sample(range(10), 3)) for _ in range(4)]
    goal = [shift(row, rng.randrange(2 if stress else 0, 10)) for row in start]
    return start, goal


def frame(state, goal, left):
    data = bytearray()
    for row, template in zip(state, goal):
        for items, color in [(row, (255,180,60)), (template, (70,214,208))]:
            for x in range(10):
                data.extend(color if x in items else (32,44,64))
    for y in range(2):
        for x in range(7):
            data.extend((240,244,255) if 7*y + x < left else (80,92,112))
        data.extend(bytes(9))
    assert len(data) == 300
    return bytes(data)


def apply(state, a):
    global transfers
    transfers += 1
    out = state.copy()
    if a != 4:
        out[a] = shift(state[a], 1)
        if 9 in state[a]:
            b = (a+1)%4
            out[b] = shift(state[b], 1)
    return out


def score(state, goal):
    return sum(len(x & y) for x, y in zip(state, goal))


def exhaustive(state, goal, left):
    if left == 0:
        return score(state, goal)
    return max(exhaustive(apply(state, a), goal, left-1) for a in range(5))


def play(state, goal, turns):
    global calls
    for r in range(turns, 0, -1):
        rgb = frame(state, goal, r)
        t0 = time.perf_counter_ns()
        calls += 1
        pair = policy.decide(rgb)
        (first if r == turns else later).append((time.perf_counter_ns() - t0)/1000)
        a, reason = pair
        assert type(a) is int and 0 <= a <= 4
        assert isinstance(reason, str) and len(json.dumps(pair).encode()) < 8192
        if r == turns:
            k = policy._final_hits
        assert policy._final_hits == k
        state = apply(state, a)
    assert score(state, goal) == k
    return k


try:
    # 相邻花带都处于触发位置，验证 3→0 联动且不会连锁。
    start = [frozenset((0,4,9))] * 4
    goal = apply(start, 3)
    assert play(start, goal, 1) == 12
    assert play(start, start, 14) == 12
    for _ in range(8):
        state, target = sample(True)
        assert play(state, target, 5) == exhaustive(state, target, 5)
    for stress in (False, True):
        scores = [play(*sample(stress), 14) for _ in range(12)]
        print("stress" if stress else "standard", "wins", sum(k >= 11 for k in scores),
              "of", len(scores), "mean", sum(k*100//12 for k in scores)/len(scores))
    for costs in (first, later):
        print("us p95, max", sorted(costs)[(len(costs)*95 - 1)//100], max(costs))
    print("RSS KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
finally:
    print("calls", calls, "transitions", transfers, "search edges", edges,
          "total", transfers + edges, "cpu", time.process_time()-begin)
