"""公开规则独立核对，运行 python3 -B 0/check.py。只输出汇总统计。"""
from time import process_time
start = process_time()
from random import Random
import policy

edges = replay = reference = 0
# 在测试进程统计搜索后继。策略用四元组列出同一状态的四个动作。
def counted_enumerate(values):
    global edges
    if type(values) is tuple and len(values) == 4:
        edges += 4
    return enumerate(values)

policy.enumerate = counted_enumerate
rng = Random(127)
empty = bytes((32,44,64))
pin = bytes((255,180,60))
hole = bytes((70,214,208))
on = bytes((240,244,255))
off = bytes((80,92,112))


def render(rows, goals, r):
    m = []
    for row, target in zip(rows, goals):
        m.extend(pin if x in row else empty for x in range(10))
        m.extend(hole if x in target else empty for x in range(10))
    for y in range(2):
        m.extend(on if y*7+x<r else off for x in range(7))
        m.extend([bytes(3)]*3)
    return b''.join(m)


def rotate(s, d):
    return frozenset((x + d) % 10 for x in s)


def advance(state, a):
    if a == 4:
        return state
    rows = list(state)
    rows[a] = rotate(state[a],1)
    if 9 in state[a]:
        j = (a+1)%4
        rows[j] = rotate(state[j],1)
    return tuple(rows)


def value(rows, goals):
    return sum(len(r & g) for r,g in zip(rows,goals))


def optimal(rows, goals, left):
    global reference
    if left <= 5:
        # 短局做含空等的完全枚举。
        def visit(s, remaining):
            global reference
            if remaining == 0:
                return value(s,goals)
            reference += 5
            return max(visit(advance(s,a), remaining-1) for a in range(5))
        return visit(rows,left)
    # 长局用实际凸钉位置作键，按到达层枚举，不用十进制编码。
    visited = {rows}
    layer = {rows}
    for _ in range(left):
        reference += 4 * len(layer)
        layer = {advance(s, a) for s in layer for a in range(4)} - visited
        visited.update(layer)
    return max(value(s, goals) for s in visited)


first = []
later = []


def play(rows, goals, left):
    global replay
    expected = optimal(rows,goals,left)
    for r in range(left,0,-1):
        data = render(rows,goals,r)
        assert len(data) == 300
        if r<left:
            assert policy._plan[-1][:2] == (r,data[:240:3])
        t = process_time()
        action,reason = policy.decide(data)
        (first if r==left else later).append(process_time()-t)
        assert type(action) == int and 0 <= action <= 4 and reason
        rows = advance(rows,action)
        replay += 1
    assert not policy._plan
    actual = value(rows,goals)
    assert actual == expected
    return actual


try:
    for n in range(24):
        rows = tuple(frozenset(rng.sample(range(10),3)) for _ in range(4))
        goals = tuple(rotate(row, rng.randrange(2 if n%2 else 0, 10)) for row in rows)
        play(rows, goals, n % 5 + 1 if n<12 else 14)
    play(rows,rows,14)
    print('passed',len(first))
finally:
    print('edges',edges,'reference',reference,'replay',replay,'total',edges+reference+replay)
    print('CPU seconds',process_time()-start,'max first',max(first,default=0),'max later',max(later,default=0))
