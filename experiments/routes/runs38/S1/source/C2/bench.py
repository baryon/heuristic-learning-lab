import time,resource
t=time.process_time()
import policy as p
print('load',time.process_time()-t)
for stress in (0,1):
 t=time.process_time()
 a=p.forecast(stress)
 print('forecast',stress,time.process_time()-t,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 for h in range(2,p.DEPTH+1):
  d=[x for row in a[h].values() for x in memoryview(row.to_bytes(2048,'little')).cast('H')]
  print(h,min(d),max(d),max(d)-min(d))
  assert max(d)-min(d)+5*p.Q < 655
print('cpu',time.process_time())
