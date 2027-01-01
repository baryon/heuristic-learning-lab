import time
start=time.process_time()
import policy
S={tuple(min(9,x+y) for x,y in zip(a,b)) for a in policy.UP for b in policy.DOWN}
print('distinct tables',len(S))
observed={7*x+y:9 for x in (0,3,6) for y in (0,3,6)}
rgb=bytes(v for x in range(7) for y in range(9) for v in ((220,190,156) if y<7 and x%3==0 and y%3==0 else (20,35,55) if y<7 else (40,158,230) if y==7 else (186,214,255)))
action,reason=policy.decide(rgb)
print(action[0],reason)
assert action[0]==-3 and all(action[1][j]==9 for j in observed)
print('cpu seconds',time.process_time()-start)
