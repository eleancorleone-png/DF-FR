import random, statistics as s, csv
# 4 stored strategies, one active, one proposal per epoch; common random streams.
# State visible before action; rewards for retained candidates mature after action.
# Synthetic niches 0..7, candidate quality fixed, permanent drift invalidates old generation.
rows=[]
for world in ['recurring','rare','permanent','random','high_cost']:
 for seed in range(64):
  rng=random.Random(seed+10000); T=240
  states=[(t//20)%4 if world!='rare' else (3 if t%60>=55 else (t//20)%3) for t in range(T)]
  if world=='random': states=[rng.randrange(8) for t in range(T)]
  if world=='permanent': states=[(t//20)%4 if t<120 else 4+(t//20)%4 for t in range(T)]
  proposals=[(rng.randrange(8),rng.uniform(1,5),t) for t in range(T)]
  noise=[[rng.gauss(0,2) for _ in range(8)] for t in range(T)]
  for arm in ['recent','archive','niche','cash']:
   pool=[]; hist={}; net=0; prev=None; hits=0; peak=dd=0
   for t,z in enumerate(states):
    # proposal is evaluated only after this period, never on future data
    eligible=[a for a in pool if a[0]==z and hist[a][0]>0]
    chosen=max(eligible,key=lambda a:hist[a][0],default=None) if arm!='cash' else None
    reward=(chosen[1]+noise[t][z] if chosen else 0)-(.5 if chosen!=prev else 0)-((.9 if world=='high_cost' else .05)*len(pool) if arm!='cash' else 0)
    net+=reward; peak=max(peak,net); dd=max(dd,peak-net); hits+=chosen is not None; prev=chosen
    if arm=='cash': continue
    p=proposals[t]; pool.append(p); hist[p]=[0,0]
    for a in pool:
     val=(a[1]+noise[t][z]) if a[0]==z else 0
     hist[a][0]=.85*hist[a][0]+.15*val if arm=='recent' else (max(hist[a][0],val) if a[0]==z else hist[a][0])
    if arm=='niche':
     best={}
     for a in pool:
      if a[0] not in best or hist[a][0]>hist[best[a[0]]][0]: best[a[0]]=a
     pool=list(best.values())
    pool=sorted(pool,key=lambda a:(hist[a][0],a[2]),reverse=True)[:4]
    hist={a:hist[a] for a in pool}
   rows.append((world,seed,arm,net,dd,hits))
with open('raw.csv','w') as f:
 w=csv.writer(f);w.writerow(['world','seed','arm','net','dd','active']);w.writerows(rows)
for world in ['recurring','rare','permanent','random','high_cost']:
 print(world,[(a,round(s.mean(r[3] for r in rows if r[0]==world and r[2]==a),2)) for a in ['recent','archive','niche','cash']])
