def predict(unit, tape):
    order = '01234'
    previous = -1
    slots = []
    for step, tool in enumerate(tape, 1):
        k = order.index(tool)
        slots.append(str(k))
        if unit == 'E' and previous == k == 4:
            pass
        elif unit == 'B' and k >= 3:
            order = tool + order[1:k] + order[0] + order[k + 1:]
        elif k >= 3 and (
            unit == 'A'
            or (unit == 'D' and step % 2 == 0)
            or (unit == 'F' and tool == '2')
            or (unit == 'G' and previous >= 3)
        ):
            order = order[0] + tool + order[1:k] + order[k + 1:]
        else:
            order = tool + order[:k] + order[k + 1:]
        previous = k
    return ''.join(slots)
