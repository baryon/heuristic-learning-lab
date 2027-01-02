validate = decide


def decide(rgb):
    global checked, spent, was_check, history
    act,why = validate(rgb)
    if tick==0:
        checked = spent = was_check = False
        history = []
        pos,z = None,None
    else:
        pos = history[-1][2][0]
        z = (rgb[27*(pos//7)+3*(pos%7)]-40)//20
    if act[3]!=2:
        checked = False
    elif was_check:
        checked = True
    was_check = act[4]=="recheck"
    history.append([pos,z,act])
    j,p = act[0],act[8]
    if checked and not spent and act[4]=="test" and p!=act[1] and p[j]==base[j]:
        choices = [k for k in range(49) if k not in sample and p[k]!=base[k]]
        if choices:
            k = max(choices,key=lambda k:abs(p[k]-base[k]))
            goals = [(rgb[x*27+21]-40)//20 for x in range(7)]
            if fire(history,goals,k):
                act[0] = k
                spent = True
                why = "按条件改测，原定格 "+str(j)+"。"+why
    return act,why
