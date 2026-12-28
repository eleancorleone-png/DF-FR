import sys,json,hashlib,sqlite3
from pathlib import Path
from decimal import Decimal as D,getcontext
from fractions import Fraction as F
getcontext().prec=50
root=Path(sys.argv[1]);oldroot=Path(sys.argv[2]);srczip=Path(sys.argv[3]);p=root/'ket-sourcebound-release-r2/actual-run';base=p.parent/'candidate/src/df_fr_runtime'
n=0;errors=[];maxerr=0.0
def ck(k,v):
 global n
 n+=1
 if not v:errors.append(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def pin(q,h):
 ck('pin_'+q.name,sha(q.read_bytes())==h)
 return json.loads(q.read_bytes())
def dec(f):return D(f.numerator)/D(f.denominator)
try:
 receipt=pin(p/'receipt.json','66f3f5025edc7d600605134494a6ebb6f0dddf395cc204a30a971aa72f581c76')
 spec=pin(p/'spec-private.json',receipt['spec_sha256'])
 profile=receipt['profile']
 panel=pin(root/'ket03-run/panel-private.json',profile['panel_sha256'])
 target=pin(root/'ket-target-run/strict-targets-private.json',profile['target_file_sha256'])
 prior=pin(oldroot/'aggregate-public.json',profile['old_aggregate_sha256'])
 prior_target=pin(root/'ket-target-run/receipt.json',profile['old_target_receipt_sha256'])
 lock=pin(p/'pre-main-lock.json',receipt['lock_sha256'])
 ck('family',sha((base/'source_bound_portfolio.py').read_bytes())==spec['implementation_sha256']=='7e31b662af4d5fbeedfbee973f8a88f963eee6277b12bab944861a386035dd2d')
 ck('kernel',sha((base/'faber_kernel.py').read_bytes())==spec['kernel_sha256'])
 ck('sourcezip',sha(srczip.read_bytes())==panel['source_sha256']==profile['source_sha256'])
 ck('spec exact',spec['panel']==panel and spec['target']==target and sha(can(profile))==spec['profile_sha256']==spec['protocol_sha256'])
 ck('target envelope',sha(can(target['body']))==target['target_expression_sha256']==profile['target_expression_sha256']==prior_target['policies']['strict']['target_expression_sha256'])
 ck('profile fixed',profile['policy_id']=='COMBO_TOP3' and profile['cost_bp']==25 and profile['cost_unit']=='BP_PER_RISK_SLEEVE_DRIFT_L1_FIRST_ENTRY_ONE')
 ck('target scope',target['body']['decision_eligible'] is False and target['body']['real_execution_authorized'] is False)
 ck('dimensions',len(panel['dates'])==len(panel['ticks'])==72 and len(target['body']['rows'])==60 and len(panel['names'])==10 and panel['names']==target['body']['risk_sleeves'])
 wealth=peak=F(1);dd=F(0);drift=None;prior_w=None;turns=[];returns=[];changes=[]
 ix={d:i for i,d in enumerate(panel['dates'])}
 for i,row in enumerate(target['body']['rows']):
  w=list(map(F,row['risk_weights']));month=row['effective_month'];j=ix[month]
  ck('clock',j==12+i and row['last_observation_month']==panel['dates'][j-1] and row['available_at'] is None)
  ck('risk_only',len(w)==10 and sum(w)==1 and F(row['cash_weight'])==0 and sum(x!=0 for x in w)==3 and all(x in (0,F(1,3)) for x in w))
  rr=[F(t,10000) for t in panel['ticks'][j]]
  ck('return_domain',len(rr)==10 and all(x>-1 for x in rr))
  t=F(1) if drift is None else sum(abs(a-b) for a,b in zip(w,drift))
  if prior_w is not None:changes.append(sum(abs(a-b) for a,b in zip(w,prior_w))/2)
  g=sum(a*b for a,b in zip(w,rr));fee=t/400;gross_factor=1+g
  ck('economic_domain',0<=t<=2 and fee<1 and gross_factor>0)
  drift=[a*(1+b)/gross_factor for a,b in zip(w,rr)]
  ck('drift_simplex',sum(drift)==1 and min(drift)>=0)
  net_factor=gross_factor*(1-fee);wealth*=net_factor;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
  turns.append(t);returns.append(net_factor-1);prior_w=w
 ck('first_turn',turns[0]==1 and len(turns)==len(returns)==60 and len(changes)==59)
 avg=sum(returns)/60;var=sum((r-avg)**2 for r in returns)/59
 vol=dec(var*12).sqrt();cagr=dec(wealth)**(D(1)/D(5))-1
 calc={'months':60,'cagr':cagr,'ann_vol_sample':vol,'max_month_end_dd':dec(dd),'ann_total_mean_vol_ratio':dec(avg*12)/vol,'paper_style_sharpe_3_81':(cagr-D('.0381'))/vol,'annual_gross_drift_l1':dec(sum(turns)/5),'annual_membership_oneway':dec(sum(changes)*12/59)}
 old_metrics=prior['science_result']['arms']['strict']['25'];actual=receipt['aggregate_only_metrics']
 ck('old equality',old_metrics==actual and set(calc)==set(actual))
 for key,value in calc.items():
  delta=abs(float(value)-actual[key]);maxerr=max(maxerr,delta);ck('independent_'+key,delta<=2e-11+2e-10*abs(actual[key]))
 db=p/'tasks.sqlite';dbhash=sha(db.read_bytes());ck('db pin',dbhash==receipt['private_db_sha256'])
 conn=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
 ck('integrity',conn.execute('pragma integrity_check').fetchone()[0]=='ok')
 counts=[conn.execute('select count(*) from '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')]
 ck('counts',counts==receipt['task_counts']==[1,1,1,0])
 task=conn.execute('select task_key,spec_sha,payload,state from tasks').fetchone()
 rr=conn.execute('select task_key,result,result_sha from receipts').fetchone()
 claim=conn.execute('select task_key,generation,claim_state from fixture_worker_claims').fetchone();conn.close()
 obj=json.loads(rr[1])
 ck('db receipt bind',rr[0]==task[0]==claim[0] and sha(can(obj))==rr[2]==receipt['receipt_sha256'] and sha(can(obj['result']))==obj['result_sha256']==receipt['result_sha256'])
 ck('db spec bind',json.loads(task[2])==spec and task[1]==obj['spec_sha256']==receipt['spec_sha256'] and task[3]=='COMPLETED' and claim[1:]==(1,'COMMITTED'))
 ck('db metric equality',obj['result']['metrics']==actual)
 ck('scope',obj['historical_data_access'] is True and obj['historical_first_availability']=='UNKNOWN' and obj['worker_raw_historical_data_access'] is False and obj['independent_oos'] is False and obj['decision_eligible'] is False and obj['esa_granted'] is False and obj['real_execution_authorized'] is False and obj['new_scientific_result'] is False and obj['new_market_requests']==obj['real_orders']==obj['result']['real_orders']==receipt['real_orders']==receipt['new_scientific_results']==0)
 ck('one worker',receipt['actual_worker_runs']==1)
 admission=json.loads((p/'admission.json').read_bytes());ck('admission',admission['admit']['status']=='ADMITTED' and admission['repeat']['status']=='ALREADY_ADMITTED' and admission['admit']['task_key']==admission['repeat']['task_key']==task[0])
 ck('unchanged_db',sha(db.read_bytes())==dbhash)
 r1=root/'ket-sourcebound-release-r1'/'actual-run'
 ck('r1_no_actual_dir',not r1.exists())
 print(json.dumps({'status':'PASS_SCOPED_INDEPENDENT_SOURCE_BOUND_ENGINEERING' if not errors else 'HOLD_MISMATCH','checks':n,'mismatches':errors,'max_abs_metric_error':maxerr,'prior_metrics_exact':old_metrics==actual,'first_full_risk_turnover_exact':str(turns[0]),'months':len(returns),'db_counts':counts,'generation':claim[1],'db_sha256':dbhash,'actual_receipt_sha256':sha((p/'receipt.json').read_bytes()),'r1_actual_dir_absent':not r1.exists(),'scope':'Independent exact Fraction gross drift, multiplicative fee and wealth path plus Decimal50 final statistics checked only against prior and persisted aggregate; no paper replication, new scientific evidence, OOS, new market data, Worker replay or trading. Private data never output; only aggregate verification. R1 named actual directory absent; not a general host-wide assertion.'},sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_EXCEPTION','checks':n,'mismatches':errors}));sys.exit(1)
sys.exit(bool(errors))

