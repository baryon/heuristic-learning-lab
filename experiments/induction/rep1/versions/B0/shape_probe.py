"""Check whether two additive diagonals can exactly explain all 49 cells."""
import time,json
t=time.process_time()
data=json.load(open('history.json'))
for i,tbl in enumerate(data):
    ends=[]
    for orientation in (1,-1):
        opts=[]
        for center in range(0,13) if orientation==1 else range(-6,7):
            for height in range(1,10):
                for slope in range(1,10):
                    pars=(center,height,slope)
                    f=[max(0,height-slope*abs(x+orientation*y-center)) for x in range(7) for y in range(7)]
                    if all(v<=z for v,z in zip(f,tbl)):
                        if not opts or f!=opts[-1][-1]:
                            opts.append((pars,f))
        ends.append(opts)
    matches=[(p,q) for p,f in ends[0] for q,g in ends[1] if all(min(9,a+b)==z for a,b,z in zip(f,g,tbl))]
    print(i,len(matches),matches[:9])
print('CPU',time.process_time()-t)
