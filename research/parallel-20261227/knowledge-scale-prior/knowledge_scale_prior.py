"""Scoped synthetic study of search-prior/domain alignment; no financial truth.
All arms search identical finite expression space; only proposal priority differs.
Pure fixed function. No file, command, network, market, or account input.
"""
import math
import numpy as np
N=64;T=256;B=12;SEED=2026122704;MARGIN=.005;Q=2.241402727604947
WORLDS=('ALIGNED_SCALE_INVARIANT','MISMATCH_ABSOLUTE','NULL')
ARMS=('uniform','knowledge','reversed')
THRESH=(-1.,-.5,.5,1.)
CANDIDATES=tuple((fam,j,t,sgn) for fam in (0,1) for j in range(4) for t in THRESH for sgn in (-1,1))
ARM_FIELDS=('proposal_ids','dev_error_counts','selected_id','test_error_count_or_minus1_cash','selected_positive_count','true_positive_count','family_feature_sign_agreement')
def _need(q,m):
 if not q:raise ValueError(m)
def _data(seed,world,plant,test):
 r=np.random.default_rng(seed);scale=r.uniform(4.,8.,(T,1)) if test else r.uniform(1.,2.,(T,1));latent=r.normal(0.,1.,(T,4));raw=latent*scale;features=np.stack([raw/scale,raw])
 fam,j,threshold,direction=plant
 if world=='NULL':y=r.integers(0,2,T)
 else:
  true=direction*(features[fam,:,j]-threshold)>0;y=np.logical_xor(true,r.random(T)<.15).astype(int)
 return features,y
def _signal(features,candidate):
 fam,j,t,sgn=candidate;return sgn*(features[fam,:,j]-t)>0
def _brier_from_errors(n):
 # For p=.15/.85 vs y in {0,1}: exact error ordering via integers.
 return .25 if n==-1 else .0225+.7*n/T
def _paired(v):
 a=np.asarray(v,dtype=float);m=float(a.mean());se=float(a.std(ddof=1)/math.sqrt(len(a)));return {'n':len(a),'mean':m,'ci97_5_normal_approx':[m-Q*se,m+Q*se]}
def _search(arm,priorities,dev):
 f,y=dev;weights=np.ones(len(CANDIDATES))
 if arm=='knowledge':weights[:32]=4.
 elif arm=='reversed':weights[32:]=4.
 order=np.argsort(priorities/weights,kind='stable')[:B];ids=[int(i) for i in order]
 errors=[int(np.count_nonzero(_signal(f,CANDIDATES[i])!=y)) for i in ids]
 _need(len(ids)==B and len(set(ids))==B and len(errors)==B,'FIXED_BUDGET')
 best=min(range(B),key=lambda j:(errors[j],ids[j]))
 selected=ids[best] if 7000*errors[best]<2275*T else -1
 return selected,ids,errors
def row_metrics(row):
 ids,errors,cid,te,positive,tp,agree=row
 return {'test_brier':_brier_from_errors(te),'constant_test_brier':.25,'abstract_cost_after_utility':(20*tp-11*positive)/(10*T),'coverage':positive/T,'family_feature_sign_agreement':agree,'dimensionless_proposals':sum(k<32 for k in ids),'rejected_to_constant':cid<0,'score_evaluations':len(errors)}
def summarize(rows):
 byworld={}
 for world in WORLDS:
  group=[{a:row_metrics(r['arms'][a]) for a in ARMS} for r in rows if r['world']==world]
  _need(len(group)==N,'WORLD_REPLICA_COUNT')
  metrics=('test_brier','constant_test_brier','abstract_cost_after_utility','coverage','family_feature_sign_agreement','dimensionless_proposals','rejected_to_constant','score_evaluations')
  byworld[world]={'arm_means':{arm:{k:float(np.mean([x[arm][k] for x in group])) for k in metrics} for arm in ARMS},'uniform_minus_knowledge_brier':_paired([x['uniform']['test_brier']-x['knowledge']['test_brier'] for x in group]),'uniform_minus_reversed_brier':_paired([x['uniform']['test_brier']-x['reversed']['test_brier'] for x in group]),'knowledge_minus_uniform_abstract_utility':_paired([x['knowledge']['abstract_cost_after_utility']-x['uniform']['abstract_cost_after_utility'] for x in group])}
 aligned=byworld[WORLDS[0]]['uniform_minus_knowledge_brier']['ci97_5_normal_approx'];mismatch=byworld[WORLDS[1]]['uniform_minus_knowledge_brier']['ci97_5_normal_approx']
 return byworld,bool(aligned[0]>MARGIN and mismatch[1]<-MARGIN)
def run_experiment():
 _need(np.__version__=='2.3.5','NUMPY_PIN')
 _need(len(CANDIDATES)==64 and B<=64 and len(set(CANDIDATES))==64,'SPACE');seeds=np.random.SeedSequence(SEED).spawn(len(WORLDS)*N);rows=[]
 for wi,world in enumerate(WORLDS):
  for i in range(N):
   pseed,dseed,tseed,sseed=seeds[wi*N+i].spawn(4);prng=np.random.default_rng(pseed);plant=(0 if world!='MISMATCH_ABSOLUTE' else 1,int(prng.integers(4)),float(prng.choice([-.6,-.4,.4,.6])),int(prng.choice([-1,1])))
   dev=_data(dseed,world,plant,False);test=_data(tseed,world,plant,True);srng=np.random.default_rng(sseed);priorities=-np.log(np.maximum(srng.random(64),np.finfo(float).tiny));selected={}
   for arm in ARMS:selected[arm]=_search(arm,priorities,dev)
   rec={}
   for arm in ARMS:
    cid,ids,errors=selected[arm];tf,ty=test
    if cid<0:te=-1;positive=tp=0
    else:
     signal=_signal(tf,CANDIDATES[cid]);te=int(np.count_nonzero(signal!=ty));positive=int(np.count_nonzero(signal));tp=int(np.count_nonzero(signal & (ty==1)))
    agree=bool(cid>=0 and world!='NULL' and (CANDIDATES[cid][0],CANDIDATES[cid][1],CANDIDATES[cid][3])==(plant[0],plant[1],plant[3]))
    rec[arm]=[ids,errors,cid,te,positive,tp,agree]
   rows.append({'world':world,'replica':i,'plant':list(plant) if world!='NULL' else None,'arms':rec})
 byworld,pattern=summarize(rows)
 return {'status':'SCOPED_SYNTHETIC_KNOWLEDGE_PRIOR_SCALE','parameters':{'seed':SEED,'replicas_per_world':N,'dev_rows':T,'test_rows':T,'candidate_space':len(CANDIDATES),'proposal_budget_each_arm':B,'margin_brier':MARGIN,'weights':{'uniform':[1,1],'knowledge':[4,1],'reversed':[1,4]},'thresholds':list(THRESH),'numpy_version':np.__version__},'arm_row_fields':list(ARM_FIELDS),'joint_conditional_pattern':pattern,'worlds':byworld,'replicas':rows,'resource_counters':{'candidate_scoring_calls':len(WORLDS)*N*len(ARMS)*B,'dev_rows_scored_candidates':len(WORLDS)*N*len(ARMS)*B*T,'heldout_selected_forecast_rows':len(WORLDS)*N*len(ARMS)*T,'unique_generated_dev_test_rows':len(WORLDS)*N*T*2,'priority_keys_per_replica':64},'limits':['knowledge only biases proposal order; all candidates possible in every arm; same evaluation count, not measured CPU equality','fixed truth regimes and scale perturbations chosen by researcher; conditional effect limited to these synthetic constructions','family/coordinate/direction agreement not exact mechanism recovery or market truth; NULL has no planted mechanism','heldout synthetic Brier and isolated abstract utility are different estimands; no financial efficacy, source fit, or qualification','paired replica normal intervals approximate; two planned primary contrasts only, Bonferroni; other diagnostics descriptive','no files, external commands, network, actual market data or frozen OOS'], 'real_market_data':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True}
