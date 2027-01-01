# 相位 0 对应该带样版。十进制的每一位都是相对样版向右的偏移。
_ALL = (1 << 10000) - 1
_UNITS = (1, 10, 100, 1000)
_PHASE = []
for width in _UNITS:
    zeros = (_ALL // ((1 << (10 * width)) - 1)) * ((1 << width) - 1)
    _PHASE.append([zeros << (width * k) for k in range(10)])
_NONZERO = [_ALL ^ row[0] for row in _PHASE]
_pending = []


def _read(rgb, start):
    return tuple(sum(1 << j for j in range(10) if rgb[k + 3*j] != 32)
                 for k in range(start, 240, 60))


def _targets(holes):
    # 以得分分组。每增加一条花带，把已有分组按该带的相位切分。
    groups = {0: _ALL}
    head = []
    cycles = []
    for i, target in enumerate(holes):
        cycle = [((target << k) & 1023) | (target >> (10-k)) for k in range(10)]
        cycles.append(cycle)
        head.append(sum(mask for row,mask in zip(cycle,_PHASE[i]) if row & 1))
        by_hits = [0] * 4
        for k, row in enumerate(cycle):
            by_hits[(row & target).bit_count()] |= _PHASE[i][k]
        combined = {}
        for old, states in groups.items():
            for extra, mask in enumerate(by_hits):
                if mask:
                    key = old + extra
                    combined[key] = combined.get(key, 0) | (states & mask)
        groups = combined
    return groups, head, cycles


def _undo(states, i):
    width = _UNITS[i]
    return ((states & _NONZERO[i]) >> width) | ((states & _PHASE[i][0]) << (9 * width))


def _previous(layer, head):
    # 若动作结束后主动带第 0 列有凸钉，则之前必定触发了联动。
    result = 0
    for i in range(4):
        linked = layer & head[i]
        result |= _undo((layer ^ linked) | _undo(linked, (i+1) % 4), i)
    return result


def _reverse(origin, groups, head, remaining):
    for hits in sorted(groups, reverse=True):
        layer = seen = groups[hits]
        layers = [layer]
        if origin & layer:
            return hits, layers
        for _ in range(remaining):
            layer = _previous(layer, head) & ~seen
            if not layer:
                break
            layers.append(layer)
            if origin & layer:
                return hits, layers
            seen |= layer


def _plan(bands, holes, remaining):
    groups, head, cycles = _targets(holes)
    phases = [cycle.index(row) for cycle, row in zip(cycles, bands)]
    origin = 1 << sum(x * width for x,width in zip(phases, _UNITS))
    hits, layers = _reverse(origin, groups, head, remaining)
    steps = []
    for d in range(len(layers)-1, 0, -1):
        for i in range(4):
            after = phases.copy()
            after[i] = (after[i] + 1) % 10
            if bands[i] & 512:
                j = (i+1) % 4
                after[j] = (after[j] + 1) % 10
            index = sum(x * width for x,width in zip(after, _UNITS))
            if layers[d-1] & (1 << index):
                steps.append((bands, holes, i, f"拉动{i}号带，含本步再拉{d}次可对准{hits}处。"))
                phases = after
                bands = tuple(cycle[x] for cycle,x in zip(cycles, phases))
                break
    wait = bands, holes, 4, f"最多可对准{hits}处，已达到，空等保持。"
    steps.extend([wait] * (remaining - len(steps)))
    steps.reverse()
    return steps


def decide(rgb):
    remaining = rgb[240::3].count(240)
    if not remaining:
        return 4, "步数已用完。"
    bands = _read(rgb, 0)
    holes = _read(rgb, 30)
    if len(_pending) != remaining or _pending[-1][:2] != (bands, holes):
        _pending[:] = _plan(bands, holes, remaining)
    return _pending.pop()[2:]
