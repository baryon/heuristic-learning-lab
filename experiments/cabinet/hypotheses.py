"""Post-submission check of the authors' written, falsifiable examples."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import ROOT, REC, ROLES, check, load, read, world


def arrange(order, x, rule):
    j = order.index(x)
    if rule == "two":
        row = list(order)
        row.insert(max(0,j-2), row.pop(j))
        return "".join(row)
    if rule == "deep":
        rule = "S" if j >= 3 else "F"
    if rule == "same":
        return order
    return world.put(order, x, rule)


def sequence(text, rule):
    order = world.START
    result = ""
    for x in text:
        result += str(order.index(x))
        order = arrange(order, x, rule)
    return result


def matches(rows, start, end=72, rule="S"):
    order = world.START
    for t,row in enumerate(rows, 1):
        x = row["probe"] or row["x"]
        if row["value"] and order.index(x) != int(row["value"]):
            return False
        order = arrange(order, x, rule if start <= t <= end else "F")
    return True


# Inclusive intervals and counterexamples transcribed from plan2, before answer2.
RIVALS = {
    "B":{4:(16,68,"S"), 11:(44,48,"S"), 5:(10,72,"S"), 10:(49,72,"S")},
    "C":{2:(19,72,"deep"), 11:(53,72,"same"), 5:(20,72,"S"), 10:(50,72,"S")},
}


def audit(role):
    for row in read(ROOT/"history.csv"):
        for rule in ("F", "two"):
            check(sequence(row["tape"], rule) == row["slots"], "history")
    for q in load(REC/f"{role}-plan1.json")["queries"]:
        check(sequence(q["tape"], "F") == q["h"], "initial h")
        check(sequence(q["tape"], "two") == q["r"], "initial r")
    pilot = read(REC/f"{role}-pilot.csv")
    plan = load(REC/f"{role}-plan2.json")
    suspects = set(plan["suspect"])
    possible = {}
    for i in range(1,13):
        rows = [r for r in pilot if int(r["line"]) == i]
        check(matches(rows,73) == (i not in suspects), "visible contradiction")
        possible[i] = [j for j in range(2,73) if matches(rows,j)]
        if i in suspects:
            check(possible[i], "no switch could explain this line")
        if i in RIVALS[role]:
            check(matches(rows,*RIVALS[role][i]), f"{role} rival {i}")
    for q in plan["queries"]:
        i = q["line"]
        _, end, rule = RIVALS[role][i]
        check(sequence(q["tape"],"S" if i in suspects else "F") == q["h"], "recheck h")
        check(sequence(q["tape"],rule if end == 72 else "F") == q["r"], "recheck r")
    return possible


if __name__ == "__main__":
    for role in ROLES:
        possible = audit(role)
        print(role,"visible logs and both sets of predictions consistent")
        print("possible single swap onsets for line 11",possible[11])
        print("possible onsets in lines 5, 10",len(possible[5]),len(possible[10]))
