"""Individual counter saturation with recency tie-breaking."""


def _read(tape, caps):
    box = "01234"
    scores = [0] * 5
    result = ""
    for x in tape:
        k = box.index(x)
        result += str(k)
        i = int(x)
        scores[i] = min(caps[i], scores[i] + 1)
        j = sum(s > scores[i] for s in scores)
        rest = box[:k] + box[k+1:]
        box = rest[:j] + x + rest[j:]
    return result


def primary(tape):
    return _read(tape, (5, 12, 12, 12, 12))


def rival(tape):
    return _read(tape, (5, 12, 5, 5, 5))
