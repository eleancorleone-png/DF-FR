"""Independent local deterministic aggregate check; never prints inputs/results.
No source DB, source network, C02, or private hash output. No aggregate writes.
"""
from pathlib import Path
import hashlib,sqlite3,json,os,stat,math,statistics,sys,contextlib
H=Path.home();A=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private'
D=A/'native-run-private';W=H/'df-fr-resident-observer-pfr-spot-preheat30-20270101-private'
C=H/'df-fr-pfr30-local-aggregate-20270101'
S=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'
SUP=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold/supplemental-technical.json'
n=0
def ck(x):
 global n
 if not x:raise ValueError('HOLD')
 n+=1
def pin(p,h):
 ck(p.resolve()==p and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==h)
def private(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=16*1024*1024)
  with os.fdopen(os.dup(fd),'rb') as f:return json.load(f)
 finally:os.close(fd)
def near(x,y):return math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def rnd(v,s=1):
 q=round(v*s,1);return 0.0 if q==0 else q
def broad(n):
 if n is None:return 'UNKNOWN'
 return 'NONE' if n==0 else 'FEW_1_7' if n<8 else 'SOME_8_19' if n<20 else 'MANY_20_28'
def comp(vals):return math.prod(1+x for x in vals)-1
def main():
 for p,h in {
 C/'projection.py':'1f8337d18ef8ff8a64a5a2bae9528724a35f8b9ef49c9ddee4cb468af64bc5a7',
 C/'controls.py':'2d64862adeef85c4e06fd32fd9405b8d9bcc80846c4018d933b0c1df6c03e72c',
 C/'nonoverlap.py':'3101a1cf5d2cfc82510a9d4439128cb1c299b99a3f6de6957ee284d9e0b7bf82',
 A/'observer.py':'52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128',
 A/'source_adapter.py':'3c5d7b739d35b05aa202b16990c26a2906f4ac2dcc53ef6e8e665f41b8b4b4f8',
 A/'cold.py':'d58abc98106e9159176886db25433cebd7be86e3ce2655023c659d3c94d0b1d7',
 H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-cold/independent.py':'6aafa44acebd2ab58e7baae5e61489c6e10d7a096f0c0dccfa24605a9b235bd3',
 H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold-source/supplemental.py':'a45b05f7452c6cf19ba83171e9af52d405f18236c420099abedafbf832096108',
 S/'combined.py':'14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8',
 H/'df-fr-candidate-descriptive-20270101-r2/df_fr_shadow_evidence/analysis.py':'eb8df33c69d5f31c62f348006113d5ec9df76fe20003eea27349d28e7061d882',
 H/'df-fr-candidate-descriptive-20270101-r2/candidate_summary.py':'b2351ef20f565302ab5905edcdb8f9b1621a88b58a4c30a1cf1a6de4325a0274',
 H/'df-fr-c01-local-aggregate-20270101-r2/projection.py':'a7a6e30de0e4442ff2638c62e7ee05561b9684683cecbe7336f2181111c13be7',
 H/'df-fr-owner-local-economic-report-20270101-r4/renderer.py':'2d70d75e2ad95cc78bead38a2f44c3d3806447f973b4a1c206a085abafad86cc',
 }.items():pin(p,h)
 s=private(SUP);ck(s['status']=='PASS_ACTUAL_PFR_30_COLD_REFERENCE_ONLY' and s['supplemental_checks']==569 and s['source_rows_matched']==79 and s['fresh_decision_locks']==30 and s['fully_paired_intervals']==28 and s['pending_unscored']==2 and s['wrapper_normal_exit_verified'] is True and s['reference_arm_arithmetic_pairs']==140)
 ck(all(s[k]==0 for k in ('economic_values_output','raw_values_output','private_hashes_output','new_requests')))
 tech=private(D/'technical.json');t=private(W/'terminal.json')
 ck(tech==private(D/'technical-candidate.json') and private(D/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'} and not (D/'terminal-hold.json').exists())
 ck(t['status']=='SYSTEMD_STOP_POST_RECEIPT' and t['started'] is True and t['service_result']=='success' and t['exit_code_kind']=='exited' and t['exit_status']=='0' and t['child_final_present'] is True and t['child_technical_present'] is True and t['child_hold_present'] is False)
 ck(tech['status']=='PASS_PFR_SPOT_LANE00_30_FRESH_REFERENCE_ONLY' and tech['decision_locks']==30 and tech['settled_reference_intervals']==28 and tech['paired_all_arm_prefix']==28 and tech['pending_unscored_decisions']==2)
 ck(tech['absolute_clock']=='HOLD' and tech['formal_qualification']=='NOT_EVALUATED' and all(tech[k]==0 for k in ('new_ws','new_get','real_orders','actual_fills','economic_values_output','raw_market_values_output')))
 src=S.joinpath('combined.py').read_text()
 ck("META='https://data-api.binance.vision/api/v3/exchangeInfo?showPermissionSets=false&symbolStatus=TRADING'" in src and "WS='wss://data-stream.binance.vision:443/stream?streams='" in src)
 # No source journal opened: authoritative completed native receipt only.
 p=D/'native.sqlite';st=p.lstat();ck(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and p.resolve()==p)
 with contextlib.closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as q:
  q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  ck(q.execute('PRAGMA integrity_check').fetchone()==('ok',))
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i LIMIT 31').fetchall()
  ck(len(rows)==30 and [z[0] for z in rows]==list(range(50,80)))
  q.rollback()
 states={r[0]:json.loads(r[5]) for r in rows};receipts={r[0]:json.loads(r[6]) for r in rows}
 first=states[50];last=states[79];sid=first['source'];sess=first['session']
 ck(sid.startswith('wss://data-stream.binance.vision:443/stream?streams=') and '#lane=' in sid and first['paired']['scope']['evidence']=='REFERENCE_ONLY')
 armnames=('adaptive','fixed','static','random','cash')
 metrics={a:[1.,1.,0.,0.,0.] for a in armnames};logs={a:[[],[],[]] for a in armnames}
 fee=first['paired']['fee'];diagnosis=dict(risk_plan_available=0,no_known_risk_plan=0,ex_post_risk_plan_better=0,ex_post_cash_better=0,ranked_risk_plan_skipped=0,risk_plan_rank_unknown=0,context_not_valid=0)
 for k,r in enumerate(rows):
  i,index,rx,sw,seq,_,_,w,dn=r;st=states[i];rr=receipts[i];dec=rr['decision'];lock=dec['lock']
  ck(rx<sw<w<dn and lock['source']==sid and lock['session']==sess and st['source']==sid and st['session']==sess and len(st['rows'])==i)
  ck(rr['real_orders']==rr['actual_fills']==0 and rr['formal_qualification']=='NOT_EVALUATED' and lock['origin']==i and lock['cost']==fee)
  if k:ck(rows[k-1][1]+1==index and rows[k-1][4]<seq and rows[k-1][8]<rx and st['rows'][:-1]==states[i-1]['rows'])
  if i<52:ck(rr['settlement'] is None);continue
  old=i-2;oldlock=receipts[old]['decision']['lock'];sett=rr['settlement'];pa=sett['paired'];mv=sett['movement']
  ck(sett['lock_id']==oldlock['id'] and sett['reference_start']==i-1 and sett['reference_end']==i and pa['all_paired'] is True and set(pa['arms'])==set(armnames))
  ck(near(mv,st['rows'][-1]['close']/st['rows'][-2]['close']-1))
  prior=metrics['adaptive'][4]
  for a in armnames:
   x=pa['arms'][a];wealth,peak,dd,turn_sum,previous=metrics[a];target=x['target'];turn=2*abs(target-previous);net=(1-fee*turn)*(1+target*mv)-1;wealth*=1+net;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
   ck(target==receipts[old]['decision']['paired_draft']['targets'][a] and near(turn,x['turn']) and near(net,x['net']) and near(wealth,x['wealth']))
   metrics[a]=[wealth,peak,dd,turn_sum+turn,target]
   logs[a][0].append(math.log1p(target*mv));logs[a][1].append(math.log1p(-fee*turn));logs[a][2].append(math.log1p(net))
  before=states[old-1]['book'] if old>50 else {};status=states[old]['suitability'];risky=[c for c,v in oldlock['candidates'].items() if v is True and before.get(c,{'complete':True})['complete']];ranked=any(status[c]=='POSITIVE_RANK_HEURISTIC' for c in risky)
  diagnosis['risk_plan_available']+=bool(risky);diagnosis['no_known_risk_plan']+=not risky;diagnosis['ranked_risk_plan_skipped']+=ranked and not oldlock['target'];diagnosis['risk_plan_rank_unknown']+=any(status[c]=='UNKNOWN_INSUFFICIENT' for c in risky)
  snapshot=states[old]['snapshots'][str(old)]['status'];ck(snapshot==receipts[old]['decision']['state_status']);diagnosis['context_not_valid']+=snapshot!='VALID'
  if risky:
   risk=(1-fee*2*abs(1-prior))*(1+mv)-1;cash=(1-fee*2*abs(prior))-1;delta=math.log1p(risk)-math.log1p(cash)
   diagnosis['ex_post_risk_plan_better']+=not oldlock['target'] and delta>0
   diagnosis['ex_post_cash_better']+=oldlock['target'] and delta<0
 out=private(C/'aggregate.private.json')
 ck(out['scope']=='DISTINCT_PFR30_CLOSED_COHORT_REFERENCE_AGGREGATE_ONLY' and out['separate_cohorts']=='C01_NOT_COMBINED_C02_NOT_EVALUATED' and out['common_mature_intervals']==28 and out['pending_unscored']==2 and out['anonymous_long_lifetimes']==[])
 ck(out['formal_qualification']=='NOT_EVALUATED' and out['prospective_inference']=='UNKNOWN')
 for a,(wealth,peak,dd,turn,_) in metrics.items():
  ck(out['five_arms'][a]=={'net_compounded_pct':rnd(wealth-1,100),'max_period_end_drawdown_pct':rnd(dd,100),'turnover_l1_sum':rnd(turn)})
 diag={k:broad(v) for k,v in diagnosis.items()};diag.update(root_cause='UNKNOWN',cost_totals='UNKNOWN_NOT_IN_SOURCE_SCHEMA')
 costs={}
 for a in armnames[1:]:
  gross,cost,net=(math.fsum(x-y for x,y in zip(logs['adaptive'][k],logs[a][k])) for k in range(3))
  ck(near(gross+cost,net))
  category='GROSS_EDGE_ERASED_BY_MODELED_COST' if gross>0 and net<=0 else 'RELATIVE_COST_DRAG' if cost<0 else 'RELATIVE_COST_BENEFIT' if cost>0 else 'TIE'
  costs[a]={'category':category,'relative_modeled_fee_log_delta_pp':rnd(cost,100)}
 diag['cost_model_relative_effect_by_control']=costs;ck(out['broad_diagnosis']==diag)
 pop=last['population'];book=last['book'];by={c:{} for c in pop}
 for f in last['feedback']:
  c=f['candidate_id'];origin=f['origin'];ck(origin not in by[c] and pop[c]['origin']<=origin<=77);by[c][origin]=f['net']
 complete=[c for c in pop if book[c]['complete'] and by[c]]
 for c in pop:
  ck(near(1+comp(by[c][i] for i in sorted(by[c])),book[c]['wealth']))
 expected_counts={'all_accepted':len(pop),'complete_mature_denominator':len(complete),'complete_mature_positive':sum(book[c]['wealth']>1 for c in complete),'disclosed_long_complete_count':0,'suppressed_or_unmatured_count':len(pop),'individual_lifetime_status':'WITHHELD_COHORT_ONLY'}
 ck(out['candidate_counts']==expected_counts)
 rel=[]
 for c,z in pop.items():
  parent=z['parent']
  if parent is None:continue
  common=sorted(set(by[c])&set(by[parent]))
  if len(common)>=24:rel.append(comp(by[c][j] for j in common)-comp(by[parent][j] for j in common))
 ln={'matched_long_pairs':len(rel),'direction_counts':None,'median_delta_pp':None,'interpretation':'UNKNOWN_INDEPENDENT_IMPROVEMENT'}
 if len(rel)>=3:ln.update(direction_counts={'child_above':sum(v>0 for v in rel),'child_below':sum(v<0 for v in rel),'tie':sum(v==0 for v in rel)},median_delta_pp=rnd(statistics.median(rel),100))
 ck(out['lineage']==ln)
 ck(set(out)=={'scope','separate_cohorts','common_mature_intervals','pending_unscored','candidate_counts','anonymous_long_lifetimes','five_arms','lineage','broad_diagnosis','limitations','formal_qualification','prospective_inference'})
 # No individual aliases, IDs, source times, raw values, detailed per-period values.
 packed=json.dumps(out).lower();ck(sid.lower() not in packed and sess.lower() not in packed and all(c not in packed for c in pop) and 'candidate_alias' not in packed and 'accepted_origin' not in packed and 'gross_log_delta' not in packed)
if __name__=='__main__':
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 status='HOLD_LOCAL_AGGREGATE_COLD';rc=1
 try:main();status='PASS_LOCAL_AGGREGATE_COLD_ONLY';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'checks':n,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'source_db_reads':0,'c02_read':False,'new_requests':0,'formal_qualification':'NOT_EVALUATED'})+'\n')
 sys.exit(rc)
