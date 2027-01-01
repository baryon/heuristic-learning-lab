"""Blocked comparison of the old and alternative tools within mark pairs."""


def _target(t):
    if len(t) != 12:
        return ''
    y = t[-2]
    block = t[:-1].replace(y, '')
    if len(block) == 6 and block == block[0]*6 and t[-1] in (y,block[0]):
        return block[0]
    return ''


def choose(history, i, old, mark):
    if not history:
        action = old
    else:
        prev = history[-1][1]
        n_old = n_other = 0
        for j in range(1, len(history)):
            o,m,t,_ = history[j]
            if history[j-1][1] == prev and m == mark and o == old:
                x = _target(t)
                if x == old:
                    n_old += 1
                elif x:
                    n_other += 1
        # Balance within (previous mark, current mark, old tool).
        # Alternate priority on ties so pairs do not always start the same way.
        phase = int(old) + (prev == 'B') + (mark == 'B')
        old_first = (n_old + phase) % 2 == 0
        if n_old < n_other or (n_old == n_other and old_first):
            action = old
        else:
            offset = 1 + (n_other + phase + 2*(mark == 'B')) % 4
            action = str((int(old)+offset)%5)
    other = str((int(action)+1)%5)
    return action*6 + other*5 + action
