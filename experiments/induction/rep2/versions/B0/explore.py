import json,time
start=time.process_time()
h=json.load(open('history.json'))
uv=[(x+y-6,x-y) for x in range(7) for y in range(7)]
decomp=[]
for i in range(2):
 decomp.append([((m,k,c),[max(0,m-k*abs(pair[i]-c)) for pair in uv]) for m in range(1,10) for k in range(1,5) for c in range(-6,7)])
for j,t in enumerate(h):
 options=[[opt for opt in d if all(a<=b for a,b in zip(opt[1],t))] for d in decomp]
 fits=[(a,b) for a,A in options[0] for b,B in options[1] if all(min(9,i+k)==z for i,k,z in zip(A,B,t))]
 print(j,len(fits),fits[:5])
print(time.process_time()-start)
