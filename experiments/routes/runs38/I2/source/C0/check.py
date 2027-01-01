"""从分配的目录执行 python3 -B 0/check.py。按题面自制盘面，只输出汇总。"""
import time
begin = time.process_time()
import json
import random
import resource
import sys
import policy

sys.path.insert(0, '.')
import baseline

rng = random.Random(314159265)
bg = bytes.fromhex('101827')
grid = bytes.fromhex('36445B')
white = bytes.fromhex('F1F5FF')
colors = [bytes.fromhex(s) for s in ('FF6961', 'FFD166', '40D6A0', '64ADFF')]
links = [bytes.fromhex(s) for s in ('596882', '53E4E4', 'FF9F48')]
masks = ('111111111', '010111010', '101010101', '111010010')
partials = (grid, bytes.fromhex('68829D'), bytes.fromhex('ABC0DB'))
full_steps = brute_edges = short_decisions = 0
times = []
sizes = []


def image(cols, tail, prev, turn, points):
    canvas = [[bg] * 21 for _ in range(30)]

    def draw(v, x, y):
        for n, bit in enumerate(masks[v % 4]):
            if bit == '1':
                canvas[y + n // 3 - 1][x + n % 3 - 1] = colors[v // 4]

    for y in range(5, 26):
        for x in range(21):
            if x % 5 == 0 or y % 5 == 0:
                canvas[y][x] = grid
    for c, col in enumerate(cols):
        for r, v in enumerate(col):
            draw(v, 2 + 5*c, 7 + 5*r)
    draw(tail, 2, 2)
    for y in range(1, 4):
        for x in range(16, 19):
            canvas[y][x] = links[prev]
    for i in range(16):
        canvas[26][2 + i] = white if i < turn else grid
        left = points - 6*i
        canvas[28][2 + i] = white if left >= 6 else partials[max(left, 0)//2]
    return b''.join(p for row in canvas for p in row)


def sample(stress):
    cols = [[] for _ in range(4)]
    for r in range(4):
        row = rng.sample(range(4), 2) * 2 if stress else list(range(4))
        rng.shuffle(row)
        for col, color in zip(cols, row):
            col.append(color * 4 + rng.randrange(4))
    return cols, rng.randrange(16)


def advance(cols, tail, prev, action):
    if not cols[action]:
        return cols, tail, prev, 0
    cols = list(cols)
    v = cols[action][0]
    cols[action] = cols[action][1:]
    if v != tail and v // 4 == tail // 4:
        method = 1
    elif v != tail and v % 4 == tail % 4:
        method = 2
    else:
        return cols, v, 0, 0
    return cols, v, method, 4 + 2 * int(prev != method)


def exhaustive(cols, tail, prev, n):
    global brute_edges
    if not n:
        return 0
    val = -1
    for action in range(4):
        brute_edges += 1
        after, v, new, gain = advance(cols, tail, prev, action)
        val = max(val, gain + exhaustive(after, v, new, n - 1))
    return val


def check_short():
    global short_decisions
    for n in range(2, 6):
        for prev in range(3):
            cols, tail = sample(True)
            cols = [[], cols[1][:1], cols[2][:2], cols[3][:n-2]]
            frame = image(cols, tail, prev, 16 - n, 0)
            act, msg = policy.decide(frame)
            short_decisions += 1
            expected = exhaustive(cols, tail, prev, n)
            after, v, new, gain = advance(cols, tail, prev, act)
            assert gain + exhaustive(after, v, new, n - 1) == expected
            assert str(expected) + '原始分' in msg


def check_decode():
    cols = [list(range(i, i + 4)) for i in range(0, 16, 4)]
    distinct = set()
    for v in range(16):
        decoded, tail, prev, left = policy._decode(image(cols, v, v % 3, v, 6*v))
        distinct.add(tail)
        assert decoded[v // 4][v % 4] == tail
        assert prev == v % 3 and left == 16 - v
    assert len(distinct) == 16
    for v in range(16):
        for w in range(16):
            cols2 = [[w], [], [], []]
            for prev in range(3):
                _, _, link, gain = advance(cols2, v, prev, 0)
                board, tail, old, left = policy._decode(image(cols2, v, prev, 15, 0))
                assert policy._best(board, (0,)*4, tail, old, left, {}) == (gain, 0, gain, link)


def game(cols, tail, fn):
    global full_steps
    points = prev = 0
    predicted = []
    for turn in range(16):
        frame = image(cols, tail, prev, turn, points)
        start = time.perf_counter_ns()
        action, msg = fn(frame)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        assert type(action) is int and 0 <= action < 4 and cols[action]
        assert len(json.dumps((action, msg))) < 8192
        cols, tail, prev, gain = advance(cols, tail, prev, action)
        full_steps += 1
        if fn == policy.decide:
            times.append(elapsed)
            assert str(gain) + '分，' in msg
            predicted.append(points + int(msg.split('再得')[1].split('原始分')[0]))
        points += gain
    assert all(points == total for total in predicted)
    return points * 100 // 96


check_decode()
check_short()
for variant in ('standard', 'stress'):
    ours = []
    greedy = []
    for k in range(30):
        cols, tail = sample(variant == 'stress')
        if k < 3:
            board, read_tail, old, left = policy._decode(image(cols, tail, 0, 0, 0))
            memory = {}
            policy._best(board, (0,)*4, read_tail, old, left, memory)
            sizes.append((len(memory), sum(sum(j < 4 for j in pos) for pos, _, _ in memory)))
            del memory
        greedy.append(game(cols, tail, baseline.decide))
        ours.append(game(cols, tail, policy.decide))
        assert ours[-1] >= greedy[-1]
    for key, scores in (('ours', ours), ('greedy', greedy)):
        print(variant, key, 'wins', sum(x >= 75 for x in scores), 'mean', sum(scores)/len(scores))
print('max first frame states/edges of six', max(n for n, e in sizes), max(e for n, e in sizes))
print('P95 ms', sorted(times)[int(len(times)*0.95)-1], 'max ms', max(times))
print('peak KiB with harness', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print('full_steps', full_steps, 'brute_edges', brute_edges, 'short_decisions', short_decisions)
print('cpu', time.process_time()-begin)
