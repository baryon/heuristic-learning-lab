# All cabinet-specific state lives in a call or its returned closure.
_abc = '01234'


def _ops(k):
    x = _abc[k]
    rest = _abc[:k] + _abc[k + 1:]
    return (
        x + rest,
        rest[:1] + x + rest[1:],
        x + _abc[1:k] + '0' + _abc[k + 1:],
        _abc,
        rest[:2] + x + rest[2:],
        rest[:k - 1] + x + rest[k - 1:],
        _abc[:k + 1][::-1] + _abc[k + 1:],
        rest + x,
        x + rest[::-1],
        _abc[k:] + _abc[:k],
        _abc[::-1],
        _abc[1:] + '0',
        rest[:3] + x + rest[3:]
    )


_op3 = _ops(3)
_op4 = _ops(4)
_def = ('01234', '10234', '20134', '30124', '40123')
_sec = (_def[0], _def[1], _def[2], _op3[1], _op4[1])


def _rules():
    # (prior, trigger, permutations on trigger, otherwise)
    rows = []
    def add(w, c, a, b=None, off=_def):
        if b is None:
            b = a
        rows.append((w, c, _def[:3] + (_op3[a], _op4[b]), off))

    add(150, 'all', 0)
    add(110, 'all', 1)
    add(110, 'all', 2)
    add(105, 'even', 1)
    add(104, 'deep', 1)
    add(101, 'x2', 1)
    add(100, 'p4', 0, 3)
    # Start with simple variants. Small weights express weaker preferences.
    add(36, 'odd', 1)
    for x in '0134':
        add(34, 'x' + x, 1)
    for c, w in [('even', 28), ('odd', 24), ('deep', 26),
                 ('shallow', 19), ('same', 21), ('p4', 22), ('p3', 21),
                 ('dif', 14), ('prevlow', 8), ('prevhigh', 10)]:
        for a in (1, 2, 3, 4):
            if a == 1 and c in ('even', 'odd', 'deep'):
                continue
            add(w if a < 3 else w * 0.62, c, a)
    for j in _abc:
        for a in (2, 3, 4):
            add(21 if a == 2 else 11, 'x' + j, a)
        for a in (1, 2, 3):
            add(7, 'u' + j, a)
            if j in '012':
                add(9, 'p' + j, a)
        add(9, 'n' + j, 1)
        for c in ('x' + j, 'p' + j):
            if c not in ('p3','p4'):
                add(7, c, 1, 0)
                add(7, c, 0, 1)
    for j in '34':
        for a in (1, 2, 3, 4):
            add(20 if a < 4 else 9, 'p' + j, a, 0)
            if (j,a) != ('4',3):
                add(20 if a < 4 else 9, 'p' + j, 0, a)
    for c in ('even','odd','deep','shallow'):
        for a in (1, 2, 3):
            add(12, c, a, 0)
            add(12, c, 0, a)
            if a != 1:
                add(8, c, a, off=_sec)
    for c in ('third','mod1','mod2','prior','alt','after','early',
              'last','first','firstdeep','triple','twoback','backeven',
              'xeven','xodd','small','large','priorx','new','repeat',
              'before3','before4','pair','other','shallow2'):
        for a in (1, 2, 3):
            add(10 if a == 1 else 4, c, a)
    # Independent actions for positions 3 and 4.
    seen = set()
    for a in range(len(_op3)):
        for b in range(len(_op4)):
            pair = _op3[a], _op4[b]
            if pair in seen:
                continue
            seen.add(pair)
            if a == b and a < 3:
                continue
            w = 31 if a == b else 26 if max(a, b) < 5 else 13 if min(a,b)==0 else 5
            add(w, 'all', a, b)
    for c in ('all','even','odd','deep','p2','p3','p4','x2'):
        for a in (0,1,2,3):
            for mid in ('02134','21034','01234'):
                on = _def[:2] + (mid, _op3[a], _op4[a])
                rows.append((14 if c=='all' else 3,c,on,_def))
    # Lower-priority hypotheses: non-default background and grouped triggers.
    for c in ('even','odd','deep','same','p3','p4','x0','x1','x2','x3','x4'):
        for a in (1,2,3):
            base = _def[:3] + (_op3[a], _op4[a])
            for b in (1,2,3):
                if a != b:
                    add(3, c, b, off=base)
    for g in ('01','02','03','04','12','13','14','23','24','34'):
        for a in (1,2):
            if g not in ('01','13','34'):
                add(4, 'set' + g, a)
            if g != '34':
                add(3, 'pre' + g, a)
            add(3, 'set' + ''.join(x for x in _abc if x not in g), a)
    for c in ('peven','podd','dplus','dbegin','dend','twice','every4',
              'four1','four2','four3','upeven','upodd','paireven','pairodd'):
        for a in (1,2,3):
            add(5 if a == 1 else 2,c,a)
    # Include position 2 for whole families of ordinary transformations.
    for j in _abc:
        for a,mid in ((1,'02134'),(2,'21034'),(3,'01234')):
            rows.append((5,'x'+j,_def[:2]+(mid,_op3[a],_op4[a]),_def))
    return tuple(sorted(rows,key=lambda r:-r[0]))


_ruleset = _rules()


def _run(m, t, expected=''):
    _, c, on, off = m
    order = _abc
    p = q = -1
    u = ''
    d = 0
    y = ''
    for i, x in enumerate(t):
        k = order.index(x)
        if expected and expected[i] != str(k):
            return ''
        if not expected:
            y += str(k)
        if k == 1:
            order = x + order[0] + order[2:]
        elif k >= 2:
            if c == 'all': ok = True
            elif c == 'even': ok = i % 2
            elif c == 'odd': ok = not i % 2
            elif c == 'deep': ok = p > 2
            elif c == 'shallow': ok = p < 3
            elif c[0] == 'x' and len(c) == 2: ok = c[1] == x
            elif c[0] == 'p' and len(c) == 2: ok = c[1] == str(p)
            elif c[0] == 'u' and len(c) == 2: ok = c[1] == u
            elif c[0] == 'n' and len(c) == 2: ok = c[1] != x
            elif c == 'same': ok = k == p
            elif c == 'dif': ok = p != k
            elif c == 'prevlow': ok = u in ('0','1','2')
            elif c == 'prevhigh': ok = u in ('3','4')
            elif c == 'third': ok = i % 3 == 2
            elif c == 'mod1': ok = i % 3 == 0
            elif c == 'mod2': ok = i % 3 == 1
            elif c == 'prior': ok = d > 0
            elif c == 'alt': ok = d % 2 == 1
            elif c == 'after': ok = i >= 3
            elif c == 'early': ok = i < 3
            elif c == 'last': ok = i >= 4
            elif c == 'first': ok = i == 0
            elif c == 'firstdeep': ok = d == 0
            elif c == 'triple': ok = p >= 3 and q >= 3
            elif c == 'twoback': ok = q >= 3
            elif c == 'backeven': ok = d % 2 == 0
            elif c == 'xeven': ok = x in '024'
            elif c == 'xodd': ok = x in '13'
            elif c == 'small': ok = x < '2'
            elif c == 'large': ok = x > '2'
            elif c == 'priorx': ok = i >= 2 and x == t[i-2]
            elif c == 'new': ok = x not in t[:i]
            elif c == 'repeat': ok = x in t[:i]
            elif c == 'before3': ok = order[0] == '3'
            elif c == 'before4': ok = order[0] == '4'
            elif c == 'pair': ok = p >= 3 and p != k
            elif c == 'other': ok = 0 <= p < 3
            elif c == 'shallow2': ok = p >= 2
            elif c == 'peven': ok = p >= 0 and p % 2 == 0
            elif c == 'podd': ok = p >= 0 and p % 2 == 1
            elif c == 'dplus': ok = d >= 2
            elif c == 'dbegin': ok = p >= 3 and q < 3
            elif c == 'dend': ok = p < 3 and q >= 3
            elif c == 'twice': ok = d == 1
            elif c == 'every4': ok = i % 4 == 3
            elif c == 'four1': ok = i % 4 == 0
            elif c == 'four2': ok = i % 4 == 1
            elif c == 'four3': ok = i % 4 == 2
            elif c == 'upeven': ok = u in ('0','2','4')
            elif c == 'upodd': ok = u in ('1','3')
            elif c == 'paireven': ok = p >= 3 and i % 2 == 1
            elif c == 'pairodd': ok = p >= 3 and i % 2 == 0
            elif c[:3] == 'set': ok = x in c[3:]
            else: ok = str(p) in c[3:]
            perm = (on if ok else off)[k]
            if perm == _def[k]:
                order = x + order[:k] + order[k + 1:]
            elif perm == _sec[k]:
                order = order[0] + x + order[1:k] + order[k + 1:]
            elif perm != _abc:
                order = ''.join(order[int(j)] for j in perm)
        if k >= 3:
            d += 1
        q, p, u = p, k, x
    return expected or y


_trials = tuple('''
42310430 32414020 32140324 34210242 34203424 42314122 33214013 43412042 34204121 34420130
43312423 43421341 43142030 32140310 42113043 31420301 42130410 43321041 43121431 34202131
42313424 32410424 32401341 32414030 32412040 34200141 43212412 34120140 34204134 42314303
42321242 23140210 32413040 32410430 43120414 43123010 24130212 32414324 34210230 34212342
42314212 31420141 32404124 42130323 34241324 43012421 32410201 24314234 34213424 34214020
32413242 34210421 34203120 34213403 32401320 34241021 34241314 42130413 42314232 43124014
34214021 42104323 42312434 34203423 32140423 34214130 32134014 34242102 34204120 32413243
34203121 34241342 34243023 32413201 34203420 43123413 34120323 42103423 34210341 34231424
34210233 42310232 34203143 34212324 32041310 34203210 32140331 32413204 34212004 34230212
43120311 43203121 32414022 32412031 34120422 42130434 32413140 34203432 42301430 42130102
'''.split())
# Immutable predictions for the designed trials; no observations cached.
_signatures = tuple(tuple(_run(m, t) for m in _ruleset) for t in _trials)


def _perms(s):
    if not s:
        yield ''
    for x in s:
        for tail in _perms(s.replace(x,'')):
            yield x + tail


def _options():
    perms = tuple(_perms(_abc))
    return tuple(tuple(tuple((p, tuple(map(int,p))) for p in perms if p[j] == x)
                       for x in _abc) for j in range(5))


_possible = _options()


def _fixed(t, y, test='', answers=''):
    # Filter a previously unconstrained permutation with the next reading.
    pairs = [(None, None)]
    for tape, slots in ((t,y),(test,answers)):
        if not tape:
            continue
        rows = [(_abc, a, b) for a,b in pairs]
        for i in range(len(tape)-1):
            k = int(slots[i])
            j = int(slots[i+1])
            x = tape[i+1]
            new = []
            for s, a, b in rows:
                if s[k] != tape[i]:
                    continue
                if k < 3:
                    z = s[k] + s[:k] + s[k+1:]
                    if z[j] == x:
                        new.append((z, a, b))
                    continue
                op = a if k == 3 else b
                if op is None:
                    for option in _possible[j][s.index(x)]:
                        r = option[1]
                        z = s[r[0]] + s[r[1]] + s[r[2]] + s[r[3]] + s[r[4]]
                        new.append((z, option if k == 3 else a, option if k == 4 else b))
                else:
                    r = op[1]
                    if s[r[j]] == x:
                        z = s[r[0]] + s[r[1]] + s[r[2]] + s[r[3]] + s[r[4]]
                        new.append((z, a, b))
            rows = new
            if not rows:
                return []
        pairs = [(a,b) for s,a,b in rows if s[int(slots[-1])] == tape[-1]]
    return [(a[0] if a else _def[3], b[0] if b else _def[4]) for a,b in pairs]


def _fixed_model(pair):
    a, b = pair
    return 1, 'all', _def[:3] + (a,b), _def


def _simplicity(pair):
    a,b = pair
    return (int(a in _op3) + int(b in _op4),
            int(a[0] == '3') + int(b[0] == '4'),
            sum(x == y for x,y in zip(a+b,'3012440123')))


def probe(tape, slots):
    live = [i for i,m in enumerate(_ruleset) if _run(m,tape,slots)]
    if not live:
        pairs = sorted(_fixed(tape,slots),key=_simplicity,reverse=True)
        if len(pairs) > 1:
            models = [_fixed_model(p) for p in pairs[:16]]
            return max(_trials[:32], key=lambda t:len({_run(m,t) for m in models}))
        return _trials[0]
    best = (-1, -1)
    trial = _trials[0]
    for t, signatures in zip(_trials, _signatures):
        seen = set()
        old = gain = 0
        for j in live:
            z = signatures[j]
            if z not in seen:
                seen.add(z)
                old += j < 7
                gain += _ruleset[j][0]
        if (old,gain) > best:
            best = old,gain
            trial = t
    return trial


def fit(tape, slots, test, answers):
    for i,m in enumerate(_ruleset):
        if _run(m,tape,slots) and (not test or _run(m,test,answers)):
            return i >= 7, lambda t: _run(m,t)
    fixed = _fixed(tape,slots,test,answers)
    if fixed:
        m = _fixed_model(max(fixed,key=_simplicity))
    else:
        def utility(rule):
            score = rule[0] * 0.001
            for t,y in ((tape,slots),(test,answers)):
                equal = [a == b for a,b in zip(y,_run(rule,t))]
                score += sum(equal) + 0.5 * (equal.index(False) if False in equal else len(t))
            return score
        m = max(_ruleset,key=utility)
    return True, lambda t: _run(m,t)
