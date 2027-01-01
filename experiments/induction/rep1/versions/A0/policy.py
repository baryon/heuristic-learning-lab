def bands(sign):
    coords = [x + sign*y for x in range(7) for y in range(7)]
    return [[max(0, h-s*abs(q-3-3*sign-d)) for q in coords]
            for d in range(-3,4) for h in range(3,7) for s in range(1,4)]


SUM_BANDS = bands(1)
DIFF_BANDS = bands(-1)
LIMIT = [min(v,9) for v in range(13)]


def matching(known):
    result = []
    for a in SUM_BANDS:
        for b in DIFF_BANDS:
            for j, value in known:
                if LIMIT[a[j]+b[j]] != value:
                    break
            else:
                result.append([LIMIT[x+y] for x,y in zip(a,b)])
    return result


def backup(known):
    prediction = []
    for j in range(49):
        distances = [(abs(i//7-j//7)+abs(i%7-j%7),value) for i,value in known]
        prediction.append(min(distances)[1] if distances else 0)
    return prediction


def decide(rgb):
    seen = []
    unknown = []
    targets = []
    for x in range(7):
        for y in range(7):
            off = (9*x+y)*3
            j = 7*x+y
            if rgb[off+1] == 190:
                seen.append((j,(rgb[off]-40)//20))
            else:
                unknown.append(j)
        targets.append((rgb[27*x+21]-40)//20)
    tables = matching(seen)
    n = len(tables)
    probe = unknown[0] if len(seen)<9 else -3
    if n < 2:
        table = tables[0] if n else backup(seen)
        message = "双斜光带参数唯一，逐行取最近亮度。" if n else "读数超出假设范围，用邻格补齐。"
    else:
        table = [0]*49
        for j,v in seen:
            table[j] = v
        best = None
        for j in unknown:
            counts = [0]*10
            for t in tables:
                counts[t[j]] += 1
            table[j] = counts.index(max(counts))
            if probe != -3:
                entropy = -sum(k*math.log(k) for k in counts if k)
                support = 10-counts.count(0)
                score = (support,entropy) if len(seen)==8 else (entropy,support)
                if best is None or score > best:
                    best = score
                    probe = j
        message = "双斜光带逐格多数预测，控制取最优票数最多的刻度。"
    controls = []
    for x in range(7):
        hits = [0]*7
        target = targets[x]
        for t in tables if n else [table]:
            err = [abs(target-v) for v in t[x*7:x*7+7]]
            smallest = min(err)
            for y in range(7):
                if err[y] == smallest:
                    hits[y] += 1
        controls.append(hits.index(max(hits)))
    return [probe,table,controls], message
