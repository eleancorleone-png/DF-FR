"""Conditional evidence construct audit; no strategy, market, execution, or ESA.
One fixed abstract isolated-opportunity score; qualification and review independent.
"""
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
N=256;BLOCKS=256;PAIRS=4;SEED=2026122702;ALPHA=.05/4;MARGIN=.25;LO=-7;HI=9
WORLDS=[('NARROW',4,-4,.9),('UNIDENTIFIABLE',4,-4,.5),('GLOBAL_POSITIVE',8,-2,.9),('NULL',0,0,.9)]
ARMS=('global','frozen_observed_1','wrong_observed_0','random_half')
def need(q,m):
 if not q:raise ValueError(m)
def truth(gain,loss,q):
 a=q*gain+(1-q)*loss-1;b=(1-q)*gain+q*loss-1;g=(a+b)/2
 return {'global':g,'frozen_observed_1':a,'wrong_observed_0':b,'random_half':g}
def block(seed,gain,loss,q):
 # Exactly balanced observed groups by construction, no inference of real observed frequency.
 # Hidden state is generated only to form synthetic outcome; protocol input is label and outcome.
 rng=np.random.default_rng(seed);chosen=rng.integers(0,2,(BLOCKS,PAIRS));labels=np.broadcast_to(np.array([0,1]),(BLOCKS,PAIRS,2));hit=rng.random(labels.shape)<q;latent=np.where(hit,labels,1-labels);common=rng.choice([-1,1],(BLOCKS,1,1));noise=rng.choice([-1,1],labels.shape)
 net=np.where(latent==1,gain,loss)-1+common+noise
 need(int(net.min())>=LO and int(net.max())<=HI,'BOUNDED')
 rnd=np.take_along_axis(net,chosen[...,None],axis=2)[...,0]
 return {'global':net.mean((1,2)),'frozen_observed_1':net[:,:,1].mean(1),'wrong_observed_0':net[:,:,0].mean(1),'random_half':rnd.mean(1)}
def run():
 begin=time.perf_counter();radius=(HI-LO)*math.sqrt(math.log(1/ALPHA)/(2*BLOCKS));replicas=[];seeds=np.random.SeedSequence(SEED).spawn(len(WORLDS)*N)
 for wi,(w,gain,loss,q) in enumerate(WORLDS):
  mu=truth(gain,loss,q);adverse=[mu['wrong_observed_0']<=MARGIN,mu['frozen_observed_1']<=MARGIN]
  for j in range(N):
   sa,sb=seeds[wi*N+j].spawn(2);qual=block(sa,gain,loss,q);review=block(sb,gain,loss,q);rows={}
   need(all(z.shape==(BLOCKS,) and np.all((z>=LO)&(z<=HI)) for z in [*qual.values(),*review.values()]),'INDEPENDENT_BLOCK_MEAN_BOUND')
   for a in ARMS:
    qm=float(qual[a].mean());rm=float(review[a].mean());lcb=qm-radius;ok=lcb>MARGIN;good=mu[a]>MARGIN
    cover=(1.0 if a=='global' else .5) if ok else 0.
    # Hypothetical per-label permission is intentionally separate from a valid aggregate claim.
    if a=='global':bad_scope_exposure=.5*sum(adverse) if ok else 0.
    elif a=='frozen_observed_1':bad_scope_exposure=.5*adverse[1] if ok else 0.
    elif a=='wrong_observed_0':bad_scope_exposure=.5*adverse[0] if ok else 0.
    else:bad_scope_exposure=.25*sum(adverse) if ok else 0.
    rows[a]={'hypothetical_scope_evidence':bool(ok),'oracle_claim_gt_margin':bool(good),'false_scope_claim_admission':bool(ok and not good),'missed_true_scope_claim':bool(not ok and good),'qualification_block_mean':qm,'qualification_lower_hoeffding':lcb,'review_block_mean':rm,'review_minus_oracle_mean':float(rm-mu[a]),'cash_reference':0.0,'review_mean_gt_margin':bool(rm>MARGIN),'qualified_but_review_mean_below_margin':bool(ok and rm<=MARGIN),'coverage_fraction':cover,'expected_below_margin_conditional_opportunity_fraction_if_applied':bad_scope_exposure,'global_valid_but_blanket_label_permission_overbroad':bool(a=='global' and ok and good and any(adverse))}
   replicas.append({'world':w,'replica':j,'arms':rows})
 summary={}
 for w,gain,loss,q in WORLDS:
  rr=[z['arms'] for z in replicas if z['world']==w];summary[w]={'oracle_claim_mean':truth(gain,loss,q),'arms':{a:{k:sum(float(r[a][k]) for r in rr)/len(rr) for k in rr[0][a]} for a in ARMS},'any_false_scope_claim_per_replica':sum(any(r[a]['false_scope_claim_admission'] for a in ARMS) for r in rr)/len(rr)}
 contrast={'narrow_predeclared_scope_admission_rate':summary['NARROW']['arms']['frozen_observed_1']['hypothetical_scope_evidence'],'narrow_predeclared_beneficial_scope_miss_rate':summary['NARROW']['arms']['frozen_observed_1']['missed_true_scope_claim'],'global_positive_legit_aggregate_but_blanket_overbroad_rate':summary['GLOBAL_POSITIVE']['arms']['global']['global_valid_but_blanket_label_permission_overbroad'],'unidentifiable_any_false_claim_rate':summary['UNIDENTIFIABLE']['any_false_scope_claim_per_replica'],'null_any_false_claim_rate':summary['NULL']['any_false_scope_claim_per_replica']}
 pattern=contrast['narrow_predeclared_scope_admission_rate']>=.8 and contrast['global_positive_legit_aggregate_but_blanket_overbroad_rate']>=.8 and contrast['unidentifiable_any_false_claim_rate']<=.05 and contrast['null_any_false_claim_rate']<=.05
 return {'status':'SCOPED_SYNTHETIC_CONDITIONAL_EVIDENCE_CONSTRUCT','pattern_observed':pattern,'contrast':contrast,'summary':summary,'replicas':replicas,'bound_radius':radius,'scope':['single fixed isolated abstract opportunity, constant 1 cost, cash zero','known bounded synthetic independent blocks; Bonferroni across four preregistered scopes; no search, no actual state estimation or dynamic strategy selection','separate independent review not used to grant evidence','valid global aggregate evidence is not a false claim; only hypothetical blanket extension to below-margin labels is overbroad','observed label exactly balanced by design; random_half has no state-specific claim','implanted oracle expected score not financial truth or real qualification'], 'real_market_data':False,'new_search':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True,'seconds':time.perf_counter()-begin}
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--freeze',type=Path);p.add_argument('--freeze-sha256');p.add_argument('--output',type=Path);args=p.parse_args()
 if not args.execute:need(ALPHA==.0125 and HI-LO==16,'CONSTANTS');print(json.dumps({'status':'CONTRACT_ONLY_NOT_RUN','no_score':True}));return
 need(args.freeze is not None and args.freeze_sha256 is not None and args.output is not None,'FREEZE_REQUIRED')
 raw=args.freeze.read_bytes();need(hashlib.sha256(raw).hexdigest()==args.freeze_sha256,'FREEZE_FILE_PIN');f=json.loads(raw);need(f['schema']=='DF_FR_CONDITIONAL_SCOPE_SYNTHETIC_FREEZE_V1' and f['status']=='FROZEN_BEFORE_EXECUTION' and f['code_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest() and f['numpy_version']==np.__version__,'FREEZE_CODE_PIN')
 with args.output.open('x',encoding='utf-8') as o:
  x=run();x['freeze_sha256']=args.freeze_sha256;x['code_sha256']=f['code_sha256'];json.dump(x,o,sort_keys=True,indent=2,allow_nan=False);o.write('\n')
 print(json.dumps({'status':x['status'],'replicas':len(x['replicas']),'result_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest()}))
if __name__=='__main__':main()
