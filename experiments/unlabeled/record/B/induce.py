# A rule pairs a tuple of slot permutations with a condition.
def _permutation(text):
    return tuple(map(int, text))


def _pair(a, b, c="20134", d="10234"):
    return tuple(map(_permutation, ("01234", d, c, a, b)))


_front = _pair("30124", "40123")
_second = _pair("03124", "04123")
_swap = _pair("31204", "41230")
_stay = _pair("01234", "01234")
_third = _pair("01324", "01423")
_left = _pair("01324", "01243")
_end = _pair("01243", "01234")
_basic = (_front, _second, _swap, _stay, _third, _left, _end)
_all = lambda i, j, c, p, n, r: True
_even = lambda i, j, c, p, n, r: i % 2 == 1
_last = lambda i, j, c, p, n, r: j == p == 4
_high = lambda i, j, c, p, n, r: p >= 3


def _by_tool(x):
    return lambda i, j, c, p, n, r: c == x


def _by_prev(x):
    return lambda i, j, c, p, n, r: p == x


def _by_phase(period, phase):
    return lambda i, j, c, p, n, r: (i + 1) % period == phase


def _by_count(period, phase):
    return lambda i, j, c, p, n, r: (n + 1) % period == phase


_tools = tuple(_by_tool(x) for x in '01234')
_odd = lambda i, j, c, p, n, r: i % 2 == 0
_prev4 = _by_prev(4)
_prev3 = _by_prev(3)
_same = lambda i, j, c, p, n, r: p == j
_twothrees = lambda i, j, c, p, n, r: p == j == 3
_evenhigh = _by_count(2, 0)
_oddhigh = _by_count(2, 1)
_gates = (_all, _even, _odd, _high, _prev4, _prev3, _last, _same,
          _twothrees, _evenhigh, _oddhigh) + _tools + (
    lambda i, j, c, p, n, r: c in "024",
    lambda i, j, c, p, n, r: c in "13",
    lambda i, j, c, p, n, r: p < 3,
    lambda i, j, c, p, n, r: j == 3,
    lambda i, j, c, p, n, r: j == 4,
    lambda i, j, c, p, n, r: j == 4 and p >= 3,
    lambda i, j, c, p, n, r: j == 3 and p >= 3,
    lambda i, j, c, p, n, r: j == 4 and p == 3,
    lambda i, j, c, p, n, r: j == 3 and p == 4,
    lambda i, j, c, p, n, r: n == 0,
    lambda i, j, c, p, n, r: n > 0,
    lambda i, j, c, p, n, r: p >= 2,
    lambda i, j, c, p, n, r: c in "34",
    lambda i, j, c, p, n, r: c in "012",
    lambda i, j, c, p, n, r: r % 2 == 1,
    lambda i, j, c, p, n, r: r >= 2,
    lambda i, j, c, p, n, r: i == 0,
    lambda i, j, c, p, n, r: i > 0,
) + tuple(_by_phase(x, y) for x in (3, 4) for y in range(x)) + tuple(
    _by_count(3, y) for y in range(3)) + tuple(_by_prev(x) for x in (0, 1, 2))


def _roll(rule, tape, check=''):
    action, when = rule
    order = '01234'
    prev = -1
    n = run = 0
    out = ''
    for i, c in enumerate(tape):
        j = order.index(c)
        if check:
            if check[i] != '01234'[j]:
                return False
        else:
            out += '01234'[j]
        if j >= 3:
            perm = action[j] if when(i, j, c, prev, n, run) else _front[j]
            n += 1
            run += 1
        else:
            run = 0
            perm = action[j]
        a, b, d, e, f = perm
        order = order[a] + order[b] + order[d] + order[e] + order[f]
        prev = j
    return True if check else out


_oldset = ((_front, _all), (_second, _all), (_swap, _all), (_second, _even),
           (_stay, _last), (_second, _tools[2]), (_second, _high))


def _pool():
    models = list(_oldset)
    def add(action, when):
        if (action, when) not in models:
            models.append((action, when))
    for a in (_stay, _left, _third, _end):
        add(a, _all)
    for g in (_odd, _prev4, _prev3, _same, _evenhigh, _oddhigh, _last, _twothrees) + _tools + _gates[16:21] + _gates[34:37]:
        add(_second, g)
    for g in (_high, _prev4, _prev3, _same, _twothrees, _even, _odd) + _gates[19:25]:
        add(_stay, g)
    for g in (_high, _prev4, _even, _odd, _last, _same) + _tools:
        add(_swap, g)
    for a in (_second, _stay, _swap, _left):
        for b in (_front, _second, _stay, _swap, _left):
            add(a[:4] + b[4:], _all)
            add(b[:4] + a[4:], _all)
    return tuple(models)


_poolset = _pool()

# The remaining families include one-slot changes and calendar or count conditions.
def _families():
    models = list(_poolset)
    def add(action, when=_all):
        if (action, when) not in models:
            models.append((action, when))
    for g in _gates:
        add(_second, g)
    for g in _gates:
        add(_stay, g)
    for a in _basic:
        for b in _basic:
            add(a[:4] + b[4:])
    for a in (_swap, _left, _third, _end):
        for g in _gates:
            add(a, g)
    for a in (_front, _second, _swap, _stay, _left, _third):
        for d in ('10234', '01234'):
            for c in ('20134', '02134', '21034', '01234'):
                add(_pair('30124', '40123', c, d)[:3] + a[3:])
    for a, b in (
        ('12304', '12340'), ('32104', '43210'), ('30214', '40213'),
        ('03142', '04132'), ('31240', '41203'), ('30142', '40132'),
        ('34012', '40123'), ('12340', '12340'), ('40123', '40123'),
        ('30124', '30124'), ('01243', '01243'), ('03124', '01423'),
        ('32104', '40123'), ('30124', '43210'), ('32014', '43012'),
    ):
        add(_pair(a, b))
    return tuple(models)


_models = _families()
_candidates = tuple((
    '32140314 34213424 32410240 32414020 34213422 42310232 43120313 '
    '32410241 34213423 42331021 43120312 44231021 32410242 34213413 '
    '42123031 43204142 32410204 34213431 30421041 33241021 42104323 '
    '43120310 31420140 44231023 30024101 30042140 30124324 34104234 '
    '43021404 34012421 34204123 42310243 31403212 43120231'
).split())
_tests = tuple(t for t in _candidates if len({_roll(m, t) for m in _oldset}) == 7)
_profiles = tuple(tuple(_roll(m, t) for m in _models) for t in _tests)


def _perms(remaining):
    if not remaining:
        yield ()
    for x in remaining:
        for tail in _perms(tuple(y for y in remaining if y != x)):
            yield (x,) + tail


def _ranked(j):
    def rank(p):
        for k, a in enumerate(_basic):
            if a[j] == p:
                return k
        return 9 + min(sum(x != y for x, y in zip(a[j], p)) for a in _basic)
    return tuple(sorted(_perms((0, 1, 2, 3, 4)), key=rank))


_rank3 = _ranked(3)
_rank4 = _ranked(4)
_indices = tuple(tuple(tuple(tuple(x for x in a if x[k] == v)
                           for v in range(5)) for k in range(5))
                 for a in (_rank3, _rank4))


def _fixed(tape, slots, test, answers):
    # The next observation specifies one image of a still-unknown permutation.
    records = ((tape, slots), (test, answers))
    def walk(seq, i, order, actions):
        while seq < 2:
            t, s = records[seq]
            if i == len(t):
                seq += 1
                i, order = 0, '01234'
                continue
            j = int(s[i])
            if order[j] != t[i]:
                return
            if i + 1 == len(t):
                i += 1
                continue
            perm = actions[j]
            if perm is None:
                k, v = int(s[i + 1]), order.index(t[i + 1])
                for p in _indices[j - 3][k][v]:
                    sub = actions[:j] + (p,) + actions[j + 1:]
                    yield from walk(seq, i, order, sub)
                return
            a, b, c, d, e = perm
            order = order[a] + order[b] + order[c] + order[d] + order[e]
            i += 1
        yield tuple(p or _front[k] for k, p in enumerate(actions)), _all
    return walk(0, 0, '01234', _front[:3] + (None, None))


def _subset_gate(group, use_tool):
    if use_tool:
        return lambda i, j, c, p, n, r: c in group
    return lambda i, j, c, p, n, r: p in group


def _at_slot(g, slot):
    return lambda i, j, c, p, n, r: j == slot and g(i, j, c, p, n, r)


def _refinements():
    # Search less common compound conditions only when the main families fail.
    for action in (_second, _stay, _swap):
        for slot in (3, 4):
            for g in (_even, _odd, _evenhigh, _oddhigh) + _tools:
                yield action, _at_slot(g, slot)
        for size in (2, 3, 4):
            for mask in range(1, 31):
                group = tuple(k for k in range(5) if mask & (1 << k))
                if len(group) == size:
                    yield action, _subset_gate(tuple(map(str, group)), True)
                    yield action, _subset_gate(group, False)


_refined = tuple(_refinements())


def _weight(k):
    if k < 7:
        return 30
    if k < len(_poolset):
        return 4
    if k < 155:
        return 2
    return 1


def probe(tape, slots):
    live = [(k, _weight(k)) for k, m in enumerate(_models) if _roll(m, tape, slots)]
    extra = []
    if not live or live[0][0] >= len(_poolset):
        for rule in _fixed(tape, slots, '', ''):
            extra.append(rule)
            if len(extra) == 24:
                break
    best = None
    choice = _tests[0]
    for t, profile in zip(_tests, _profiles):
        buckets = {}
        loss = 0
        for k, weight in live:
            answer = profile[k]
            mass = buckets.get(answer, 0)
            loss += mass * weight
            buckets[answer] = mass + weight
        for m in extra:
            answer = _roll(m, t)
            mass = buckets.get(answer, 0)
            loss += mass
            buckets[answer] = mass + 1
        if best is None or loss < best:
            best = loss
            choice = t
    return choice


def fit(tape, slots, test, answers):
    for k, model in enumerate(_models):
        if _roll(model, tape, slots) and (not test or _roll(model, test, answers)):
            return k >= 7, lambda t: _roll(model, t)
    for model in _refined:
        if _roll(model, tape, slots) and (not test or _roll(model, test, answers)):
            return True, lambda t: _roll(model, t)
    model = next(_fixed(tape, slots, test, answers), None)
    if model is None:
        def loss(m):
            a = _roll(m, tape) + _roll(m, test)
            return sum(x != y for x, y in zip(a, slots + answers))
        model = min(_models, key=loss)
    return True, lambda t: _roll(model, t)
