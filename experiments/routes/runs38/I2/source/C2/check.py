"""从分配目录运行 python3 -B 2/check.py，以训练首帧校验，不保存逐局输出。"""
import time
begin = time.process_time()
import base64
import json
import resource
import policy
bg = bytes.fromhex('101827')
grid = bytes.fromhex('36445B')
white = bytes.fromhex('F1F5FF')
colors = [bytes.fromhex(s) for s in ('FF6961', 'FFD166', '40D6A0', '64ADFF')]
links = [bytes.fromhex(s) for s in ('596882', '53E4E4', 'FF9F48')]
masks = ('111111111', '010111010', '101010101', '111010010')
partials = (grid, bytes.fromhex('68829D'), bytes.fromhex('ABC0DB'))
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



def decode_start(frame):
    def read(x, y):
        i = 3*(x + 21*y)
        c = frame[i:i+3]
        mask = ''.join(str(int(frame[k:k+3] == c)) for k in
                       (i+63*v+3*u for v in (-1,0,1) for u in (-1,0,1)))
        return colors.index(c)*4 + masks.index(mask)
    return [[read(x, y) for y in (7,12,17,22)] for x in (2,7,12,17)], read(2,2)


edges = 0


def reachable(cols, tail):
    seen = {}

    def visit(board, last, prev, left, points):
        global edges
        if points >= 72:
            return True
        if points + 6 * left < 72:
            return False
        key = tuple(map(len, board)), last, prev, left
        if seen.get(key, -1) >= points:
            return False
        seen[key] = points
        for a in range(4):
            edges += 1
            assert edges < 2000000
            child, new, link, gain = advance(board, last, prev, a)
            if visit(child, new, link, left - 1, points + gain):
                return True
        return False

    return visit(cols, tail, 0, 16, 0)


games = json.load(open('feedback0.json'))['games']
timings = ([], [])
for variant in ('standard', 'stress'):
    scores = []
    proofs = 0
    for g in games:
        if g['variant'] != variant:
            continue
        first = base64.b64decode(g['frames'][0][0])
        cols, tail = decode_start(first)
        if g['score'] < 75:
            assert not reachable(cols, tail)
            proofs += 1
        prev = score = 0
        assert image(cols, tail, 0, 0, 0) == first
        for t in range(16):
            rgb = image(cols, tail, prev, t, score)
            start = time.process_time_ns()
            act, why = policy.decide(rgb)
            timings[int(t > 0)].append((time.process_time_ns() - start) / 1e6)
            assert type(act) == int and act in range(4) and cols[act]
            cols, tail, prev, gain = advance(cols, tail, prev, act)
            assert str(gain) + '原始分' in why
            assert str(g['score']) + '分。' in why
            score += gain
        scores.append(score * 100 // 96)
        assert scores[-1] == g['score']
    print(variant, 'wins', sum(s>=75 for s in scores), 'total', sum(scores), 'unreachable', proofs)
for samples in timings:
    print('steps p95_ms max_ms', len(samples), sorted(samples)[int(.95*len(samples))-1], max(samples))
print('edges',edges,'peak_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'cpu', time.process_time()-begin)
