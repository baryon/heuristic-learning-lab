"""独立重绘与比较父版成绩，统计同分路径中的零分步数。"""
import time
start = time.process_time()
import base64
import collections
import json
import itertools
import policy

COLORS = tuple(bytes.fromhex(s) for s in ("FF6961", "FFD166", "40D6A0", "64ADFF"))
EMPTY = bytes.fromhex("101827")
SYMBOLS = ("111111111", "010111010", "101010101", "111010010")
MARKS = ("596882", "53E4E4", "FF9F48")
WHITE = "F1F5FF"
GRID = "36445B"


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



def transitions(cols):
    total = 0
    for p in itertools.product(range(5), repeat=4):
        tails = {col[k-1] for col,k in zip(cols,p) if k}
        total += max(1,len(tails))*(4-p.count(4))
    return total


def run():
    global edges, replay, decisions
    stats = collections.defaultdict(collections.Counter)
    timing = [[],[]]
    for game in json.load(open("../feedback0.json"))["games"]:
        first = base64.b64decode(game["frames"][0][0])
        tail = unpack(first, 2, 2)
        cols = [[unpack(first,x,y) for y in (7,12,17,22)] for x in (2,7,12,17)]
        oldcols = [c[:] for c in cols]
        oldtail = tail
        oldprev = oldscore = oldmiss = 0
        for _,action,_ in game["frames"]:
            replay += 1
            b = oldcols[action].pop(0)
            oldprev,gain = update(oldtail,oldprev,b)
            oldtail = b
            oldscore += gain
            oldmiss += int(gain==0)
        prev = score = misses = 0
        edges += transitions(cols)
        desc = []
        for t in range(16):
            pic = draw(cols,tail,prev,t,score)
            if t:
                assert policy._read(pic) in policy._plan
            tick = time.perf_counter_ns()
            c, reason = policy.decide(pic)
            timing[int(t>0)].append((time.perf_counter_ns()-tick)/1e6)
            decisions += 1
            desc.append((score,misses,reason))
            bead = cols[c].pop(0)
            prev,gain = update(tail,prev,bead)
            tail = bead
            score += gain
            misses += int(gain==0)
        assert misses <= oldmiss and score == oldscore and score*100//96 == game["score"]
        for s,m,r in desc:
            assert f"最多{score-s}原始分" in r and f"最少{misses-m}步零分" in r
        stats[game["variant"]].update(n=1,wins=int(score>=72),score=score*100//96,
                                  improved=int(misses<oldmiss),before=oldmiss,after=misses)
    print(dict(stats))
    for group in timing:
        print('ms p95,max',sorted(group)[(len(group)*95-1)//100],max(group))

decisions = edges = replay = 0
try:
    run()
finally:
    print('moves, replay, edges, cpu',decisions,replay,edges,time.process_time()-start)
