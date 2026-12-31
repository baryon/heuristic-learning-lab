PROBE = "433"


def predict(slots, tape):
    repaired = slots == "441"
    order = "01234"
    previous_deep = False
    readings = []
    for tool in tape:
        i = order.index(tool)
        readings.append(str(i))
        deep = i >= 3
        rest = order[:i] + order[i + 1:]
        if repaired and previous_deep and deep:
            order = rest[0] + tool + rest[1:]
        else:
            order = tool + rest
        previous_deep = deep
    return "".join(readings)
