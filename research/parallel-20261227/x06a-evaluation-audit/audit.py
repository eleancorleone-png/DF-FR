"""Post hoc X06a trace audit. Fixed truth grid and recorded AST only.
No DGP/search/score/deploy, no market/OOS/ESA, no primary result change.
"""
import argparse,collections,hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
SOURCE='a9e68e20c1cbefdd543413001b393860442b72b336ced94b684dd0579669fd25'
RESULT='c6bff4764b7ce9246c2b634706be9aa3bfaf06f16125497a7773b4f3fdd49386'
ARMS=('random:topK','random:niche','perturb:topK','perturb:niche')
def need(ok,why):
 if not ok:raise ValueError(why)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read_source(path):
 need(sha(path)==SOURCE,'SOURCE_PIN');sys.dont_write_bytecode=True
 spec=importlib.util.spec_from_file_location('pinned_x06a',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 need(m.GRID.shape==(125,3) and len(m.ORACLE)==3 and tuple(m.GRID.min(axis=0))==(-2,-2,-2) and tuple(m.GRID.max(axis=0))==(2,2,2) and len(set(map(tuple,m.GRID)))==125,'GRID')
 return m
def audit(source,result):
 start=time.perf_counter();m=read_source(source);need(sha(result)==RESULT,'RESULT_PIN');data=json.loads(Path(result).read_text());need(data['code_sha256']==SOURCE and data['status']=='SCOPED_SYNTHETIC_X06A' and data['real_market_data'] is False and data['real_orders']==0 and data['esa_granted'] is False and data['no_frozen_oos_read'] is True,'RESULT_SCOPE')
 def bits(a):
  need(a.shape==(125,) and a.dtype==bool,'TRUTH_SHAPE');return np.packbits(a).tobytes()
 oracle={bits(a):i for i,a in enumerate(m.ORACLE)};need(len(oracle)==3,'ORACLE_UNIQUE');cache={}
 def truth(row):
  k=m.canon(row['ast']);need(row['id']==hashlib.sha256(k).hexdigest(),'RECORDED_AST_ID')
  if k not in cache:
   m.validate(row['ast']);cache[k]=bits(m.interpret(row['ast'],m.GRID))
  return cache[k]
 counts=[];seen=set()
 for rep in data['replicas']:
  w,j=rep['world'],rep['replica'];need(w in ('EDGE','NULL') and type(j)is int and 0<=j<32 and (w,j) not in seen,'REPLICA_ID');seen.add((w,j));need(set(rep['arms'])==set(ARMS),'ARM_SET')
  for arm in ARMS:
   rr=rep['arms'][arm];tr=rr['attempt_trace'];need(len(tr)==rr['attempts']==240,'ATTEMPT_COUNT');p=set();d=set();r=set();first={};false_groups=set();false_pairs=set();false_plant_pairs=set();fm=0;valid=0;rejected=0;duplicates=0
   for i,row in enumerate(tr):
    need(row['attempt']==i,'ATTEMPT_ORDER');s=row['status']
    if s=='REJECTED':rejected+=1;continue
    need(s in ('ACCEPTED','DUPLICATE_DEV_BEHAVIOR'),'STATUS');valid+=1;t=truth(row);p.add(t);b=row['behavior'];need(type(b)is str and len(b)==64,'BEHAVIOR_ID')
    if s=='ACCEPTED':
     need(b not in first,'DUPLICATE_ACCEPTED');first[b]=(t,row['id']);d.add(t)
    else:
     duplicates+=1;need(b in first,'MISSING_REPRESENTATIVE')
     if t!=first[b][0]:
      fm+=1;false_groups.add(b);false_pairs.add((b,t))
      if t in oracle:false_plant_pairs.add((b,t))
   need(valid==rr['valid_evaluations'] and len(first)==rr['unique_dev_behaviors'] and valid+rejected==240,'TRACE_COUNT')
   used=set();keep=rr['keepers'];need(len(keep)==rr['retained'] and len(keep)<=3,'KEEP_CAPACITY')
   for row in keep:
    b=row['behavior'];t=truth(row);need(b not in used and first.get(b)==(t,row['id']),'KEEP_BINDING');used.add(b);r.add(t)
   need(p>=d>=r,'NESTED_CLASSES');need(len(r)==rr['truth_behavior_count'],'RECORDED_TRUTH_COUNT');op=set(oracle);pp=p&op;dd=d&op;rv=r&op;need(len(rv)==rr['recovered'],'RECORDED_RECOVERY_COUNT')
   counts.append({'world':w,'replica':j,'arm':arm,'valid_attempts':valid,'rejected_attempts':rejected,'duplicate_dev_attempts':duplicates,'unique_truth_proposed':len(p),'unique_truth_accepted_after_dev_dedup':len(d),'unique_truth_final_retained':len(r),'exact_oracle_matches_proposed':len(pp),'exact_oracle_matches_accepted':len(dd),'exact_oracle_matches_retained':len(rv),'oracle_classes_lost_dedup':len(pp-dd),'oracle_classes_lost_retention':len(dd-rv),'oracle_classes_lost_total':len(pp-rv),'oracle_identity_lost_dedup':sorted(oracle[x] for x in pp-dd),'oracle_identity_lost_retention':sorted(oracle[x] for x in dd-rv),'false_equivalence_duplicate_attempts':fm,'false_equivalence_dev_groups':len(false_groups),'false_equivalence_distinct_group_truth_pairs':len(false_pairs),'false_equivalence_oracle_group_truth_pairs':len(false_plant_pairs)})
 need(len(seen)==64 and len(counts)==256,'REPLICA_COVERAGE');need(sha(result)==RESULT and sha(source)==SOURCE,'POST_READ_PIN')
 summary={};metrics=[k for k in counts[0] if k not in ('world','replica','arm','oracle_identity_lost_dedup','oracle_identity_lost_retention')]
 for w in ('EDGE','NULL'):
  summary[w]={}
  for a in ARMS:
   q=[x for x in counts if x['world']==w and x['arm']==a];need(len(q)==32,'ARM_REPLICAS')
   summary[w][a]={'replicas':len(q),'occurrences_summed_across_replicas':{k:sum(x[k] for x in q) for k in metrics},'replicas_with_at_least_one':{k:sum(x[k]>0 for x in q) for k in ('oracle_classes_lost_dedup','oracle_classes_lost_retention','false_equivalence_duplicate_attempts')},'mean_per_replica':{k:sum(x[k] for x in q)/len(q) for k in metrics},'loss_identity_counts_dedup':dict(collections.Counter(str(i) for x in q for i in x['oracle_identity_lost_dedup'])),'loss_identity_counts_retention':dict(collections.Counter(str(i) for x in q for i in x['oracle_identity_lost_retention']))}
 return {'status':'SCOPED_POSTHOC_SYNTHETIC_TRACE_DESCRIPTION','source_sha256':SOURCE,'result_sha256':RESULT,'replica_arms':len(counts),'unique_ast_truth_tables_computed':len(cache),'summary':summary,'replicas':counts,'limits':['post hoc descriptive, fixed source and original grid; original X06a hypothesis and NO_JOINT_SUPPORT unchanged','same recorded dev behavior hash versus different full-grid truth; no reconstruction of original raw simulation trajectories or collision proof','exact oracle match indicates Boolean identity on finite synthetic domain only, not utility, economic mechanism, or independent market strategy','NULL has no planted economic signal; any match is coincidence','occurrences across replicas and shared random arm streams are not independent strategy counts; no inference/p-value/candidate reselection','no DGP, search, score, deployment or new comparison budgets'], 'raw_market_rows_read':0,'real_orders':0,'esa_granted':False,'new_search':False,'no_frozen_oos_read':True,'seconds':time.perf_counter()-start}
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--source',type=Path);p.add_argument('--result',type=Path);p.add_argument('--freeze',type=Path);p.add_argument('--freeze-sha256');p.add_argument('--output',type=Path);args=p.parse_args()
 if not args.execute:print(json.dumps({'status':'CONTRACT_ONLY_NOT_RUN'}));return
 need(args.source is not None and args.result is not None and args.freeze is not None and args.output is not None and args.freeze_sha256 is not None,'FIXED_INPUTS_REQUIRED')
 need(sha(args.freeze)==args.freeze_sha256,'FREEZE_FILE_PIN');f=json.loads(args.freeze.read_text());need(f['schema']=='DF_FR_X06A_POSTHOC_TRACE_AUDIT_FREEZE' and f['status']=='FROZEN_BEFORE_AUDIT' and f['code_sha256']==sha(Path(__file__)) and f['source_sha256']==SOURCE and f['result_sha256']==RESULT and f['numpy_version']==np.__version__,'FREEZE_PIN')
 with args.output.open('x',encoding='utf-8') as o:
  x=audit(args.source,args.result);x['freeze_sha256']=args.freeze_sha256;x['audit_code_sha256']=f['code_sha256'];json.dump(x,o,sort_keys=True,indent=2,allow_nan=False);o.write('\n')
 print(json.dumps({'status':x['status'],'replica_arms':x['replica_arms'],'output_sha256':sha(args.output)},sort_keys=True))
if __name__=='__main__':main()
