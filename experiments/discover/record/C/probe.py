"""Alternate targets within each directed transition between marks."""

def choose(history, i, old, mark):
    if not history:
        target = int(old)
    else:
        last = history[-1][1]
        prior = sum(history[k-1][1] == last and history[k][1] == mark
                    for k in range(1, len(history)))
        # Within AA, AB, BA and BB, send one in every two tests to the
        # repaired tool. Rotate through all four other choices in turn.
        if prior % 2 == 0:
            target = int(old)
        else:
            offset = 1 + (prior // 2 + 2*int(last=='B') + int(mark=='B')) % 4
            target = (int(old) + offset) % 5
    return str(target)*6 + str((target+1)%5)*5 + str(target)
