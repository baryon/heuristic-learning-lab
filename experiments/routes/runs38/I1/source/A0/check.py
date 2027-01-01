"""从版本目录运行。只输出汇总，不保留逐局数据。"""
import base64
from collections import Counter
import json
from math import ceil
import random
from time import process_time, perf_counter_ns

import policy


PALETTE = tuple(bytes.fromhex(s) for s in ('FF6961', 'FFD166', '40D6A0', '64ADFF'))
GLYPHS = ('111111111', '010111010', '101010101', '111010010')
LINKS = tuple(bytes.fromhex(s) for s in ('596882', '53E4E4', 'FF9F48'))
BG = bytes.fromhex('101827')
sim_steps = 0


def decode(rgb):
    def pixel(x, y):
        i = (21 * y + x) * 3
        return rgb[i:i + 3]

    def bead(x, y):
        color = pixel(x, y)
        if color == BG:
            return None
        glyph = ''.join('0' if pixel(a, b) == BG else '1'
                        for b in (y - 1, y, y + 1) for a in (x - 1, x, x + 1))
        return 4 * PALETTE.index(color) + GLYPHS.index(glyph)

    columns = [[bead(2 + 5 * c, 7 + 5 * r) for r in range(4)] for c in range(4)]
    board = tuple(tuple(x for x in col if x is not None) for col in columns)
    return board, bead(2, 2), LINKS.index(pixel(17, 2))


def internal(board, tail, previous):
    def item(i):
        return PALETTE[i // 4], tuple(c == '1' for c in GLYPHS[i % 4])
    return tuple(tuple(item(i) for i in col) for col in board), item(tail), previous


def advance(state, action):
    board, tail, previous = state
    nxt = board[action][0]
    link = 0
    if nxt != tail:
        if nxt // 4 == tail // 4:
            link = 1
        if nxt % 4 == tail % 4:
            link = 2
    gain = 0 if not link else (4 if link == previous else 6)
    return (board[:action] + (board[action][1:],) + board[action + 1:], nxt, link), gain


def render(original, state, step, score):
    board, tail, previous = state
    result = bytearray(original)

    def draw(x, y, i):
        for j in range(9):
            k = 3 * (21 * (y - 1 + j // 3) + x - 1 + j % 3)
            color = BG
            if (x, y) == (17, 2):
                color = LINKS[i]
            elif i is not None and GLYPHS[i % 4][j] == '1':
                color = PALETTE[i // 4]
            result[k:k + 3] = color

    draw(2, 2, tail)
    draw(17, 2, previous)
    for c, col in enumerate(board):
        for r in range(4):
            draw(2 + 5 * c, 7 + 5 * r, col[r] if r < len(col) else None)
    bars = tuple(bytes.fromhex(x) for x in ('36445B', '68829D', 'ABC0DB', 'F1F5FF'))
    for y, n in [(26, step * 3), (28, score // 2)]:
        for i in range(16):
            k = 3 * (21 * y + 2 + i)
            result[k:k + 3] = bars[min(3, max(0, n - 3 * i))]
    return bytes(result)


def brute_force(state):
    global sim_steps
    opt = 0
    for a, col in enumerate(state[0]):
        if col:
            sim_steps += 1
            after, points = advance(state, a)
            opt = max(opt, points + brute_force(after))
    return opt


def check_small():
    rng = random.Random(98714)
    for sizes in [(1, 1, 1, 1), (0, 2, 1, 2), (0, 0, 2, 4), (1, 1, 1, 2)]:
        for previous in range(3):
            board = tuple(tuple(rng.randrange(16) for _ in range(n)) for n in sizes)
            state = board, rng.randrange(16), previous
            plan = policy._plan(*internal(*state))
            assert plan[0] == brute_force(state)
    print('小盘模拟步', sim_steps)


def main():
    global sim_steps
    check_small()
    data = json.load(open('../base.json'))
    timing = [[], []]
    results = {v: Counter() for v in data['by']}
    for row in data['games']:
        first = base64.b64decode(row['frames'][0][0])
        position = origin = decode(first)
        raw = 0
        for step, (encoded, action, _) in enumerate(row['frames']):
            rgb = base64.b64decode(encoded)
            assert render(first, position, step, raw) == rgb
            assert policy._read(rgb) == internal(*position)
            position, gain = advance(position, action)
            raw += gain
        assert raw * 100 // 96 == row['score']
        assert (raw >= 72) == (row['status'] == 'won')

        position = origin
        raw = 0
        policy._expected = policy._path = None
        for step in range(16):
            rgb = render(first, position, step, raw)
            start = perf_counter_ns()
            action, reason = policy.decide(rgb)
            timing[bool(step)].append((perf_counter_ns() - start) / 1000)
            assert type(action) is int and 0 <= action <= 3 and position[0][action]
            assert type(reason) is str and len(json.dumps([action, reason])) < 8192
            sim_steps += 1
            position, gain = advance(position, action)
            raw += gain
            assert internal(*position) == policy._expected
            if not step:
                expected = raw + policy._path[0]
            assert expected == raw + policy._path[0]
        score = raw * 100 // 96
        assert score >= row['score']
        results[row['variant']].update(wins=int(score >= 75), score=score, improved=int(score > row['score']))
    print('配对模拟', results)
    for label, t in [('首步', timing[0]), ('后续', timing[1]), ('全程', sum(timing, []))]:
        print(label, 'P95、最大微秒', sorted(t)[ceil(.95 * len(t)) - 1], max(t))


if __name__ == '__main__':
    begin = process_time()
    try:
        main()
    finally:
        print('总模拟步数、CPU 秒', sim_steps, process_time() - begin)
