"""开发检查。仅读取基线记录，另算新策略轨迹，输出汇总。"""
import time
start = time.process_time()
import base64
import collections
import json
import sys
import policy

COLORS = tuple(bytes.fromhex(s) for s in ("FF6961", "FFD166", "40D6A0", "64ADFF"))
EMPTY = bytes.fromhex("101827")
SYMBOLS = ("111111111", "010111010", "101010101", "111010010")
MARKS = ("596882", "53E4E4", "FF9F48")
WHITE = "F1F5FF"
GRID = "36445B"
decisions = 0
search_calls = 0
brute_edges = 0
recorded = 0


def unpack(rgb, x, y):
    def pixel(a, b):
        p = 3 * (a + 21*b)
        return rgb[p:p+3]
    color = pixel(x, y)
    symbol = "".join("0" if pixel(a, b) == EMPTY else "1"
                     for b in range(y-1, y+2) for a in range(x-1, x+2))
    return COLORS.index(color), SYMBOLS.index(symbol)


def draw(stacks, tail, link, turn, score):
    pic = [EMPTY] * (21*30)
    def put(x, y, col):
        pic[y*21+x] = bytes.fromhex(col)
    def paint(x, y, bead):
        color, symbol = bead
        for k, b in enumerate(SYMBOLS[symbol]):
            if b == "1":
                pic[(y-1+k//3)*21+x-1+k%3] = COLORS[color]
    for y in range(5, 26):
        for x in range(21):
            if x%5 == 0 or y%5 == 0:
                put(x, y, GRID)
    for c, stack in enumerate(stacks):
        for r, bead in enumerate(stack):
            paint(2+5*c, 7+5*r, bead)
    paint(2, 2, tail)
    for y in range(1, 4):
        for x in range(16, 19):
            put(x, y, MARKS[link])
    for k in range(16):
        put(k+2, 26, WHITE if k < turn else GRID)
        left = score-6*k
        put(k+2, 28, WHITE if left >= 6 else ("68829D" if left == 2 else
                                         "ABC0DB" if left == 4 else GRID))
    return b"".join(pic)


def update(tail, prev, bead):
    same_c, same_s = [a == b for a, b in zip(tail, bead)]
    if same_c + same_s != 1:
        return 0, 0
    kind = 2 - int(same_c)
    return kind, 4 + 2*(prev != kind)


def brute(cols, tail, prev):
    global brute_edges
    result = 0
    for c, col in enumerate(cols):
        if col:
            brute_edges += 1
            bead = col[0]
            link, gain = update(tail, prev, bead)
            rest = cols[:c] + [col[1:]] + cols[c+1:]
            result = max(result, gain + brute(rest, bead, link))
    return result


def profile(frame, event, arg):
    global search_calls
    if event == "call" and frame.f_code.co_name == "best":
        search_calls += 1


def check_short():
    global decisions
    for prev in range(3):
        cols = [[((i+j)%4, (i*prev+j)%4) for j in range(2)] for i in range(4)]
        tail = (0, 0)
        expected = brute(cols, tail, prev)
        total = 0
        for c, reason in policy._solve(cols, tail, prev):
            bead = cols[c].pop(0)
            prev, reward = update(tail, prev, bead)
            tail = bead
            total += reward
            decisions += 1
        assert total == expected


def run():
    global decisions, recorded
    data = json.load(open("../base.json"))
    totals = collections.defaultdict(collections.Counter)
    latencies = [[], []]
    for game in data["games"]:
        initial = base64.b64decode(game["frames"][0][0])
        tail = unpack(initial, 2, 2)
        original = [[unpack(initial, x, y) for y in range(7, 23, 5)]
                    for x in range(2, 18, 5)]
        old_tail = tail
        old = [col[:] for col in original]
        prev = score = 0
        for t, (raw, c, _) in enumerate(game["frames"]):
            assert base64.b64decode(raw) == draw(old, old_tail, prev, t, score)
            bead = old[c].pop(0)
            prev, gain = update(old_tail, prev, bead)
            old_tail = bead
            score += gain
            recorded += 1
        assert game["score"] == score*100//96
        prev = score = 0
        for t in range(16):
            rgb = draw(original, tail, prev, t, score)
            then = time.perf_counter_ns()
            c, reason = policy.decide(rgb)
            latencies[t>0].append((time.perf_counter_ns()-then)/1000000)
            assert type(c) == int and 0 <= c <= 3 and original[c]
            assert isinstance(reason, str) and len(json.dumps([c,reason])) < 8192
            decisions += 1
            bead = original[c].pop(0)
            prev, gain = update(tail, prev, bead)
            tail = bead
            score += gain
        final = score*100//96
        assert game["score"] <= final
        totals[game["variant"]].update(n=1, wins=int(final>=75), score=final)
    print(dict(totals))
    for group in latencies:
        print("ms p95,max (profiling)", sorted(group)[(95*len(group)-1)//100], max(group))


sys.setprofile(profile)
try:
    check_short()
    run()
finally:
    sys.setprofile(None)
    print("decisions, replay, search incl roots, brute",
          decisions, recorded, search_calls, brute_edges)
    print("cpu", time.process_time()-start)
