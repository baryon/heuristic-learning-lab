"""只做公开规则下的冷却可达性分析。"""
import time
s=time.process_time()
a={(0,0,0,0)}
for k in range(5):
 a={tuple((j+1) if i==j else max(0,c[j]-1) for j in range(4)) for c in a for i in range(-1,4) if i==-1 or c[i]==0}
 print(k+1,len(a),{i:sum(c.count(0)==i for c in a) for i in range(5)})
print('cpu',time.process_time()-s)
