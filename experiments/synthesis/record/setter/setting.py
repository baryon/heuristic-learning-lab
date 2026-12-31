KINDS = ("N1", "N2", "N3", "N4")
WITNESSES = {kind: ["221102"] for kind in KINDS}


def observe(tape, kind):
    if kind not in KINDS:
        raise ValueError(kind)
    tools = list("01234")
    counts = dict.fromkeys(tools, 0)
    readings = []
    for step, item in enumerate(tape):
        i = tools.index(item)
        readings.append(str(i))

        if kind == "N1":
            tools = tools[i:] + tools[:i]
        elif kind == "N2":
            counts[item] += 1
            tools.insert(0, tools.pop(i))
            tools.sort(key=counts.get, reverse=True)
        elif kind == "N3":
            tools = tools[i:i + 2] + tools[:i] + tools[i + 2:]
        elif kind == "N4":
            if step == 0:
                tools.insert(0, tools.pop(i))
            elif i > 0:
                tools.insert(1, tools.pop(i))

    return "".join(readings)
