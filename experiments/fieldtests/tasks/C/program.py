"""Plan a ring crane shift using whole box transfers."""


def solve(s):
    goal = tuple(s["target"])
    slots = range(len(goal))
    limit = s["limit"]
    park = s["park"]

    def turn(i, j):
        right = (j-i) % len(goal)
        left = (i-j) % len(goal)
        return "R"*right if right <= left else "L"*left

    travel = [[turn(i, j) for j in slots] for i in slots]
    dest = {box: i for i in slots for box in goal[i]}

    def estimate(stacks, pos):
        # Each box above the fixed bottom prefix must leave its stack.
        work = 0
        approach = len(goal)
        finish = len(goal)
        for i, stack in enumerate(stacks):
            prefix = 0
            for x, y in zip(stack, goal[i]):
                if x != y:
                    break
                prefix += 1
            if prefix == len(stack):
                continue
            approach = min(approach, len(travel[pos][i]))
            for box in stack[prefix:]:
                j = dest[box]
                work += 6 if i == j else 2 + len(travel[i][j])
                finish = min(finish, len(travel[j][park]))
        return work + approach + finish if work else len(travel[pos][park])

    # Keep a beam of distinct layouts after each transfer.
    beam = {(tuple(s["stacks"]), s["start"]): ("", 0)}
    visited = {}
    while beam:
        options = {}
        for (stacks, pos), (path, _) in beam.items():
            visited[stacks, pos] = len(path)
            for i, src in enumerate(stacks):
                if not src:
                    continue
                pickup = path + travel[pos][i] + "P"
                for j, dst in enumerate(stacks):
                    if i == j or len(dst) >= s["height"]:
                        continue
                    route = pickup + travel[i][j] + "D"
                    if len(route) > limit:
                        continue
                    layout = list(stacks)
                    layout[i], layout[j] = src[:-1], dst + src[-1]
                    layout = tuple(layout)
                    key = layout, j
                    if len(route) >= visited.get(key, limit+1):
                        continue
                    if key in options and len(route) >= len(options[key][0]):
                        continue
                    remain = estimate(layout, j)
                    if len(route) + remain > limit:
                        continue
                    if layout == goal:
                        return list(route + travel[j][park])
                    options[key] = route, remain
        ranked = sorted(options, key=lambda key: (
            len(options[key][0]) + options[key][1], options[key][1]
        ))
        beam = {key: options[key] for key in ranked[:2*len(goal)]}
    return []
