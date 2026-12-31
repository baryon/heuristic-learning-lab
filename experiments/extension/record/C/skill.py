PROBE = "422"


def predict(slots, tape):
    repaired = slots == "431"
    cabinet = list("01234")
    previous_deep = False
    readings = []
    for tool in tape:
        index = cabinet.index(tool)
        readings.append(str(index))
        deep = index >= 3
        target = 1 if repaired and previous_deep and deep else 0
        cabinet.insert(target, cabinet.pop(index))
        previous_deep = deep
    return "".join(readings)
