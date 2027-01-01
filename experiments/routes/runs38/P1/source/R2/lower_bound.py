def _costs(scores, links):
    # 某带向右移动 x 格，所经过的联动位都算成可省一次动作。
    # 每多转整圈，得分不变，估计代价增加七，故只需考虑 0 到 9 格。
    costs = []
    for start in range(10):
        row = [0, 15, 15, 15]
        cost = 0
        for shift in range(10):
            idx = (start + shift) % 10
            score = scores[idx]
            if cost < row[score]:
                row[score] = cost
            if not links[idx]:
                cost += 1
        row[2] = min(row[2], row[3])
        row[1] = min(row[1], row[2])
        costs.append(row)
    return costs


def _pair(first, second):
    # 表格下标是两条带合计至少要对准的个数。
    table = {}
    for i, (_, a, b, c) in enumerate(first):
        for j, (_, x, y, z) in enumerate(second):
            table[i, j] = (
                0, min(a, x), min(b, a+x, y), min(c, b+x, a+y, z),
                min(c+x, b+y, a+z), min(c+y, b+z), c+z
            )
    return table


def _possible(first, second, target, left):
    # 实际动作总数 = 总移动量 - 主动带触发联动的次数。
    # 把所有经过的联动位都扣掉，只会低估代价。
    for k in range(min(6, target), max(0, target - 6) - 1, -1):
        if first[k] + second[target - k] <= left:
            return True
    return False


