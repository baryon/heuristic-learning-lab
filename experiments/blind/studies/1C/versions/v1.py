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

    # Every sequence for which perfect play is lost costs at least
    # its weight. Minimize this lost weight under gradual revelation.
    def tight(group,prefix,mask,target):
        remaining=50000
        cache={}
        def lost(g,p,m):
            nonlocal remaining
            if (p,m) in solved: return 0
            key=p,m,tuple(g)
            if key in cache: return cache[key]
            remaining-=len(g)
            if remaining<0: raise ValueError
            t=m.bit_count()
            total=0
            support={}
            fits=[]
            for s in g:
                w=weights[s]
                total+=w
                bits=roll(s[t:],0).get(m,0)
                fits.append((s,bits))
                while bits:
                    b=bits&-bits
                    bits^=b
                    support[b]=support.get(b,0)+w
            if len(g)==1:
                return 0 if support else total
            least=total
            for b in sorted(support,key=support.get,reverse=True):
                missed=total-support[b]
                if missed>=least: break
                remaining-=len(g)
                if remaining<0: raise ValueError
                parts={}
                for s,bits in fits:
                    if b&bits:
                        parts.setdefault(s[:len(p)+1],[]).append(s)
                # A singleton that passed the filter has an exact suffix.
                for q,part in parts.items():
                    if len(part)>1:
                        missed+=lost(part,q,m|b)
                        if missed>=least: break
                least=min(least,missed)
                if not least: break
            cache[key]=least
            return least
        try:
            return lost(group,prefix,mask)==target
        except ValueError:
            return False

    def turn(mask,prefix,budget):
        nonlocal work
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
            if (k==1 and budget>1 and 0<answer[0]<INF
                    and tight(group,prefix,mask,answer[0])):
                break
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
