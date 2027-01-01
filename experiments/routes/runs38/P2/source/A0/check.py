"""独立随机自检。仅汇总，不保存逐局记录。"""
import time
start = time.process_time()
import json
import random
import resource
import sys

import policy

rng = random.Random(42861)
decisions = search_edges = oracle_edges = 0
first, later = [], []
peg, hole, empty = (255,180,60), (70,214,208), (32,44,64)
on, off, dark = (240,244,255), (80,92,112), (0,0,0)


def profile(frame, event, arg):
    # 每一展开的点同时计算 4 个偏移。用返回时的层和未访问标记作保守核算。
    global search_edges
    if event == "return" and frame.f_code is policy._search.__code__ and arg:
        f = frame.f_locals
        layer = f["layer"]
        best, hits, previous, moves = arg
        expanded = len(previous) - previous.count(-1) - len(layer)
        if hits == 12 and best != 0:
            expanded += layer.index(f["pos"]) + 1 - len(f["following"])
        assert 0 <= expanded <= 10000
        search_edges += expanded * 4


def frame_bytes(rows, targets, left):
    buf = bytearray()
    for band, holes in zip(rows, targets):
        for row, color in ((band, peg), (holes, hole)):
            for x in range(10):
                buf.extend(color if x in row else empty)
    for j in range(14):
        buf.extend(on if j < left else off)
        if j % 7 == 6:
            buf.extend(dark * 3)
    assert len(buf) == 300
    return bytes(buf)


def shift(row, d=1):
    return frozenset((x+d) % 10 for x in row)


def step(rows, action):
    if action == 4:
        return rows
    new = list(rows)
    new[action] = shift(rows[action])
    if 9 in rows[action]:
        j = (action+1) % 4
        new[j] = shift(rows[j])
    return tuple(new)


def score(rows, targets):
    return sum(len(r & t) for r,t in zip(rows, targets))


def oracle(rows, targets, left):
    global oracle_edges
    if left == 0:
        return score(rows, targets)
    oracle_edges += 5
    return max(oracle(step(rows, a), targets, left-1) for a in range(5))


def play(rows, targets, limit):
    global decisions
    policy._pending.clear()
    for left in range(limit, 0, -1):
        data = frame_bytes(rows, targets, left)
        if left != limit:
            assert policy._pending[-1][:2] == (tuple(data[i:i+30:3] for i in range(0,240,60)),
                                               tuple(data[i:i+30:3] for i in range(30,240,60)))
        t = time.perf_counter_ns()
        a, reason = policy.decide(data)
        (first if left == limit else later).append((time.perf_counter_ns()-t)/1000)
        decisions += 1
        assert type(a) == int and a in range(5) and isinstance(reason, str) and reason
        assert len(json.dumps((a, reason)).encode()) < 8192
        rows = step(rows, a)
    return score(rows, targets)


def draw(min_d):
    rows = tuple(frozenset(rng.sample(range(10), 3)) for _ in range(4))
    targets = tuple(shift(row, rng.randrange(min_d, 10)) for row in rows)
    return rows, targets


sys.setprofile(profile)
for min_d, n in ((2,20),(0,8)):
    results = [play(*draw(min_d), 14) for _ in range(n)]
    print("d_min", min_d, "games", n, "wins", sum(h>=11 for h in results),
          "mean score", sum(h*100//12 for h in results)/n)
for _ in range(8):
    rows, targets = draw(0)
    assert play(rows, targets, 5) == oracle(rows, targets, 5)
rows = tuple(frozenset([0,i+2,9]) for i in range(4))
assert play(rows, rows, 14) == 12
targets = (shift(rows[0]), rows[1], rows[2], shift(rows[3]))
assert play(rows, targets, 1) == 12
sys.setprofile(None)
print("decisions", decisions, "search_edges", search_edges, "oracle_edges", oracle_edges)
print("total", decisions+search_edges+oracle_edges)
print("max first/later us (profiled)", max(first), max(later))
print("peak KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print("cpu",time.process_time()-start)
