"""Rank tools by use count. In ties the most recently used tool wins."""


def _read(tape, cap):
    box = '01234'
    count = {x: 0 for x in box}
    slots = ''
    for x in tape:
        k = box.index(x)
        slots += str(k)
        count[x] += 1
        if cap is not None:
            count[x] = min(count[x], cap)
        rest = box[:k] + box[k+1:]
        j = sum(count[z] > count[x] for z in rest)
        box = rest[:j] + x + rest[j:]
    return slots


def primary(tape):
    return _read(tape, None)


def rival(tape):
    return _read(tape, 3)
