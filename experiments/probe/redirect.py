# Appended to unmodified T42 V. Change one requested test, after the recheck.
validate = decide


def decide(rgb):
    global checked, spent, was_check
    act,why = validate(rgb)
    if tick==0:
        checked = spent = was_check = False
    if act[3]!=2:
        checked = False
    elif was_check:
        checked = True
    was_check = act[4]=="recheck"
    j,p = act[0],act[8]
    if (checked and not spent and act[4]=="test" and p!=act[1] and p[j]==base[j]):
        choices = [k for k in range(49) if k not in sample and p[k]!=base[k]]
        if choices:
            act[0] = max(choices,key=lambda k:abs(p[k]-base[k]))
            spent = True
            why = "改测分歧格，原定格 "+str(j)+"。"+why
    return act,why
