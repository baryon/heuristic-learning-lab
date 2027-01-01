"""在 1/ 下运行 python3 -B verify.py。按公开分布独立抽样，比较新版本与父版。"""
import time
start = time.process_time()
import random
import policy
from itertools import product

baseline = {}
with open('../0/policy.py') as f:
    exec(compile(f.read(), 'baseline.py', 'exec'), baseline)
rng = random.Random(14295)
steps = 0


def check_integral():
    # 不生成对局，直接枚举离散分布作算术校验，包括并列、缺行、等候。
    for k in range(5):
        rows = [sorted(rng.randrange(0, 15) for _ in range(5)) for _ in range(k)]
        for wait in (0, 6, 15):
            def utility(vals):
                return max([wait] + [r[v] for r, v in zip(rows, vals)])
            independent = sum(utility(v) for v in product(range(5), repeat=4))
            common = sum(utility((v,)*4) for v in range(5))
            assert policy.integrate(wait, rows, False) == 4*independent
            assert policy.integrate(wait, rows, True) == 3*independent + 125*common


def draw(stress):
    if stress and not rng.randrange(4):
        return [rng.randint(1, 5)]*4
    return [rng.randint(1, 5) for _ in range(4)]


def paint(stress, turn, points, cooldowns, schedule):
    dark = bytes.fromhex('101B30')
    def bar(color, span, val):
        return bytes.fromhex(color)*val + dark*(span-val)
    rgb = b''
    for i, cd in enumerate(cooldowns):
        rgb += bar('F25F5C', 4, cd)
        rgb += bytes.fromhex('BC83FA' if stress else 'FAFAFA')
        for t, color in enumerate(('FFD166', '3ED9D0', '609AF8')):
            rgb += bar(color, 5, schedule[turn+t][i] if turn+t < 20 else 0)
    rgb += bar('FAFAFA', 20, turn) + bar('61D995', 100, points)
    assert len(rgb) == 600
    return rgb


def game(fn, stress, schedule, costs=None):
    global steps
    ready = [0]*4
    points = 0
    for turn in range(20):
        cooldowns = [max(0, t-turn) for t in ready]
        rgb = paint(stress, turn, points, cooldowns, schedule)
        start_step = time.process_time_ns()
        move, reason = fn(rgb)
        elapsed = time.process_time_ns() - start_step
        steps += 1
        if costs is not None:
            costs[turn].append(elapsed)
        assert type(move) is int and 0 <= move <= 4
        assert reason and isinstance(reason, str)
        if move:
            i = move - 1
            assert turn >= ready[i]
            points += schedule[turn][i]
            ready[i] = turn + move + 1
    return points


def compare(stress, count):
    costs = [[] for _ in range(20)]
    wins = [0, 0]
    sums = [0, 0]
    for trial in range(count):
        for f in (policy.moves, policy.mean, policy.goal):
            f.cache_clear()
        schedule = [draw(stress) for _ in range(20)]
        pair = game(baseline['decide'], stress, schedule), game(policy.decide, stress, schedule, costs)
        for j, val in enumerate(pair):
            wins[j] += int(val >= 76)
            sums[j] += val
    print('stress' if stress else 'standard', count, 'wins', wins, 'averages', [v/count for v in sums])
    for label, raw in (('first', costs[0]), ('later', sum(costs[1:], [])), ('all', sum(costs, []))):
        raw.sort()
        print(label, 'p95 and max ms', raw[(len(raw)*95-1)//100]/1e6, raw[-1]/1e6)


try:
    check_integral()
    compare(True, 320)
    compare(False, 80)
finally:
    print('sim_steps', steps, 'cpu', time.process_time()-start)
