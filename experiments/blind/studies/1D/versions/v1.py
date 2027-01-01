ALL=(1<<12)-1
INF=10**16

def make(lines,seen):
    n=len(seen)
    # Canonicalize equal lines by using earlier indices first.
    same={}
    after=[0]*12
    bad=[[0]*12 for c in range(4)]
    for i in range(11,-1,-1):
        key=i//6,lines[i]
        after[i]=same.get(key,0)
        same[key]=1<<i
        for c in range(4):
            bad[c][i]=sum((x!=c)<<j for j,x in enumerate(lines[i])) << (6 if i<6 else 0)

    # Remove a line from the end of a potential order.
    removals={}
    work=0
    def moves(mask,c):
        key=(mask<<2)|c
        if key not in removals:
            rows=[[],[],[],[],[],[],[]]
            bits=mask
            while bits:
                b=bits&-bits
                bits^=b
                i=b.bit_length()-1
                if not mask & after[i]:
                    rows[(mask & bad[c][i]).bit_count()].append(b)
            removals[key]=rows
        return removals[key]

    # Count all hidden orders consistent with the visible prefix.
    freq=[3-seen.count(c) for c in range(4)]
    weights={}
    fixed={0:1}
    def finish(m):
        if m not in fixed:
            fixed[m]=sum(finish(m^b) for b in moves(m,seen[m.bit_count()-1])[0])
        return fixed[m]

    def explore(seq,states):
        if len(seq)==12-n:
            total=sum(weight*finish(mask) for mask,weight in states.items())
            if total:
                weights[seen+seq]=total
            return
        for c,r in enumerate(freq):
            if not r: continue
            prev={}
            for m,num in states.items():
                for b in moves(m,c)[0]:
                    p=m^b
                    prev[p]=prev.get(p,0)+num
            if prev:
                freq[c]-=1
                explore(bytes([c])+seq,prev)
                freq[c]+=1
    explore(b'',{ALL:1})

    # Deterministic suffix subproblem. For every feasible already-used
    # set, collect all next moves within the mismatch budget.
    endings={}
    def roll(seq,k):
        nonlocal work
        if not seq: return {ALL:0}
        key=seq,k
        if key in endings: return endings[key]
        possible={}
        for d in range(k+1):
            later=roll(seq[1:],k-d)
            work+=len(later)
            if work>750000:
                raise ValueError
            for mask in later:
                for b in moves(mask,seq[0])[d]:
                    p=mask^b
                    possible[p]=possible.get(p,0)|b
        endings[key]=possible
        return possible

    memo={}
    solved={}
    # One decision for each shared visible prefix. Child groups correspond
    # to the possible colors revealed immediately after that decision.
    # Only accept a plan if every group stays within its remaining budget.
    def best(group,prefix,mask,k):
        nonlocal work
        if mask==ALL: return 0,0
        state=(prefix,mask)
        if state in solved: return solved[state]
        key=prefix,mask,k
        if key in memo: return memo[key]
        t=mask.bit_count()
        common=ALL
        for seq in group:
            common &= roll(seq[t:],k).get(mask,0)
            if not common:
                memo[key]=(INF,0)
                return INF,0
        c=prefix[t]
        weight=sum(weights[s] for s in group)
        if len(group)==1:
            s=group[0][t:]
            for d in range(k+1):
                bits=roll(s,d).get(mask,0)
                if bits:
                    memo[key]=(weight*d,bits&-bits)
                    return memo[key]

        est={}
        while common:
            b=common&-common
            common^=b
            est[b]=k*weight
        for s in group:
            for d in range(k):
                bits=roll(s[t:],d).get(mask,0)
                for b in est:
                    if bits&b: est[b]-=weights[s]
        # Each bound adds the best cost if the entire sequence were
        # revealed after choosing the next move. Observations arrive
        # gradually, so the actual loss cannot be any smaller.
        parts={}
        for s in group:
            parts.setdefault(s[:len(prefix)+1],[]).append(s)
        answer=INF,0
        for b in sorted(est,key=est.get):
            if est[b]>=answer[0]: break
            d=(mask&bad[c][b.bit_length()-1]).bit_count()
            loss=d*weight
            for p,subset in parts.items():
                loss+=best(subset,p,mask^b,k-d)[0]
                if loss>=answer[0]:break
            if loss<answer[0]:
                answer=(loss,b)
                if not loss:
                    solved[state]=answer
                    return answer
        memo[key]=answer
        return answer

    # A feasible one-error plan bounds the clipped optimum from above.
    # Every child suffix table at costs 0 and 1 already exists if the
    # one-error search succeeded. Do not spend the full search's work.
    clipped={}
    effort=0
    def bound(group,prefix,mask,cap):
        nonlocal effort
        if mask==ALL or (prefix,mask) in solved:
            return 0
        key=prefix,mask,cap
        if key in clipped: return clipped[key]
        upper=memo.get((prefix,mask,cap-1),(INF,0))[0]
        if not upper: return 0
        effort+=len(group)
        if effort>50000: raise ValueError
        weight=sum(weights[s] for s in group)
        full=cap*weight
        upper=min(upper,full)
        t=mask.bit_count()
        # A move saves at most cap minus the perfect-information loss,
        # or zero for a sequence that would already hit the cap.
        gain={}
        for s in group:
            suffix=s[t:]
            for d in range(cap):
                bits=endings[suffix,d].get(mask,0)
                while bits:
                    b=bits&-bits
                    bits^=b
                    gain[b]=gain.get(b,0)+weights[s]
        parts={}
        for b in sorted(gain,key=gain.get,reverse=True):
            if full-gain[b]>=upper: break
            if not parts:
                for s in group:
                    parts.setdefault(s[:len(prefix)+1],[]).append(s)
            d=(mask&bad[prefix[t]][b.bit_length()-1]).bit_count()
            # Positive gain implies d < cap. The paid error reduces the
            # cap in every child, including those with no exact finish.
            loss=d*weight
            for p,subset in parts.items():
                loss+=bound(subset,p,mask^b,cap-d)
                if loss>=upper: break
            if loss<upper: upper=loss
        clipped[key]=upper
        return upper

    def turn(mask,prefix,budget):
        nonlocal work,effort
        effort=0
        work=0
        group=[s for s in weights if s.startswith(prefix)]
        key=prefix,mask
        answer=(INF,0)
        for k in sorted({0,min(1,budget),budget}):
            try:
                answer=min(answer,best(group,prefix,mask,k))
            except ValueError:
                break
            if key in solved: break
            if k==1 and budget>1 and 0<answer[0]<INF:
                try:
                    if bound(group,prefix,mask,2)==answer[0]: break
                except ValueError:
                    pass
        return answer,len(group),work
    return turn,bad


# The red channels of all palette entries are distinct.
DYE={246:0,30:1,255:2,146:3}
game=[]

def decide(rgb):
    def red(x,y):
        return rgb[3*(y*46+x)]

    slots=[red(5+i*3,25) for i in range(12)]
    t=slots.count(20)
    shown=bytes(DYE[x] for x in slots if x in DYE)
    if t==0:
        rows=[bytes(DYE[red(3+3*c,4+3*r)] for c in range(6)) for r in range(6)]
        lines=rows+[bytes(col) for col in zip(*rows)]
        turn,bad=make(lines,shown)
        game[:]=[turn,bad,0,0,b'']
    turn,bad,mask,errors,history=game
    prefix=history+shown
    answer,n,work=turn(mask,prefix,max(0,4-errors))
    bit=answer[1]
    if bit:
        action=bit.bit_length()-1
        reason='兼容供线序列%d种，按剩余容错和加权终局分选择'%n
    else:
        action=min((i for i in range(12) if not mask>>i&1),
                   key=lambda i: ((bad[shown[0]][i]&mask).bit_count(),
                                  bad[shown[0]][i].bit_count()))
        bit=1<<action
        reason='先减少已无法再覆盖的错格'
    errors+=(mask&bad[shown[0]][action]).bit_count()
    game[2:]=[mask|bit,errors,history+shown[:1]]
    return action,reason
