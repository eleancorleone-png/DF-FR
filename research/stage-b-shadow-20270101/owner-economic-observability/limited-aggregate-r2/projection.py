"""One-shot private C01 aggregate projection. No network, source DB or export."""
from pathlib import Path
import hashlib,types,os,sys,stat,json,math,statistics
HERE=Path(__file__).resolve().parent;H=Path.home()
RENDER=H/'df-fr-owner-local-economic-report-20270101-r4/renderer.py'
INPUT=H/'df-fr-candidate-descriptive-20270101-r2/actual-economic.private.json'
OUT=HERE/'aggregate.private.json'
PINS={
 RENDER:'2d70d75e2ad95cc78bead38a2f44c3d3806447f973b4a1c206a085abafad86cc',
 H/'df-fr-base-spot-observer-long-r1r2-20261231-private/observer.py':'515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5',
 INPUT.parent/'df_fr_shadow_evidence/analysis.py':'eb8df33c69d5f31c62f348006113d5ec9df76fe20003eea27349d28e7061d882',
 INPUT.parent/'candidate_summary.py':'b2351ef20f565302ab5905edcdb8f9b1621a88b58a4c30a1cf1a6de4325a0274'}
MIN=24
ARMS=('adaptive','fixed','static','random','cash')
def need(v):
 if not v:raise ValueError('HOLD')
def pinned(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink())
 raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==PINS[p]);return raw
def validator():
 for p in PINS:pinned(p)
 # Exact source path architecture, no identity read or actual market source.
 raw=pinned(H/'df-fr-base-spot-observer-long-r1r2-20261231-private/observer.py')
 need(b'wss://data-stream' in raw and b'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY' in raw and b'def source_authority' in raw)
 m=types.ModuleType('pinned_local_renderer');m.__file__=str(RENDER);exec(compile(pinned(RENDER),str(RENDER),'exec'),m.__dict__);return m
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def rnd(v,scale=1):
 need(finite(v));q=round(v*scale,1);return 0.0 if q==0 else q
def coarse(n):
 need(type(n)is int and n>=MIN)
 return '24-47' if n<48 else '48-95' if n<96 else '96-189'
def broad(n):
 if n is None:return 'UNKNOWN'
 need(type(n)is int and 0<=n<=189)
 if n==0:return 'NONE'
 return 'FEW_1_19' if n<20 else 'SOME_20_94' if n<95 else 'MANY_95_189'
def project(doc,evidence,R):
 r=R.scope_gate(doc,evidence);R.candidate_tables(r)
 c=r['candidate_descriptive'];paths=c['candidate_paths'];pairs=c['parent_child_pairs']
 complete=[x for x in paths if x['path_status']=='COMPLETE_MATURE_LIFETIME']
 eligible=[x for x in complete if x['mature_feedback_count']>=MIN]
 # Entire individual-lifetime table withheld whenever any short complete
 # contributor exists. Any retained subset can reveal an extreme total sign
 # partition by subtraction. No separate long-path sign partition emitted.
 short=len(complete)-len(eligible)
 disclosed=[] if short else eligible
 # Anonymous one-cohort long paths; never export aliases, birth/sequence, exact
 # mature counts that disclose birth offsets, short or truncated candidate results.
 lifetimes=sorted([{'mature_count_band':coarse(x['mature_feedback_count']),'net_compounded_pct':rnd(x['as_run_lifetime_net_compounded'],100)} for x in disclosed],key=lambda x:(x['mature_count_band'],x['net_compounded_pct']))
 rel=[x['child_minus_parent_overlap_net'] for x in pairs if x['matched_mature_origins']>=MIN]
 lineage={'matched_long_pairs':len(rel),'direction_counts':None,'median_delta_pp':None,'interpretation':'UNKNOWN_INDEPENDENT_IMPROVEMENT'}
 if len(rel)>=3:
  need(all(finite(v) for v in rel));lineage.update(direction_counts={'child_above':sum(v>0 for v in rel),'child_below':sum(v<0 for v in rel),'tie':sum(v==0 for v in rel)},median_delta_pp=rnd(statistics.median(rel),100))
 arms={}
 for a in ARMS:
  x=r['arms'][a];need(type(x['intervals'])is int and x['intervals']==189)
  need(finite(x['net_compounded']) and x['net_compounded']>-1 and finite(x['max_period_end_drawdown']) and -1<=x['max_period_end_drawdown']<=0 and finite(x['turnover_l1_sum']) and 0<=x['turnover_l1_sum']<=378+1e-9)
  arms[a]={'net_compounded_pct':rnd(x['net_compounded'],100),'max_period_end_drawdown_pct':rnd(x['max_period_end_drawdown'],100),'turnover_l1_sum':rnd(x['turnover_l1_sum'])}
 # Source schema's ONLY direct modeled cost comparison is a relative log fee
 # delta, not an absolute monetary fee total. Release one broad diagnosis per arm,
 # not gross/net/cost identities or any fine-grained reconstructible ratio.
 costs={}
 for a in ARMS[1:]:
  x=r['contrasts'][a];v=x['cost_effect'];need(v in R.COST and finite(x['fee_log_delta']))
  costs[a]={'category':v,'relative_modeled_fee_log_delta_pp':rnd(x['fee_log_delta'],100)}
 d=r['diagnosis'];s=d['supply'];t=d['selection'];m=d['matching']
 diag={'risk_plan_available':broad(s['observed_risky_plan']),'no_known_risk_plan':broad(s['no_known_risky_plan']),'ex_post_risk_plan_better':broad(t['ex_post_risky_plan_net_better']),'ex_post_cash_better':broad(t['ex_post_cash_net_better']),'ranked_risk_plan_skipped':broad(t['ranked_risky_plan_skipped']),'risk_plan_rank_unknown':broad(m['risky_plan_rank_unknown']),'context_not_valid':broad(m['context_not_valid']),'cost_model_relative_effect_by_control':costs,'root_cause':'UNKNOWN','cost_totals':'UNKNOWN_NOT_IN_SOURCE_SCHEMA'}
 # Whole complete population only, no breakdown of withheld signs.
 return {'scope':'ONE_CLOSED_COHORT_REFERENCE_AGGREGATE_ONLY','common_mature_intervals':189,'pending_unscored':2,'candidate_counts':{'all_accepted':len(paths),'complete_mature_denominator':len(complete),'complete_mature_positive':sum(x['as_run_lifetime_net_compounded']>0 for x in complete),'disclosed_long_complete_count':len(disclosed),'suppressed_or_unmatured_count':len(paths)-len(disclosed),'individual_lifetime_status':'WITHHELD_FOR_COHORT_SIGN_PROTECTION' if short else 'ANONYMOUS_LONG_COMPLETE_ONLY'},'anonymous_long_lifetimes':lifetimes,'five_arms':arms,'lineage':lineage,'broad_diagnosis':diag,'limitations':['REFERENCE_ONLY_NOT_REAL_FILLS','WINDOW_NOT_INDEPENDENT_PROSPECTIVE_QUALIFICATION','LIFETIMES_DIFFER_AND_CANNOT_BE_RANKED_AS_EQUAL_WINDOWS','MATCHED_PARENT_CHILD_DIFFERENT_INHERITED_BOOKS','MODELED_COST_ONLY_NOT_ACTUAL_FEES','NO_IDENTIFIABLE_CAUSAL_ROOT_CAUSE','SHORT_PATHS_SUPPRESSED_AND_ALL_INDIVIDUAL_PATHS_WITHHELD_IF_ANY_SHORT_COMPLETE','NO_RAW_OR_TIME_SERIES'],'formal_qualification':'NOT_EVALUATED','prospective_inference':'UNKNOWN'}
def actual():
 need(os.getuid()==1000 and HERE==H/'df-fr-c01-local-aggregate-20270101-r2')
 R=validator();doc=R.private_input(INPUT);out=project(doc,'REFERENCE_ONLY',R)
 R.save(OUT,json.dumps(out,ensure_ascii=False,allow_nan=False,sort_keys=True)+'\n')
 # Read-back only locally; comparison never printed.
 need(R.private_input(OUT)==out)
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 status='HOLD_LOCAL_AGGREGATE';rc=1
 try:
  need(sys.argv[1:]==['--actual']);actual();status='PASS_LOCAL_AGGREGATE_ONLY';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
