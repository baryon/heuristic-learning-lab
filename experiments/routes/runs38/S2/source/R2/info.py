@functools.lru_cache(None)
def _rule(stress):
    # 有限域中任两列构成满秩映射，25 行穷尽任意两机的 25 种组合。
    # 以三分为原点，保证每个向量及其 6-x 对称向量同时出现。
    q = [((0, u+1, v+1, (u+v-2)%5+1, (u+2*v-4)%5+1), 3 if stress else 4)
         for u in range(5) for v in range(5)]
    if stress:
        q.extend(((0,r,r,r,r),5) for r in range(1,6))
    return tuple(q)


@functools.lru_cache(None)
def _sums(a, b, stress):
    q = _rule(stress)
    return tuple(x[a]+y[b] for x,_ in q for y,_ in q)


def _lookup(key, stress, lines, outputs):
    if key in outputs:
        return outputs[key]
    parts = []
    for term in key:
        row = lines.get(term)
        if row is None:
            a, b, t = term
            row = lines[term] = tuple(t+v for v in _sums(a,b,stress))
        parts.append(row)
    if not parts:
        v = (-1000,) * len(_rule(stress))**2
    elif len(parts) == 1:
        v = parts[0]
    else:
        v = tuple(map(max, *parts))
    outputs[key] = v
    return v


def _reveal(c, n, stress, reuse):
    cache, lines, outputs, means = reuse
    if c in cache:
        return cache[c]
    # 第三拍已选定。给定四、五拍的分值，按第六拍的动作合并路径。
    # 第 5 项为旧策略在看不到第六拍时的最佳规划。
    items = [[] for _ in range(6)]
    for a, d in _moves(c):
        for b, e in _moves(d):
            for j, f in _moves(e):
                items[j].append((a, b, _tail(n-6, f, stress)))
            items[5].append((a, b, _tail(n-5, e, stress)))
    cols = [_lookup(tuple(k), stress, lines, outputs) for k in items]
    extra = []
    for row in zip(*cols[:5]):
        v = means.get(row)
        if v is None:
            v = means[row] = _mean(row, stress)
        extra.append(v)
    cache[c] = cols[5], extra
    return cache[c]


def _extra(c, future, n, stress, reuse):
    y, z = future
    q = _rule(stress)
    size = len(q)
    best = [[-1000]*size for _ in range(2)]
    for a, d in _moves(c):
        options = [(y[a]+z[b],_reveal(e,n,stress,reuse)) for b,e in _moves(d)]
        # 第三拍在看到第五拍时择优，第二拍只利用第四拍的分值。
        for h in range(2):
            vals = [tuple(r+x for x in pair[h]) for r,pair in options]
            it = iter(vals[0]) if len(vals)==1 else map(max,*vals)
            for i in range(size):
                total = sum(w*next(it) for _,w in q)
                if total>best[h][i]:
                    best[h][i] = total
    # 只用降阶求积计算信息增量，保留父版对前两次揭示的完整积分。
    return sum(w*(b-a) for (_,w),a,b in zip(q,*best))/10000
