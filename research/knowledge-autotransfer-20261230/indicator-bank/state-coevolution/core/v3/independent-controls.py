from collections import Counter
import numpy as np,copy,math
c=Counter()
def ck(ok,k):
 assert ok,k
 c[k]+=1
def reject(fn):
 try:fn()
 except (ValueError,KeyError,TypeError):return True
 return False
session=core.build(r3,j['sources'],j['desc'],3031,128)
env,pins=r3.load(j['sources']);entries=r3.catalog(pins,r3.source_descriptors(j['desc']));rows=r3.fixture(3031,128);bank=r3.bank(rows,env,entries)
bad=dict(j['sources']);bad['ast']+='\n';ck(reject(lambda:core.build(r3,bad,j['desc'])),'source_pin')
ck(reject(lambda:core.build(r3,j['sources'],j['desc']+' ')),'descriptor_pin')
def expected(i,k):
 if not k.startswith('week.'):return (bank[k][i],rows[i]['available_ms'])
 n=(i+1)//7-1
 if n<0:return None,None
 lo=7*n;w=rows[lo:lo+7];last=w[-1]['close'];av=max(x['available_ms'] for x in w)
 v=sum(x['base_qty'] for x in w) if k=='week.qty' else (max(x['high'] for x in w)-min(x['low'] for x in w))/last if k=='week.range' else None if n<2 else last/rows[7*(n-1)-1]['close']-1
 return (v,av)
records=[];fb=[];valid=[];lineages=[]
for i in range(128):
 rec=session.snapshot(i);records.append(rec)
 for k,f in rec['features'].items():
  v,av=expected(i,k)
  ck(f['value']==v and f['available_ms']==av,'feature_week_asof' if k.startswith('week.') else 'daily_feature')
 ck(rec['available_ms']<rec['decision_ms'],'clock')
 if rec['calibration'] is not None:
  q=rec['calibration'];cols=q['columns']
  ck(q['start_index']==i-24 and q['end_index']==i-1,'prior_fit_window')
  a=np.array([[expected(t,k)[0] for k in cols] for t in range(i-24,i)])
  m=a.mean(axis=0);sd=a.std(axis=0)
  ck(np.allclose(q['center'],m,atol=1e-12) and np.allclose(q['scale'],sd,atol=1e-12),'independent_fit_center_scale')
  z=(a-m)/sd;corr=np.abs(z.T@z/24-np.eye(len(cols)))
  ck(np.max(corr)<=.9500000001 and len(cols)<=12 and np.all(sd>1e-12),'dedup')
  v=np.array(q['basis']);cur=(np.array([expected(i,k)[0] for k in cols])-m)/sd
  eig,U=np.linalg.eigh(z.T@z);p=len(v);U=U[:,-p:];P=U@U.T
  ck(np.allclose(v.T@v,P,rtol=1e-7,atol=1e-7),'independent_eigh_subspace')
  ck(np.allclose(v@cur,q['coords'],atol=1e-12),'coords')
  err=np.sqrt(np.mean((cur-P@cur)**2));ma=np.max(np.abs(cur))
  ck(np.isclose(err,q['reconstruction_rmse'],atol=1e-9) and np.isclose(ma,q['max_abs_z'],atol=1e-12) and rec['valid']==(err<=3 and ma<=6),'drift_unknown')
  ck(not any(x.startswith('threshold.') for x in cols),'no_constant_features')
 if rec['valid']:
  if valid and records[valid[-1]]['recipe_id']==rec['recipe_id']:
   old=records[valid[-1]];q=rec['calibration'];prior=np.array([old['features'][k]['value'] for k in q['columns']]);dist=np.linalg.norm(np.array(q['coords'])-np.array(q['basis'])@((prior-np.array(q['center']))/np.array(q['scale'])))/np.sqrt(len(q['coords']))
   ck(np.isclose(dist,session.distance(rec,old),atol=1e-12),'distance_same_basis')
  valid.append(i)
 if i<126:
  fb.append({'snapshot_id':rec['snapshot_id'],'origin_index':i,'available_ms':rows[i+2]['available_ms'],'net':float(rows[i+2]['close']/rows[i+1]['close']-1),'candidate_id':'a'*64})
 if i in (70,90):
  bad=copy.deepcopy(fb)
  bad[0]['available_ms']+=1
  ck(reject(lambda:session.propose_mutation(i,bad)) if rec['valid'] else True,'feedback_bad_clock')
  if rec['valid']:
   bad=copy.deepcopy(fb);bad[0]['snapshot_id']='b'*64
   ck(reject(lambda:session.propose_mutation(i,bad)),'feedback_bad_snapshot')
   ck(reject(lambda:session.propose_mutation(i,fb+[fb[0]])),'feedback_duplicate')
  lin=session.propose_mutation(i,fb)
  if lin:
   lineages.append(lin)
   ck(lin['effective_index']==i+1 and lin['parent']==rec['recipe_id'] and session.snapshot(i)==rec,'mutation_future_only')
   used=[e for e in fb if e['available_ms']<rec['decision_ms'] and records[e['origin_index']]['valid'] and records[e['origin_index']]['recipe_id']==rec['recipe_id']]
   ck(len(used)==lin['feedback_count'] and lin['feedback_ids']==[core.dig(e) for e in used],'mature_only')
   scores={}
   for k in session.eligible:
    if k in rec['selected_feature_ids']:continue
    pair=[(expected(e['origin_index'],k)[0],e['net']) for e in used if expected(e['origin_index'],k)[0] is not None]
    if len(pair)<8:continue
    x,y=np.array(pair).T
    if x.std()<=1e-12 or y.std()<=1e-12:continue
    z=float(abs(np.corrcoef(x,y)[0,1]))
    if np.isfinite(z):scores[k]=z
   ck(set(scores)==set(lin['scores']) and all(np.isclose(scores[k],lin['scores'][k]) for k in scores) and lin['promoted']==sorted(scores,key=lambda k:(-scores[k],k))[0],'mutated_feature_independent')
ck(reject(lambda:session.snapshot(127,rows[127]['available_ms'])),'same_receipt')
ck(reject(lambda:session.snapshot(127,rows[127]['close_ms']+core.DAY)),'stale')
ck(reject(lambda:session.snapshot(127,rows[127]['available_ms']+2)),'snapshot_conflict')
alt=copy.deepcopy(records[-1]);alt['features'][session.eligible[0]]['unit']='fake';alt['identity']=core.dig({k:v for k,v in alt.items() if k not in ('identity','snapshot_id')});alt['snapshot_id']=alt['identity']
ck(reject(lambda:session.distance(alt,records[-2])),'self_rehash_snapshot_reject')
# Different fixture length does not change prefix feature values or fit before mutation (IDs differ by source identity).
short=core.build(r3,j['sources'],j['desc'],3031,64)
for i in (27,35,62):
 sr=short.snapshot(i);fr=records[i]
 ck(sr['features']==fr['features'] and sr['calibration']==fr['calibration'],'future_suffix_independence')
ck(reject(lambda:short.snapshot(61)),'retroactive_unknown')
print('COLD_CORE',sum(c.values()),dict(c),flush=True)
print('STATE',Counter(r['status'] for r in records),'mutations',[(x['at_index'],x['promoted'],x['feedback_count']) for x in lineages],flush=True)
print('CANON',len(core.canon({'records':records,'lineages':lineages})),core.dig({'records':records,'lineages':lineages}),flush=True)
