"""T43 探索性补测，Python 3.10+，只用标准库。在可信的 heuristic-learning-lab 根目录执行。

python3 -ISB docs/audits/T38-T44/hl_second_event.py
对应 GitHub 提交 a22187df67cdf7f7d5111f67d90925cae3d1592d。无网络，不写仓库。
复用原 400 台模拟设备，按设备配对。并非新盲测，未评估真实硬件。
N 为原表，K 为已有的光带平移，X 为已有的缺口或叠峰。N→K→N 表示恢复原表。
先核对原协议，再在 t=5 至 11 插入另一种状态。t=12 至 27 计分，t=28 原裁判终局。
检查能否恢复整张表以及控制至少命中 6/7 行。每局初始化全新策略命名空间。
另做事后诊断。仅在第 12 次读数到达时清除一次 spent 标记，这是利用真实切换时刻的对照，不能作为上线方案。
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
from statistics import mean

ROOT = Path.cwd()
LAB = ROOT / 'experiments/probe'


def checked(path, sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f'Unexpected contents: {path}')
    return data


def load_module(data, name):
    env = {'__name__': name}
    exec(data, env)
    return env


policy = checked(ROOT / '.agents/skills/play-paper-probe/scripts/policy.py',
                 'a0100e5cfe02d0307789a8c71c9ac18c8e317e8bcda2202d1a0e37aa4fe3bd3e')
driver = compile(policy, 'policy.py', 'exec')
judge = load_module(checked(LAB / 'task/judge.py',
                    '442e286cc1bc1776a5a01c763fc1f24ab29d37218fb9a5f90422a086820bf71c'), 'judge')
devices = json.loads(checked(LAB / 'devices.json',
                     'ae1351b815f4d94770ad850d048f8c31c78d7bf6451c9a469b21d6e328843002'))
original = json.loads(checked(LAB / 'summary.json',
                      '4e5160ea964bae684373e4232f9925a89305370e07a69bc4dab7c7f5104c9b69'))
PAIRS = [('NN', 'KN'), ('NK', 'XK'), ('NX', 'KX')]


def episode(d, prefix, end, start, rearm=False):
    # The judge samples the next observation inside step(). Only its true
    # schedule changes. Both sides use the same RGB encoder and scored target.
    tables = {'N': d['old'], 'K': d['K'], 'X': d['X']}
    target = tables[end]
    spec = dict(d, start=1)
    game = judge['Adoption'](spec, 'K')
    agent = load_module(driver, 'policy')
    points = 0
    answer = {}
    for tick in range(29):
        if rearm and tick == start:
            # Diagnostic only. The time of the second change is privileged.
            agent['spent'] = False
        act, _ = agent['decide'](game.image())
        if tick == start - 1:
            answer['spent_before'] = int(agent['spent'])
        if start <= tick < start + 16:
            hits = judge['hits'](target, d['goals'], act[2])
            points += 100 * hits // 7
            if tick == start + 15:
                answer.update(correct16=int(act[1] == target), win16=int(hits >= 6),
                              proposal16=int(act[8] == target), score=points)
        # No extra observation or restart when the underlying table changes.
        t = tick + 1
        spec['K'] = target if t >= start else tables[prefix] if t >= 5 else d['old']
        game.step(act)
    if game.status not in ('won', 'lost') or len(game.obs) != 28:
        raise ValueError('Incomplete episode')
    answer['terminal_win'] = int(game.status == 'won')
    answer['terminal_table'] = int(act[1] == target)
    return answer


def run(d):
    row = {'orig_' + mode: episode(d, 'N', mode, d['start']) for mode in 'NKX'}
    for a, b in PAIRS:
        for tag in (a, b):
            row[tag] = episode(d, tag[0], tag[1], 12)
        row[b + '_rearm'] = episode(d, b[0], b[1], 12, rearm=True)
    return row


def effect(rows, a, b, key):
    delta = [r[b][key] - r[a][key] for r in rows]
    return dict(added=sum(x > 0 for x in delta), lost=sum(x < 0 for x in delta),
                same=delta.count(0), mean_delta=mean(delta))


if __name__ == '__main__':
    if len(devices) != 400 or len({tuple(d['old']) for d in devices}) != 400:
        raise ValueError('Device mismatch')
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run, devices, chunksize=4))
    scores = {k: {name: (mean if name == 'score' else sum)(r[k][name] for r in rows)
                  for name in rows[0][k]} for k in rows[0]}
    for m in 'NKX':
        for k in ('score', 'correct16', 'proposal16', 'win16'):
            if scores['orig_' + m][k] != original[m]['T'][k]:
                raise ValueError((m, k, scores['orig_' + m], original[m]['T'][k]))
    differences = {b + '_minus_' + a: {key: effect(rows, a, b, key)
                                     for key in ('correct16', 'win16', 'score', 'terminal_win')}
                   for a, b in PAIRS}
    diagnostics = {b + '_rearm_minus_' + b: {key: effect(rows, b, b + '_rearm', key)
                                   for key in ('correct16', 'win16', 'score', 'terminal_win')}
                   for a, b in PAIRS}
    print(json.dumps(dict(diagnostic_only=diagnostics, devices=len(rows), episodes=len(rows) * len(scores),
                     original_checks='passed', scores=scores, differences=differences),
                     indent=2, sort_keys=True))
