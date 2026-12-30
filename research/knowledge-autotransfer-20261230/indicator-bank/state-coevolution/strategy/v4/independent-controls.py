from collections import Counter,defaultdict
import numpy as np,statistics as ss,math
c=Counter()
def ck(ok,k):assert ok,k;c[k]+=1
def eq(x,y):return math.isclose(x,y,abs_tol=1e-12,rel_tol=1e-12)
s=core.build(r3,j['sources'],j['desc'],3031,128);rows=s.rows;bank=s.bank;entries=s.entries;pr=s.env['ast']['PRIM'];arms=st.ARMS
pools={k:{} for k in arms};hist={k:[] for k in arms};pstate={k:False for k in arms};wealth={k:1. for k in arms}
obs={};prior_targets={};events=[e for e in a['events'] if e['kind']=='step'];trans=[];mut=[];prop={k:defaultdict(list) for k in arms};static=1.;static_prior=False
for arm in arms:
 for p in a['proposals'][arm]:prop[arm][p['origin']].append(p)
def match(arm,past,cur):
 if arm=='unconditional':return True
 if arm=='fixed':return past[1]==cur[1]
 if not past[0]['valid'] or not cur[0]['valid'] or past[0]['recipe_id']!=cur[0]['recipe_id']:return False
 q=cur[0]['calibration'];v=np.array([past[0]['features'][k]['value'] for k in q['columns']],dtype=float)
 if not np.isfinite(v).all():return False
 x=np.array(q['basis'])@((v-np.array(q['center']))/np.array(q['scale']))
 return np.linalg.norm(np.array(q['coords'])-x)/math.sqrt(len(x))<=2.
def net(t,prev,m):
 turn=2*abs(int(t)-int(prev));return (1-st.COST*turn)*(1+int(t)*m)-1,turn
for event in events:
 i=event['i'];dec=rows[i]['available_ms']+1;snap=s.snapshot(i);fixed=bank['sma_rel.10'][i]>0 and bank['roc.10'][i]>0;cur=(snap,fixed);obs[i]=cur
 ck(event['snapshot_id']==snap['identity'] and event['recipe_id']==snap['recipe_id'] and event['state_status']==snap['status'],'state_binding')
 mature={arm:[e for e in hist[arm] if e['available_ms']<dec] for arm in arms}
 if any(prop[arm][i] for arm in arms):
  ck(all(len(prop[k][i])==2 for k in arms),'equal_proposal_slots')
  for j0 in range(2):
   ready={}
   for arm in arms:
    p=prop[arm][i][j0];ast=p['ast'];cid=r3.identity(ast,entries,pr);vals=r3.eval_series(ast,bank,entries,s.env);used=sorted(r3.validate_expression(ast,entries,pr)[3])
    ck(cid==p['id'] and used==p['used'],'candidate_identity')
    same=cid in pools[arm] or any(q['vals'][:i+1]==vals[:i+1] for q in pools[arm].values())
    eligible=not same and vals[i] is not None
    ck(eligible==p['eligible'],'prefix_behavior_de_dup')
    parent_options=[]
    for c0,q in pools[arm].items():
     allrows=[x for x in mature[arm] if x['candidate_id']==c0]
     if len(allrows)<3:continue
     ctx=[x for x in allrows if match(arm,obs[x['origin_index']],cur)]
     active=[x['net'] for x in ctx if x['target']];mean=ss.mean(active) if active else None
     pri=(len(active)>=3,mean if len(active)>=3 else ss.mean(x['net'] for x in allrows),c0)
     parent_options.append((pri,active,ctx))
    best=max(parent_options,default=None,key=lambda x:x[0]);pid=None if best is None else best[0][2]
    ck(p['parent_id']==pid,'parent_mature')
    if best:
     active,ctx=best[1:];ev=p['parent_evaluation']
     ck(ev['support']==len(active) and ev['context_count']==len(ctx) and (ev['conditional_net_mean'] is None if not active else eq(ev['conditional_net_mean'],ss.mean(active))) and (ev['coverage'] is None if not ctx else eq(ev['coverage'],len(active)/len(ctx))) and ev['calendar_mean'] is None,'conditional_knowledge_measured')
     old=pools[arm][pid]['ast'];ck(ast[1]==old[1] or ast[2]==old[2],'mutate_one_branch')
    else:ck(p['parent_evaluation'] is None,'no_parent')
    ck(p['parent_ranking_basis']==('NO_MATURE_PARENT' if best is None else 'CONDITIONAL_MATURE_NET' if len(best[1])>=3 else 'UNCONDITIONAL_MATURE_PATH_NET_FALLBACK'),'parent_rank_basis')
    # Verify conditionally supplied names actually appear in the AST; knowledge identity exact.
    pref=snap['selected_feature_ids'] if arm=='adaptive' and snap['valid'] else ['sma_rel.10','roc.10','ta_adx14'] if arm=='fixed' else []
    ck(p['conditional_supply']==sorted(set(pref)&set(used)),'state_supply_used')
    kmap={'rsi2':'rsi2','tv_supertrend10_3':'supertrend_tv_10_3'}
    ck(p['knowledge']==[[v,a['knowledge_bound'][v]] for k,v in kmap.items() if k in used],'knowledge_consumed')
    ready[arm]=(p,vals)
   accepted=all(p['eligible'] for p,v in ready.values())
   ck(all(p['accepted']==accepted for p,v in ready.values()),'paired_acceptance')
   if accepted:
    for arm,(p,v) in ready.items():pools[arm][p['id']]={'ast':p['ast'],'vals':v,'prev':False,'dormant':False,'suitability':'UNOBSERVED','birth':i}
 prev_movement=rows[i+2]['close']/rows[i+1]['close']-1
 for arm in arms:
  ranking=[];known=[];unknown=0;suit={'INSUFFICIENT_CONTEXT_UNKNOWN':0,'NONPOSITIVE_RANK_HEURISTIC':0,'POSITIVE_RANK_HEURISTIC':0}
  for ident,q in pools[arm].items():
   signal=q['vals'][i]
   x=[] if signal is None else [e['movement'] for e in mature[arm] if e['candidate_id']==ident and e['target']==signal and match(arm,obs[e['origin_index']],cur)]
   if len(x)<3:score=None
   else:
    mean=ss.mean(x) if signal else 0.;se=ss.stdev(x)/math.sqrt(len(x)) if signal else 0.;fee,turn=net(signal,pstate[arm],0.);score=((1+fee)*(1+mean-se)-1,len(x),mean,se,fee,turn)
   dormant=score is None or score[0]<=0
   reason='INSUFFICIENT_CONTEXT_UNKNOWN' if score is None else 'NONPOSITIVE_RANK_HEURISTIC' if score[0]<=0 else 'POSITIVE_RANK_HEURISTIC'
   suit[reason]+=1
   if dormant!=q['dormant'] or reason!=q['suitability']:
    k='revive' if q['dormant'] and not dormant else 'dormant' if dormant!=q['dormant'] else 'suitability_change'
    trans.append({'kind':k,'i':i,'arm':arm,'candidate_id':ident,'prior_suitability':q['suitability'],'current_suitability':reason,'mature_context_support':score[1] if score else None})
   q['dormant']=dormant;q['suitability']=reason
   if score is None:unknown+=1
   else:
    known.append(score[0])
    if score[0]>0:ranking.append((score[0],ident,score))
  best=max(ranking,default=None)
  cashfee,_=net(False,pstate[arm],0.)
  choose=best[1] if best and best[0]>cashfee else None
  t=pools[arm][choose]['vals'][i] if choose else False
  d=event['route'][arm]
  ck(d['selected']==choose and d['target']==t,'route_choice')
  ck(d['suitability_counts']==suit,'suitability_counts')
  ck(d['mature']==len(mature[arm]) and d['unknown_scores']==unknown and d['known_scores']==len(known) and (d['max_score'] is None if not known else eq(d['max_score'],max(known))),'support_and_scores')
  ck((d['score'] is None) if not choose else all(eq(x,y) for x,y in zip(d['score'],best[2])),'selected_score')
  nn,tu=net(t,pstate[arm],prev_movement);ck(eq(nn,d['net']) and eq(tu,d['turn']),'route_full_L1');wealth[arm]*=1+nn;pstate[arm]=t
  for ident,q in pools[arm].items():
   signal=q['vals'][i]
   if signal is None:continue
   n0,_=net(signal,q['prev'],prev_movement);q['prev']=signal
   hist[arm].append({'snapshot_id':snap['identity'],'origin_index':i,'available_ms':rows[i+2]['available_ms'],'net':n0,'candidate_id':ident,'target':signal,'movement':prev_movement})
 prior_targets[i]={k:event['route'][k]['selected'] for k in arms}
 if (i-42)%12==11:
  # Exactly one matured candidate per origin; prefer previously selected strategy else lowest id.
  groups=defaultdict(list)
  for e in mature['adaptive']:groups[e['origin_index']].append(e)
  f=[]
  for t,es in groups.items():
   sel=prior_targets[t]['adaptive'];v=min(es,key=lambda x:(x['candidate_id']!=sel,x['candidate_id']))
   f.append({k:v[k] for k in ('snapshot_id','origin_index','available_ms','net','candidate_id')})
  m=s.propose_mutation(i,f)
  if m:mut.append(m)
 nn,_=net(True,static_prior,prev_movement);static*=1+nn;static_prior=True
for arm in arms:
 nn,_=net(False,pstate[arm],0.);wealth[arm]*=1+nn;ck(eq(wealth[arm],a['wealth'][arm]),'terminal_exit')
 ck(len(hist[arm])==a['budget']['candidate_feedback_counts'][arm]==468 and len(pools[arm])==10,'observation_budget')
nn,_=net(False,static_prior,0.);static*=1+nn;ck(eq(static,a['static_hold_wealth']),'static_terminal')
ck(trans==[e for e in a['events'] if e['kind']!='step'],'dormant_revive_events')
# floating values may differ at arithmetic roundoff; full mutation identity uses actual kernel float; compare causal fields instead.
ck(len(mut)==len(a['state_mutations']),'mutation_count')
for m,w in zip(mut,a['state_mutations']):ck(all(m[k]==w[k] for k in ('at_index','effective_index','promoted','distinct_mature_origins')),'mutation_scope')
print('COLD_STRATEGY',sum(c.values()),dict(c),flush=True)
print('ECON',wealth,static,'lifecycle',Counter(x['kind'] for x in trans),'mutation_count',len(mut),flush=True)
