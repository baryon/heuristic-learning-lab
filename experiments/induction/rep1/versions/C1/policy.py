# 两条三角光带分别按 x+y 与 x-y 编址，第二条整体移六格。
COORDS = tuple((x+y, x-y+6) for x in range(7) for y in range(7))
BANDS = tuple(tuple(max(0, h-w*abs(i-c)) for i in range(13))
              for c in range(3, 10) for h in range(3, 7) for w in range(1, 4))


def possibilities(seen):
    tests = [(COORDS[j][0], COORDS[j][1], z) for j, z in seen.items()]
    rows = []
    for a in BANDS:
        for b in BANDS:
            for s, d, z in tests:
                q = a[s] + b[d]
                if (q if q < 9 else 9) != z:
                    break
            else:
                rows.append([(a[s]+b[d] if a[s]+b[d] < 9 else 9) for s, d in COORDS])
    return rows


def distance(i, j):
    return abs(i//7-j//7)+abs(i%7-j%7)


def simple(row, targets):
    return [min(range(7), key=lambda y: abs(row[x*7+y]-t))
            for x, t in enumerate(targets)]


def typical(rows):
    # 先确保整表有可能，再在等概率候选间提高逐格期望。
    counts = [[0]*10 for j in range(49)]
    for row in rows:
        for j, z in enumerate(row):
            counts[j][z] += 1
    return max(rows, key=lambda row: sum(counts[j][z] for j,z in enumerate(row)))


def control(rows, targets):
    result = []
    for x,t in enumerate(targets):
        support = [0]*7
        base = 7*x
        for row in rows:
            diffs = [abs(z-t) for z in row[base:base+7]]
            best = min(diffs)
            for y, delta in enumerate(diffs):
                if delta == best:
                    support[y] += 1
        result.append(support.index(max(support)))
    return result


def joint(rows, targets, parent):
    # 一位代表一张仍有可能的整表。
    full = (1 << len(rows))-1
    choices = []
    perfect = live = full
    for x, t in enumerate(targets):
        options = [0]*7
        for i, row in enumerate(rows):
            d = [abs(t-z) for z in row[x*7:x*7+7]]
            least = min(d)
            for y, delta in enumerate(d):
                if delta == least:
                    options[y] |= 1 << i

        old = options[parent[x]]
        # perfect 尚未失手，live 至多一行失手。
        perfect, live = perfect & old, (live & old) | perfect
        unique = {}
        for y, mask in enumerate(options):
            if mask not in unique or y == parent[x]:
                unique[mask] = y
        choices.append([(mask, y, mask.bit_count()) for mask, y in unique.items()
                        if not any(mask != b and (mask | b) == b for b in unique)])
    if live == full:
        return parent
    required = live

    # 每次只保留对未来等价且总命中较多、改动较少的一条路径。
    paths = {(full, full): (0, 0, [])}
    for x, options in enumerate(choices):
        extension = {}
        for (perfect, live), (hits, same, path) in paths.items():
            for mask, y, count in options:
                next_live = (live & mask) | perfect
                if (next_live & required) != required or next_live == required:
                    continue
                key = (perfect & mask, next_live)
                score = (hits+count, same+int(y == parent[x]), path+[y])
                if key not in extension or score > extension[key]:
                    extension[key] = score
                    if len(extension) > 4096:
                        return parent
        if not extension:
            return parent
        paths = extension

    return max((live.bit_count(), hits, same, path)
               for (perfect,live), (hits,same,path) in paths.items())[3]


def decide(rgb):
    seen = {}
    targets = []
    for x in range(7):
        for y in range(7):
            red = rgb[27*x+3*y]
            if red != 20:
                seen[7*x+y] = (red-40)//20
        targets.append((rgb[27*x+21]-40)//20)
    pos = -3 if len(seen) >= 9 else -2
    rows = possibilities(seen)
    if not rows:
        row = [seen[min(seen, key=lambda i: distance(i,j))] for j in range(49)]
        return ([pos,row,simple(row,targets)], "光带叠加假设与观测冲突，改取最近读数。")
    if len(rows) == 1:
        return ([pos,rows[0],simple(rows[0],targets)], "斜向光带已锁定，按行调节。")
    controls = control(rows,targets)
    if pos == -3:
        improved = joint(rows,targets,controls)
        if improved != controls:
            return ([pos,typical(rows),improved], "整表仍有多解，联合七行保留原有胜局并覆盖更多候选。")
    return ([pos,typical(rows),controls],
            "双光带相容表共"+str(len(rows))+"张，选逐格支持最高的整表，逐行计票。")
