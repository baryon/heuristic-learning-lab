def predict(unit, tape):
    order = "01234"
    previous = -1
    readings = []
    for step, tool in enumerate(tape, 1):
        pos = order.index(tool)
        readings.append(str(pos))
        if pos >= 3 and unit == "B":
            order = tool + order[1:pos] + order[0] + order[pos + 1:]
        elif unit == "E" and previous == pos == 4:
            pass
        else:
            second = pos >= 3 and (
                unit == "A"
                or (unit == "D" and step % 2 == 0)
                or (unit == "F" and tool == "2")
                or (unit == "G" and previous >= 3)
            )
            target = 1 if second else 0
            order = order[:target] + tool + order[target:pos] + order[pos + 1:]
        previous = pos
    return "".join(readings)
