def _positions(tape, keep_four):
    order = list("01234")
    previous = 0
    slots = []
    for tool in tape:
        i = order.index(tool)
        slots.append(str(i))
        target = 1 if previous >= 3 and i >= 3 else 0
        order.insert(target, order.pop(i))
        if not (keep_four and previous == 4 and i == 0):
            previous = i
    return "".join(slots)


def primary(tape):
    return _positions(tape, False)


def rival(tape):
    return _positions(tape, True)
