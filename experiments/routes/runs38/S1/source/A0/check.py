"""核对最后四拍的最优动作与分布积分，不读训练轨迹。"""
import time
start = time.process_time()
from itertools import product
from evaluate import frame, moves
import random
import policy

rng = random.Random(11875)
samples = [(0,)+p for p in product(range(1,6),repeat=4)]
def distribution(stress):
    for values in samples:
        w = 3 if stress else 4
        if stress and len(set(values[1:])) == 1:
            w += 125
        yield values,w

for stress in (True,False):
    for trial in range(24):
        rows = [[(rng.randrange(4),rng.randrange(10))]]
        for i in range(4):
            rows.append([(rng.randrange(4),rng.randrange(10)) for j in range(5)]
                        if rng.randrange(2) else None)
        p = e = 0
        for values,w in distribution(stress):
            a,b = max(rows[i][v-1] for i,v in enumerate(values) if rows[i])
            p += a*w
            e += b*w
        assert policy._expect(stress,rows) == (p,e)

# 独立穷举前四拍的所有可行相机序列，前一拍给定时
# 其余三拍分支对每一个未知的第四拍四元组取最大值。
count = 0
for stress in (True,False):
    for state in ((0,0,0,0),(1,0,0,0),(0,2,2,0),(1,0,1,1),(0,1,3,0),(1,1,1,1)):
        for left in range(1,5):
            visible = [rng.choice(samples) if i < left else (0,)*5 for i in range(3)]
            need = left*4
            rgb = frame(stress,state,20-left,76-need,visible)
            action,_ = policy.decide(rgb)
            count += 1
            table = {}
            for a,s1 in moves(state):
                paths = [(visible[0][a],s1)]
                for j in range(1,min(3,left)):
                    paths = [(score+visible[j][b],nxt) for score,s in paths for b,nxt in moves(s)]
                if left < 4:
                    value = max(score for score,_ in paths)
                    table[a] = (int(value>=need),value)
                else:
                    p = e = 0
                    paths = [(score,d) for score,s in paths for d,_ in moves(s)]
                    for values,w in distribution(stress):
                        value = max(score+values[d] for score,d in paths)
                        p += w*int(value>=need)
                        e += w*value
                    table[a] = (p,e)
            assert table[action] == max(table.values())
print("Passed. steps",count,"cpu",time.process_time()-start)
