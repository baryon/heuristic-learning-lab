def _simulate(unit, tape, alternative):
    order = '01234'
    previous = -1
    out = []
    for i, tool in enumerate(tape):
        k = order.index(tool)
        out.append(str(k))
        front = tool + order[:k] + order[k + 1:]
        if k >= 3:
            second = order[0] + tool + order[1:k] + order[k + 1:]
            if unit in 'AB' and not (alternative and tool == '1'):
                if unit == 'A':
                    front = second
                else:
                    front = tool + order[1:k] + order[0] + order[k + 1:]
            elif unit == 'C' and alternative and previous == k == 3:
                front = second
            elif unit == 'D' and i % 2 == 1:
                if alternative:
                    front = order[0] + order[4] + order[1:4]
                else:
                    front = second
            elif unit == 'E' and previous == 4 and (k == 4 or alternative):
                front = order
            elif unit == 'F' and tool == '2' and (not alternative or previous >= 3):
                front = second
            elif unit == 'G' and previous >= 3:
                if alternative and k == 4:
                    front = order[1] + tool + order[0] + order[2:4]
                else:
                    front = second
            elif unit == 'H' and alternative and previous == k == 4:
                front = second
        order = front
        previous = k
    return ''.join(out)


def primary(unit, tape):
    return _simulate(unit, tape, False)


def rival(unit, tape):
    return _simulate(unit, tape, True)
