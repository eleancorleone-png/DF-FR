from collections import Counter,defaultdict
import numpy as np,hashlib
c=Counter()
def ck(ok,k):assert ok,k;c[k]+=1
s=core.build(r3,j['sources'],j['desc']);rows=s.rows;obs=[s.snapshot(i) for i in range(71)];i=70;cur=obs[-1]
valid=[x for x in obs if x['valid'] and rows[x['index']+2]['available_ms']<cur['decision_ms']]
# Repeat one origin across many distinct candidates: not eight independent origin times.
def e(q,n,net):return {'snapshot_id':q['snapshot_id'],'origin_index':q['index'],'available_ms':rows[q['index']+2]['available_ms'],'net':float(net),'candidate_id':format(n,'064x')}
many=[e(valid[-1],n,n/100.) for n in range(1,13)]
ck(s.propose_mutation(i,many) is None,'single_origin_not_support')
seven=[e(q,n+1000*m,m/10) for m,q in enumerate(valid[-7:]) for n in range(1,5)]
ck(s.propose_mutation(i,seven) is None,'seven_origins_not_support')
# Imbalanced per-origin candidate counts, deliberately conflicting net values.
allfb=[e(q,n+1000*m, ((m%7)-3)/100 + n/1000) for m,q in enumerate(valid[-12:]) for n in range(1,2+m%5)]
lin=s.propose_mutation(i,allfb)
ck(lin is not None and lin['origin_equal_weight'] is True and lin['distinct_mature_origins']==12 and lin['feedback_count']==len(allfb),'distinct_origins')
groups=defaultdict(list)
for v in allfb:groups[v['origin_index']].append(v['net'])
score={}
for k in s.eligible:
 if k in cur['selected_feature_ids']:continue
 pp=[(obs[t]['features'][k]['value'],sum(vals)/len(vals)) for t,vals in sorted(groups.items()) if obs[t]['features'][k]['value'] is not None]
 if len(pp)<8:continue
 x,y=np.array(pp).T
 if x.std()<=1e-12 or y.std()<=1e-12:continue
 z=float(abs(np.corrcoef(x,y)[0,1]))
 if np.isfinite(z):score[k]=z
ck(set(score)==set(lin['scores']) and all(np.isclose(z,lin['scores'][k]) for k,z in score.items()),'equal_origin_score')
ck(lin['promoted']==sorted(score,key=lambda k:(-score[k],k))[0],'independent_rank')
ck(s.snapshot(70)==cur and s.snapshot(71)['recipe_id']==lin['child'],'future_only')
print('COLD_CORRECTED',sum(c.values()),dict(c),lin['feedback_count'],lin['distinct_mature_origins'],lin['promoted'],flush=True)
# Exact author single-hold fixture. Same code after the input read; no standalone rerun of R3/R1.
s=core.build(r3,j['sources'],j['desc']);rows=s.rows;step=s.env['economic']['step'];fb=[];w=[0.,1.];obs=[];line=None;checks={}
def check(ok,k):
 assert ok,k
 checks[k]=checks.get(k,0)+1
for i in range(120):
 ss=s.snapshot(i);obs.append(ss)
 check(ss['available_ms']<ss['decision_ms'],'receipt')
 if ss['calibration'] is not None:check(ss['calibration']['end_index']==i-1,'past')
 if i==70:line=s.propose_mutation(i,fb)
 for k,v in ss['features'].items():
  if k.startswith('week.') and v['available_ms'] is not None:check(v['available_ms']==rows[((i+1)//7)*7-1]['available_ms'],'weekly_closed')
 if ss['valid'] and i>1 and obs[i-1]['valid'] and ss['recipe_id']==obs[i-1]['recipe_id']:check(s.distance(ss,obs[i-1]) is not None,'distance')
 if i+2<len(rows):
  r=rows[i+2]['close']/rows[i+1]['close']-1
  net,turn,w=step([1.,0.],w,[r,0.],.0025,first=False)
  fb.append({'snapshot_id':ss['identity'],'origin_index':i,'available_ms':rows[i+2]['available_ms'],'net':net,'candidate_id':'a'*64})
receipt={'obs':obs,'lineage':s.lineage,'checks':checks}
print('AUTHOR_BASE',hashlib.sha256(core.canon(receipt)).hexdigest(),len(core.canon(receipt)),checks,flush=True)
