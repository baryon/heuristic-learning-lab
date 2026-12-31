"""Unrevealed T18 transfer settings selected before author feedback."""
EXTRA = ("id_tie","recent4","stable_tie")


def variant(t,kind):
    if kind not in EXTRA:
        raise ValueError(kind)
    p = list("01234")
    seen = ""
    result = ""
    for x in t:
        result += str(p.index(x))
        seen += x
        if kind=="id_tie":
            p.sort(key=lambda y:(-seen.count(y),y))
        elif kind=="recent4":
            p.sort(key=lambda y:(-seen[-4:].count(y),-seen.rfind(y)))
        else:
            p.sort(key=lambda y:-seen.count(y))
    return result
