"""Order by descending use count. Most recent use breaks ties."""

def _run(tape, cap):
    order = '01234'
    counts = dict.fromkeys(order, 0)
    result = ''
    for tool in tape:
        result += str(order.index(tool))
        counts[tool] += 1
        if cap is not None and counts[tool] > cap:
            counts[tool] = cap
        order = tool + order.replace(tool, '')
        order = ''.join(sorted(order, key=counts.__getitem__, reverse=True))
    return result


def primary(tape):
    return _run(tape, None)


def rival(tape):
    return _run(tape, 3)
