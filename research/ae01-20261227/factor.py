# Source reconstructed from the earlier conversation, not independently hash-verified.
import random,csv,statistics as s,math
from itertools import product
rows=[]
for world,hidden,seed in product(['recurring','rare','permanent','high_cost'],[False,True],range(100,164)):
 r=random.Random(seed); T=240
 z=[(t//20)%4 if world!='rare' else (3 if t%60>=55 else (t//20)%3) for t in range(T)]
 if world=='permanent': z=[a+(4 if t>=120 else 0) for t,a in enumerate(z)]
 obs=[r.randrange(8) if hidden and r.random()<.3 else a for a in z]
 props=[(r.randrange(8),r.uniform(1,5),t) for t in range(T)]
 noise=[[r.gauss(0,2) for _ in range(8)] for t in range(T)]
 for score,protect in product(['recent','conditional'],[False,True]):
  pool=[]; h={}; net=peak=dd=0; prev=None; revival=0; last={}; active=0
  for t in range(T):
   eligible=[a for a in pool if a[0]==obs[t] and h[a]>0]
   a=max(eligible,key=lambda a:h[a],default=None)
   if a is not None:
    active+=1; revival+=int(a in last and t-last[a]>1);last[a]=t
   net+=(a[1]*(a[0]==z[t])+noise[t][a[0]] if a else 0)-.5*(a!=prev)-(.9 if world=='high_cost' else .05)*len(pool)
   prev=a;peak=max(peak,net);dd=max(dd,peak-net)
   p=props[t];pool.append(p);h[p]=0
   for b in pool:
    if score=='recent' or b[0]==obs[t]: h[b]=.85*h[b]+.15*(b[1]*(b[0]==z[t])+noise[t][b[0]])
   pool.sort(key=lambda b:(h[b],b[2]),reverse=True)
   if protect:
    seen=set();pool=[b for b in pool if not (b[0] in seen or seen.add(b[0]))]
   pool=pool[:4];h={b:h[b] for b in pool}
  rows.append([world,hidden,seed,score,protect,net,dd,active,revival])
with open('factor.csv','w') as f:
 w=csv.writer(f);w.writerow('world hidden seed score protect net dd active revival'.split());w.writerows(rows)
for world,hidden in product(['recurring','rare','permanent','high_cost'],[False,True]):
 print(world,hidden,[(sc,p,round(s.mean(x[5] for x in rows if x[:2]==[world,hidden] and x[3:5]==[sc,p]),2)) for sc,p in product(['recent','conditional'],[False,True])])
