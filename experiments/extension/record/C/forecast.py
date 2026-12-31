def _predict(tape, persistent):
    cabinet = list("01234")
    slots = []
    # 0 表示未触发，1 表示刚取过一次深位，2 表示已连续取过深位。
    state = 0
    for tool in tape:
        index = cabinet.index(tool)
        slots.append(str(index))
        if index >= 3:
            target = 1 if state else 0
            state = 2 if state else 1
        else:
            target = 0
            if not (persistent and state == 2 and index == 0):
                state = 0
        cabinet.insert(target, cabinet.pop(index))
    return "".join(slots)


def primary(tape):
    return _predict(tape, False)


def rival(tape):
    return _predict(tape, True)
