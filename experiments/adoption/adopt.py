# Append to T41 A unchanged. The observer's proposal never takes the adopted table as input.
propose = decide
RULE = "V"


def decide(rgb):
    global incumbent, previous, sample, stamp, advantage
    action,reason = propose(rgb)
    j,proposal,y,status,request,explanation,nb,mask = action
    old = base
    goals = [(rgb[x*27+21]-40)//20 for x in range(7)]
    if not tick or status!=2:
        incumbent,previous,sample,stamp,advantage = old,None,set(),0,0
        event = "old"
    else:
        # propose() has ingested this value. previous and sample have not.
        pos = next(k for k in range(49) if rgb[27*(k//7)+3*(k%7)+1]==190)
        z = (rgb[27*(pos//7)+3*(pos%7)]-40)//20
        fresh = pos not in sample
        if RULE=="I":
            incumbent,stamp,event = proposal,tick,"now"
        elif RULE=="V":
            ok = (previous is not None and fresh and previous[pos]==z and old[pos]!=z)
            if ok:
                incumbent,stamp,event = previous,tick-1,"validated"
            elif incumbent[pos]!=z:
                event = "revoke" if stamp else "wait"
                incumbent,stamp = old,0
            else:
                event = "keep" if stamp else "wait"
        elif RULE=="L":
            incumbent = old[:]
            for k,v in evidence.items():
                incumbent[k] = v
            stamp,event = tick,"patch"
        elif RULE=="D":
            if previous is not None:
                advantage = advantage*0.75 + (previous[pos]==z) - (old[pos]==z)
            if advantage>0:
                incumbent,stamp,event = proposal,tick,"prefer-new"
            else:
                incumbent,stamp,event = old,0,"prefer-old"
        else:
            raise ValueError("rule")
        previous = proposal
        sample.add(pos)
    text = {"now":"采用当前提案","validated":"异位验证通过，采用上一步提案",
            "revoke":"已采用的表与实测矛盾，撤回","keep":"保留已验证版本",
            "wait":"待异位验证，使用旧表","patch":"只改本轮已测位置",
            "prefer-new":"近期预测支持提案","prefer-old":"近期证据不足，使用旧表",
            "old":"使用原标定"}[event]
    return [j,incumbent,settings(incumbent,goals),status,request,explanation,nb,mask,
            proposal,event,stamp,advantage],text+"。"+reason
