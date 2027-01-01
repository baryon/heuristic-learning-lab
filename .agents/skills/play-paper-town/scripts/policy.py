def decide(rgb):
    measured = []
    unknown = []
    goals = []
    for x in range(7):
        for y in range(7):
            k = 27*x + 3*y
            j = 7*x + y
            if rgb[k+1] == 190:
                measured.append((j, (rgb[k]-40)//20))
            else:
                unknown.append(j)
        goals.append((rgb[27*x+21]-40)//20)

    # 斜光带中心在两条主对角线附近，分别用和坐标与差坐标枚举。
    positive = []
    negative = []
    for shift in range(-3, 4):
        for height in range(3, 7):
            for slope in range(1, 4):
                a = []
                b = []
                for x in range(7):
                    for y in range(7):
                        a.append(max(0, height-slope*abs(x+y-6-shift)))
                        b.append(max(0, height-slope*abs(x-y-shift)))
                positive.append(a)
                negative.append(b)
    clipped = [0,1,2,3,4,5,6,7,8,9,9,9,9]
    fits = []
    for a in positive:
        for b in negative:
            ok = True
            for j,v in measured:
                if clipped[a[j]+b[j]] != v:
                    ok = False
                    break
            if ok:
                fits.append([clipped[a[j]+b[j]] for j in range(49)])

    # 假如后来读数排除所有候选，用最近测点填写，并保留全部实测。
    probe = -3 if len(measured) >= 9 else unknown[0]
    if len(fits) == 0:
        table = [0]*49
        for j in range(49):
            closest = 13
            for i,v in measured:
                d = abs(i//7-j//7) + abs(i%7-j%7)
                if d < closest:
                    closest = d
                    table[j] = v
        fits.append(table)
        reason = "光带假设失配，按最近测点补齐。"
    elif len(fits) == 1:
        table = fits[0]
        reason = "仅一张双斜光带表与测点相符，逐行匹配目标。"
    else:
        table = [0]*49
        for j,v in measured:
            table[j] = v
        votes = []
        best = None
        for j in unknown:
            counts = [0]*10
            for t in fits:
                counts[t[j]] += 1
            votes.append(counts)
            table[j] = counts.index(max(counts))
            if probe != -3:
                # 比较等长样本的熵，等价于最小化各 k^k 的乘积。
                product = 1
                support = 0
                for k in counts:
                    if k > 0:
                        support += 1
                        factor = k
                        while k > 0:
                            if k%2:
                                product *= factor
                            k //= 2
                            if k > 0:
                                factor *= factor
                if len(measured) == 8:
                    score = (support, -product)
                else:
                    score = (-product, support)
                if best is None or score > best:
                    best = score
                    probe = j
        reason = "选择最能区分光带的测点，按候选多数预测。"
        if probe == -3:
            # 如逐格众数不是一张可行表，整表优先选择总票数最大的解。
            top = -1
            for t in fits:
                value = 0
                for i in range(len(unknown)):
                    value += votes[i][t[unknown[i]]]
                if value > top:
                    top = value
                    table = t
            reason = "提交与已有读数一致且总票数最高的整表。"

    controls = []
    for x in range(7):
        hits = [0]*7
        for t in fits:
            errors = [abs(goals[x]-t[7*x+y]) for y in range(7)]
            nearest = min(errors)
            for y in range(7):
                if errors[y] == nearest:
                    hits[y] += 1
        controls.append(hits.index(max(hits)))
    return [probe,table,controls], reason
