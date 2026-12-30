from math import isclose
from collections import Counter
import copy
c=Counter()
def ck(ok,k):
 assert ok,k
 c[k]+=1
def close(x,y):return isclose(x,y,rel_tol=1e-12,abs_tol=1e-12)
env,pins=r3.load(j['sources']);entries=r3.catalog(pins,r3.source_descriptors(j['desc']))
rows=r3.fixture(2029,64);bank=r3.bank(rows,env,entries)
lin=a['lineage'];cut=46;dec=rows[cut]['available_ms']+1
ck(lin['decision']==dec,'mutation_cut')
prior=[(i,bank['sma_rel.10'][i]>0 and bank['roc.10'][i]>0, (1-cand.SCOPE['cost']*2*int(i==28))*(rows[i+2]['close']/rows[i+1]['close'])-1) for i in range(28,cut) if rows[i+2]['available_ms']<dec]
pos=[x[2] for x in prior if x[1]];neg=[x[2] for x in prior if not x[1]]
ck(len(pos)==lin['positive_count'] and len(neg)==lin['complement_count'] and len(prior)==17,'mature_count')
ck(close(sum(pos)/len(pos),lin['positive_mean']) and close(sum(neg)/len(neg),lin['complement_mean']),'mature_means')
win=20 if sum(pos)/len(pos)>sum(neg)/len(neg) else 5
ck(lin['window_after']==win,'window')
def change(x):
 if type(x)is list:return [change(i) for i in x]
 return 'roc.'+str(win) if x=='roc.10' else x
ck(lin['child_ast']==change(lin['parent_ast']),'mutation_only_roc')
ck(lin['child_id']!=lin['parent_id'] and lin['child_id']==r3.identity(lin['child_ast'],entries,env['ast']['PRIM']),'child_id')
ck(lin['source_operator']==entries['roc.'+str(win)]['identity'],'source_operator')
ck(lin['identity']==cand.dig({k:v for k,v in lin.items() if k!='identity'}),'lineage_identity')
hist=[];cp={n:False for n in ('cash','hold','trend','flow')};feedback_ids=[];candidates=cand.candidates(r3,entries,env,bank)
def state(i,w):
 return bank['sma_rel.10'][i]>0 and bank['roc.'+str(w)][i]>0
for i in range(28,62):
 dec=rows[i]['available_ms']+1;ps=state(i,10);cs=state(i,win)
 plan={'cash':False,'hold':True,'trend':bank['sma_rel.10'][i]>bank['ema_rel.10'][i],'flow':bank['ta_cmf20'][i]>0}
 if i>=cut:
  rec=a['events'][i-cut];snap=rec['child_state']
  ck(rec['decision']==dec and dec>=lin['decision'],'no_retrofit')
  ck(snap['model_id']==lin['child_id'] and snap['states']=={'trend_momentum':[int(cs)],'strength_flow':None} and rec['parent_state']=={'trend_momentum':[int(ps)],'strength_flow':None},'state_model')
  ck(snap['features']['roc.'+str(win)]['value']==bank['roc.'+str(win)][i] and snap['features']['roc.'+str(win)]['id']==lin['source_operator'],'child_feature')
  mat=[x for x in hist if x[0]<dec]
  ck(len(mat)==rec['mature_feedback_used'],'child_mature_budget')
  scores={n:None for n in plan}
  for n,v in plan.items():
   vals=[x[3] for x in mat if x[1]==n and x[2]==cs]
   if len(vals)>=3:scores[n]=sum(vals)/len(vals)-cand.SCOPE['cost']*int(v)
  ranked=sorted((-s,n) for n,s in scores.items() if n!='cash' and s is not None and s>0)
  if ranked:
   ck(rec['child_choice']==ranked[0][1],'child_route')
   ck(set(scores)==set(rec['child_scores']) and all((v is None and rec['child_scores'][k] is None) or (v is not None and close(v,rec['child_scores'][k])) for k,v in scores.items()),'child_scores')
  else:
   ck(rec['child_choice']=='cash' and rec['child_scores']=={},'child_cash')
 rr=rows[i+2]['close']/rows[i+1]['close']-1
 for n,v in plan.items():
  net=(1-cand.SCOPE['cost']*2*abs(int(v)-int(cp[n])))*(1+v*rr)-1
  cp[n]=v
  if i>=cut:hist.append((rows[i+2]['available_ms'],n,cs,net))
ck(len(a['events'])==16 and len(hist)==a['child_candidate_feedback']==64 and a['parent_candidate_feedback']==136,'feedback_coverage')
ck(a['economic_comparative_result']=='NOT_EVALUATED_CHILD_COLD_START_NOT_EQUAL_BUDGET' and a['native_worker_runs']==a['real_orders']==0,'no_overclaim')
print('COLD',sum(c.values()),dict(c),flush=True)
print('MUTATION',lin['window_before'],win,lin['positive_mean'],lin['complement_mean'],Counter(x['child_choice'] for x in a['events']),flush=True)
