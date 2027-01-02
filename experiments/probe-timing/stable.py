# Append to T42 V. Count fresh, unchanged evidence, even before the first opportunity.
validate = decide


def decide(rgb):
    global spent, checked, was_check, last_proposal, stable
    if not tick_started(rgb):
        spent = checked = was_check = False
        last_proposal,stable = None,0
    before = set(sample) if last_proposal is not None else set()
    act,why = validate(rgb)
    j,p = act[0],act[8]
    if act[3]!=2:
        checked = False
        last_proposal,stable = None,0
    else:
        if was_check:
            checked = True
        if last_proposal!=p:
            stable = 0
        elif sample-before:
            stable += 1
        last_proposal = p
    was_check = act[4]=="recheck"
    if (checked and stable>=2 and not spent and act[4]=="test" and p!=act[1] and p[j]==base[j]):
        choices = [k for k in range(49) if k not in sample and p[k]!=base[k]]
        if choices:
            act[0] = max(choices,key=lambda k:abs(p[k]-base[k]))
            spent = True
            why = "提案稳定后改测，原定格 "+str(j)+"。"+why
    return act,why


def tick_started(rgb):
    return sum(rgb[27*(j//7)+3*(j%7)+1]==190 for j in range(49))!=49
