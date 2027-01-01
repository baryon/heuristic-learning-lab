# 两个对角方向上的光带，分别按各自的峰值、斜率和中心列举
def bands(direction):
    axis = [x+y-6 if direction == 0 else x-y for x in range(7) for y in range(7)]
    return [
        bytes(max(0, peak - slope*abs(s-center)) for s in axis)
        for peak in range(3,7) for slope in range(1,4) for center in range(-3,4)
    ]


def surfaces(obs):
    # 先在可见点上筛选，避免为不一致的参数组建立完整表
    left, right = bands(0), bands(1)
    for a in left:
        if any(a[j] > z for j,z in obs):
            continue
        for b in right:
            for j,z in obs:
                val = a[j]+b[j]
                if val != z and (z < 9 or val < 9):
                    break
            else:
                yield bytes((v if v < 9 else 9) for v in (x+y for x,y in zip(a,b)))


def fallback(obs):
    best = 500
    pool = []
    for a in bands(0):
        for b in bands(1):
            err = sum(abs(min(9,a[j]+b[j])-z) for j,z in obs)
            if err > best:
                continue
            if err < best:
                pool.clear()
                best = err
            table = [min(9,x+y) for x,y in zip(a,b)]
            for j,z in obs:
                table[j] = z
            pool.append(bytes(table))
    return pool


def predict(pool, diversify, actions, targets):
    if len(pool) == 1:
        return list(pool[0])
    count = {}
    freq = [[0]*10 for _ in range(49)]
    for table in pool:
        count[table] = count.get(table,0) + 1
        for row,z in zip(freq, table):
            row[z] += 1
    def key(table):
        main = count[table], sum(row[z] for row,z in zip(freq, table))
        if not diversify:
            return main
        # 出现平票时，优先覆盖已经提交的控制无法照顾的设备
        hits = sum(abs(table[7*x+y]-t) == min(abs(z-t) for z in table[7*x:7*x+7])
                   for x,(t,y) in enumerate(zip(targets,actions)))
        return main, -hits, sum(table)
    return list(max(count, key=key))


def controls(pool, targets):
    if len(pool) == 1:
        table = pool[0]
        return [min(range(7), key=lambda y: abs(table[7*x+y]-t)) for x,t in enumerate(targets)]

    # 同一位表示同一个候选表。每个掩码收集选 y 时本行命中的候选。
    orders = []
    for x,t in enumerate(targets):
        masks = [0]*7
        begin = 7*x
        for i,table in enumerate(pool):
            d = [abs(t-z) for z in table[begin:begin+7]]
            best = min(d)
            for y,dy in enumerate(d):
                if best == dy:
                    masks[y] |= 1 << i
        choices = []
        for y,m in sorted(enumerate(masks),key=lambda p: -p[1].bit_count()):
            if all(m & sup != m for sup,_,_ in choices):
                choices.append((m,m.bit_count(),y))
        orders.append((len(choices),x,choices))
    orders.sort()
    upper = [0]*8
    for i in range(6,-1,-1):
        upper[i] = upper[i+1] + orders[i][2][0][1]
    best_win, best_score = -1,-1
    answer = [0]*7
    path = [0]*7
    budget = 18000

    def visit(i, perfect, eligible, hits, one, two, three, four):
        # perfect 还没有漏行，eligible 最多漏一行，胜局只能来自后者
        nonlocal best_win, best_score, answer, budget
        budget -= 1
        wins = eligible.bit_count()
        if wins < best_win:
            return
        # 每张表的 floor(100*k/7) 等于 14*k 加上两个门槛奖励
        if i == 7:
            score = 14*hits + four.bit_count() + perfect.bit_count()
            if wins > best_win or score > best_score:
                best_win,best_score = wins,score
                answer = path.copy()
            return
        if wins == best_win and 14*(hits+upper[i]) + len(pool) + perfect.bit_count() <= best_score:
            return
        _,x,choices = orders[i]
        for mask,n,y in choices:
            if budget <= 0:
                return
            path[x] = y
            visit(i+1, perfect & mask, perfect | (eligible & mask), hits+n,
                  one | mask, two | (one & mask), three | (two & mask), four | (three & mask))
    full = (1<<len(pool))-1
    visit(0,full,full,0,0,0,0,0)
    return answer


_previous = set()
_pool = []


def decide(rgb):
    global _previous,_pool
    obs = [(7*x+y,(rgb[27*x+3*y]-40)//20) for x in range(7) for y in range(7)
           if rgb[27*x+3*y+1] == 190]
    targets = [(rgb[27*x+21]-40)//20 for x in range(7)]
    visible = set(obs)
    if _pool and _previous and _previous <= visible:
        new = visible - _previous
        pool = [a for a in _pool if all(a[j] == z for j,z in new)]
    else:
        pool = list(surfaces(obs))
    _previous,_pool = visible,pool
    if not pool:
        pool = fallback(obs)
        why = '光带模型无精确解，按误差最小的候选推断。'
    else:
        why = '两条斜向光带叠加后限幅，余下%d个一致解，按整表概率和格位支持度选择，并联合求七行控制。'%len(pool)
    actions = controls(pool,targets)
    final = len(obs)==9
    diversify = final and rgb[24]==255
    if diversify and len(pool)>1:
        why += '双重平票时优先覆盖控制较差的解，再比较全表亮度。'
    return ([-3 if final else -1, predict(pool,diversify,actions,targets), actions],why)
