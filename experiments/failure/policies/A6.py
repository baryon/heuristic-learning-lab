models=[]
left=200

def init(red):
    global near
    near=[]
    cells=[]
    for i in range(64):
        r,c=divmod(i,8)
        n=(i-1 if c else i, i+8 if r<7 else i,
           i+1 if c<7 else i, i-8 if r else i)
        near.append(n)
        if red[i]!=237 and i!=63:
            cells.append((i,*n))

    # Store failure probabilities with each possible remaining move budget.
    for k in range(11):
        p=(100+17*k)/300
        q=(1-p)*.5
        v=[1.]*63+[0.]
        table=[v]
        for _ in range(199):
            w=v.copy()
            for i,l,d,r,u in cells:
                a,b,c,e=v[l],v[d],v[r],v[u]
                x=p*(a if a<c else c)+q*(b+e)
                y=p*(b if b<e else e)+q*(a+c)
                w[i]=x if x<y else y
            table.append(w)
            v=w
        models.append([p,q,1.5 if k==0 else 1.,table])

def decide(rgb):
    global left,last,action
    red=rgb[::3]
    pos=red.index(80)
    if not models:
        init(red)
    else:
        # Multiple outcomes can hit walls at a corner.
        n=near[last]
        hit=n[action]==pos
        side=(n[action-1]==pos)+(n[(action+1)%4]==pos)
        for m in models:
            m[2]*=hit*m[0]+side*m[1]
    left-=1
    l,d,r,u=near[pos]
    cost=[0.]*4
    total=mean=0.
    for p,q,mass,table in models:
        v=table[left]
        a,b,c,e=v[l],v[d],v[r],v[u]
        x=q*(b+e)
        y=q*(a+c)
        cost[0]+=mass*(p*a+x)
        cost[1]+=mass*(p*b+y)
        cost[2]+=mass*(p*c+x)
        cost[3]+=mass*(p*e+y)
        total+=mass
        mean+=mass*p
    action=min((1,2,0,3),key=cost.__getitem__)
    last=pos
    return action,'向%s，直行估计%.2f'%('左下右上'[action],mean/total)
