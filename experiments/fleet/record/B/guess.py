def _run(unit, tape, alternative):
    order = "01234"
    slots = ""
    previous = -1
    for step, tool in enumerate(tape, 1):
        pos = order.index(tool)
        slots += str(pos)
        perm = ("01234", "10234", "20134", "30124", "40123")[pos]
        if pos >= 3:
            second = "03124" if pos == 3 else "04123"
            if unit == "A":
                perm = second
            elif unit == "B":
                perm = "31204" if pos == 3 else "41230"
            elif unit == "D" and step % 2 == 0:
                perm = "04123" if alternative else second
            elif unit == "E" and previous == 4:
                if pos == 4 or alternative:
                    perm = "01234"
            elif unit == "F" and tool == "2":
                if not alternative or previous >= 3:
                    perm = second
            elif unit == "G" and previous >= 3:
                perm = "14023" if alternative and pos == 4 else second
            if alternative and unit in "ABCH" and tool == "1" and pos == 4:
                perm = "40123" if unit == "A" else second
        order = "".join(order[int(i)] for i in perm)
        previous = pos
    return slots


def primary(unit, tape):
    return _run(unit, tape, False)


def rival(unit, tape):
    return _run(unit, tape, True)
