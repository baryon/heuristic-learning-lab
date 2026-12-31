"""Two extensions of frequency ordering, with recency as the tie-break."""

def _simulate(tape, use_streak):
    box = list('01234')
    counts = dict.fromkeys(box, 0)
    scores = dict.fromkeys(box, 0)
    last = None
    run = 0
    readings = []
    for tool in tape:
        readings.append(str(box.index(tool)))
        counts[tool] += 1
        run = run + 1 if tool == last else 1
        last = tool
        if use_streak:
            scores[tool] = max(scores[tool], min(5, counts[tool]), run)
        elif tool == '0':
            scores[tool] = min(5, counts[tool])
        else:
            scores[tool] = counts[tool]
        box.remove(tool)
        box.insert(0, tool)
        box.sort(key=scores.__getitem__, reverse=True)
    return ''.join(readings)


def primary(tape):
    return _simulate(tape, False)


def rival(tape):
    return _simulate(tape, True)
