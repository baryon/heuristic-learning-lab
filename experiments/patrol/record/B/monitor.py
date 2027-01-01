"""Sparse inspection of five counters. No state outside the passed memory."""
TOOLS = '01234'


def start(days, budget):
    return dict(days=days, budget=budget, order=TOOLS, active='',
                previous='', seen=[1]*5, anchor=1, confirmations=0)


def _evidence(tape, slots):
    # Before the last read the only possible inversion is between a count
    # of six and a more recent count of five. The sum already consumes 11.
    if len(tape) != 12:
        return '', False
    prefix = tape[:-1]
    y = prefix[-1]
    if prefix.count(y) != 5:
        return '', False
    other = prefix.replace(y, '')
    x = other[0]
    if other != x*6 or tape[-1] not in (x, y):
        return '', False
    # In the normal order x is first and y second. Capping x reverses them.
    normal = '0' if tape[-1] == x else '1'
    return x, slots[-1] != normal


def _observe(m, day, tape, slots):
    x, positive = _evidence(tape, slots)
    if not x:
        return
    if positive:
        # At most one cap is possible. A positive also clears all other
        # suspicions and dates the last evidence that they were normal.
        same = m['active'] == x
        m['seen'] = [day]*5
        m['confirmations'] = m['confirmations']+1 if same else 1
        m['active'] = m['previous'] = x
        m['anchor'] = day
    else:
        m['seen'][int(x)] = day
        if m['active'] == x:
            m['active'] = ''
            m['confirmations'] = 0
            m['anchor'] = day


def _today(memory, day, tape, slots):
    m = dict(memory)
    m['seen'] = memory['seen'][:]
    if day == 1:
        # Tie-break in first-use order to avoid always delaying the same ID.
        m['order'] = ''.join(dict.fromkeys(tape + TOOLS))
    _observe(m, day, tape, slots)
    return m


def _due(m, remaining):
    end = m['days']
    if not m['previous']:
        # Two sweeps for 120 days and ten checks. Spread each sweep about
        # a trisection point, so a short episode can meet a scheduled test.
        total = max(m['budget'], remaining)
        i = total-remaining
        if total == 10:
            fraction = ((i//5+1) + (i%5-2)*0.19) / 3
        else:
            fraction = (i+1)/(total+1)
        due = 1 + round((end-1)*fraction)
    else:
        # Recompute after a confirmation, a withdrawal, or a subsequent
        # check. Keep a tail interval in case the state changes again.
        a = m['anchor']
        interval = (end+1-a)/(remaining+1)
        if m['confirmations'] == 1 and remaining >= 3:
            interval *= 0.8
        due = a + max(1, round(interval))
    return min(due, end-remaining+1)


def _probe(x):
    y = TOOLS[(int(x)+1)%5]
    return x*6 + y*5 + x


def choose(memory, day, remaining, tape, slots):
    if remaining <= 0 or day == 1:
        return ''
    m = _today(memory, day, tape, slots)
    if day < _due(m, remaining):
        return ''
    if m['active']:
        x = m['active']
        return '' if m['seen'][int(x)] == day else _probe(x)

    # After recovery, give the previously capped counter extra weight
    # while retaining coverage of counters not checked for a long time.
    def priority(x):
        age = day - m['seen'][int(x)]
        return age * (2 if x == m['previous'] else 1)
    x = max(m['order'], key=priority)
    return _probe(x) if priority(x) else ''


def update(memory, day, remaining, tape, slots, test, answer):
    m = _today(memory, day, tape, slots)
    if test:
        _observe(m, day, test, answer)
        if m['previous'] and not m['active']:
            m['anchor'] = day
    return m, m['active']
