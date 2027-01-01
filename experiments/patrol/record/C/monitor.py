"""Evidence-driven monitoring with a finite budget of binary inspections."""

TOOLS = '01234'
# Reference dates for two passes at 120 days and 10 paid inspections.
# Spread inspections around the one-third and two-thirds points so the
# entire fleet is not left unchecked for long stretches.
DATES = (18, 25, 33, 42, 50, 65, 74, 83, 93, 104)


def start(days, budget):
    return dict(days=days, budget=budget, order='', current='', former='',
                seen=[1]*5, change=1, due=0)


def _inspect(tape, slots):
    """Return (tool, capped) for the only possible decisive comparison."""
    if len(tape) != 12 or len(slots) != 12:
        return None
    y = tape[10]
    if tape.count(y, 0, 11) != 5:
        return None
    x = tape[0] if tape[0] != y else next(z for z in tape[:11] if z != y)
    if tape.count(x, 0, 11) != 6 or tape[-1] not in (x, y):
        return None
    # With no cap the final order starts with x,y. If x is capped the
    # order starts with y,x because the last access was to y.
    return x, slots[-1] == ('1' if tape[-1] == x else '0')


def _observe(m, day, event):
    if event is None:
        return
    x, capped = event
    m['seen'][int(x)] = day
    if capped:
        if m['current'] != x:
            m['change'] = day
        m['current'] = x
        m['former'] = x
    elif m['current'] == x:
        m['current'] = ''
        m['change'] = day


def _today(memory, day, tape, slots):
    m = memory.copy()
    m['seen'] = memory['seen'][:]
    if not m['order']:
        # Break the symmetry of simultaneous initial checks using the first
        # job's first label. Each tool then has equal chance at each turn.
        i = int(tape[0])
        m['order'] = TOOLS[i:] + TOOLS[:i]
    _observe(m, day, _inspect(tape, slots))
    return m


def _planned_day(m, remaining):
    n, b = m['days'], m['budget']
    used = max(0, b-remaining)
    if b == len(DATES):
        return max(2, round(n*DATES[min(used,b-1)]/120))
    return max(2, round((used+1)*(n+1)/(b+1)))


def _next_check(m, day, remaining):
    # Re-plan from actual evidence and the balance AFTER today's experiment.
    if not remaining:
        return m['days'] + 1
    if not m['former']:
        return _planned_day(m, remaining)
    gap = (m['days']+1-day)/(remaining+1)
    if m['current']:
        # Check for recovery, with slightly earlier follow-up for a new alert.
        scale = 0.80 if day == m['change'] else 1.0
    else:
        # Recent recovery may instead indicate a change of the affected tool.
        scale = 0.72 if day == m['change'] else 1.0
    return day + max(1, round(scale*gap))


def _target(m, day):
    if m['current']:
        return m['current']
    def urgency(x):
        age = day-m['seen'][int(x)]
        if x == m['former']:
            # After recovery spend part of the budget looking for recurrence,
            # while still revisiting other tools.
            return 2.6*age
        if m['former']:
            return min(age, day-m['change']+20)
        return age
    return max(m['order'], key=urgency)


def choose(memory, day, remaining, tape, slots):
    if not remaining or day <= 1:
        return ''
    m = _today(memory, day, tape, slots)
    if m['current'] and m['seen'][int(m['current'])] == day:
        return ''
    due = m['due'] or _planned_day(m, remaining)
    if day < due and remaining < m['days']-day+1:
        return ''
    x = _target(m, day)
    if m['seen'][int(x)] == day:
        return ''
    return x*6 + TOOLS[(int(x)+1)%5]*5 + x


def update(memory, day, remaining, tape, slots, test, answer):
    m = _today(memory, day, tape, slots)
    _observe(m, day, _inspect(test, answer))
    # A cancelled test is not charged. An uninformative substitute is charged
    # but never counts as evidence for either presence or absence of a cap.
    changed = m['current'] != memory['current']
    refreshed = m['current'] and m['seen'][int(m['current'])] == day
    if test or changed or refreshed:
        m['due'] = _next_check(m, day, remaining-int(bool(test)))
    return m, m['current']
