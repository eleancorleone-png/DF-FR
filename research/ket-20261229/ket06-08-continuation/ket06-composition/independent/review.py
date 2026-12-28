import sys, json, hashlib, sqlite3, math
from pathlib import Path
from fractions import Fraction as F
root=Path(sys.argv[1]); p=root/'ket06-run'; checks=0; errors=[]; maxerr=0.0
def ck(k,v):
 global checks
 checks+=1
 if not v: errors.append(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def read(n):return json.loads((p/n).read_bytes())
def near(k,a,b):
 global maxerr
 d=abs(float(a)-float(b));maxerr=max(maxerr,d);ck(k,math.isfinite(d) and d<1e-12)
def vec(k,a,b):
 ck(k+'length',len(a)==len(b))
 for x,y in zip(a,b):near(k,x,y)
def rats(a):return list(map(F,a))
try:
 receipts=read('receipt.json');lock=read('composition-lock.json');spec=read('spec.json');receipt=receipts['receipt']
 pins={'receipt.json':'10fbb146cf7ad4432ae1a8a3d1ad8fab5318007607903c78ec8fb0fa42a6228a','composition-lock.json':'5527530e656b18e67cea2319de25c1ebfd8f63b2ff93268f43cd1c032fe5f8e5','tasks.sqlite':'f69409dfba9c57005fabda92031185c1c06e5d7728e8f2250bf9e57d10afb0c4'}
 for n,h in pins.items():ck(n,sha((p/n).read_bytes())==h)
 ck('composition_source',sha((root/'ket06_composition.py').read_bytes())=='fe580da38c237c5c8fa38652f50c522c4b7f035a75f97d3f6d12757bd5fa96b2')
 src=root/'candidate/src/df_fr_runtime'
 for n,k in [('portfolio_target.py','implementation_sha256'),('faber_kernel.py','kernel_sha256')]:ck(n,sha((src/n).read_bytes())==spec[k])
 refs=lock['knowledge']
 ck('roles',set((v['content_hash'],v['role']) for v in refs.values())=={('ed5c3aee89d406ddf21f0012c8ce422d39e1983cb9bdfeaeed88b03d08062fcb','CONDITIONAL_NET_TARGET_MOVEMENT_NOT_FILL'),('8ad7ff24bd583ee9dc44163b074483978211d152de1af7ca6749e02950dee28c','NEGATIVE_ZERO_OPPORTUNITY_NO_ASSUMED_SAVING')})
 fixture={'clock':lock['context']['clock'],'months':[202001,202002,202003],'known':[201912,202001,202002],'sleeves':lock['context']['sleeves'],'ticks':[[1000,-1000,0],[-500,300,0],[200,400,0]],'unit':'SIMPLE_RETURN_1E4'}
 ck('fixture',sha(canon(fixture))==spec['fixture_sha256']==lock['context']['source_sha256'])
 ck('context_scope',lock['context']['real_execution_authorized'] is False and lock['context']['fee_bp']==10 and lock['context']['fee_unit']=='BP_PER_L1_INCLUDING_CASH')
 ck('lengths',len(lock['inputs'])==len(lock['target_movement'])==len(receipt['result']['rows'])==3)
 prev_parts=prev_target=None;drift=[F(0),F(0),F(1)];wealth=F(1);movements=[];turns=[]
 for i,(row,audit,out) in enumerate(zip(lock['inputs'],lock['target_movement'],receipt['result']['rows'])):
  m=fixture['months'][i];k=fixture['known'][i]
  ck('clock',row['month']==audit['month']==out['month']==m and row['decision_known']==out['known']==k)
  ck('unique_sleeves',len(row['sleeves'])==len(set(s['id'] for s in row['sleeves']))==2)
  parts=[]
  for j,s in enumerate(row['sleeves']):
   ck('same_context',s['context']==lock['context'])
   if s['status']=='UNKNOWN':
    ck('unknown',s['known'] is None and s['available'] is None and s['risk_mix'] is None)
    ck('unknown_scope',audit['dispositions'][j]=='UNASSIGNED_RESEARCH_BUDGET_RESIDUAL_CASH_NOT_LIVE_LIQUIDATION')
    parts.append([F(0),F(0),F(1,2)])
   else:
    ck('known_clock',s['known']<=s['available']<=k<m and s['status']=='MATURED_MATCH_FIXTURE')
    v=rats(s['risk_mix']);ck('simplex',sum(v)==1 and min(v)>=0);parts.append([v[0]/2,v[1]/2,F(0)])
    ck('known_scope',audit['dispositions'][j]=='FIXED_ARTIFICIAL_MATCH_BUDGET')
   ck('contribution',rats(audit['contributions'][j])==parts[-1])
  target=list(map(sum,zip(*parts)));ck('aggregate',target==rats(audit['aggregate_target']) and sum(target)==1)
  ck('expression',target[:2]==rats(spec['expression']['targets'][i]['risk_weights']))
  if i:
   g=sum(abs(x-y) for a,b in zip(parts,prev_parts) for x,y in zip(a,b));n=sum(abs(x-y) for x,y in zip(target,prev_target));ck('triangle',0<=n<=g)
   ck('intent', [g,n,g-n]==[F(audit[key]) for key in ('gross_intended_target_l1','net_target_l1','opposing_target_movement')]);movements.append([str(g),str(n),str(g-n)])
  else:ck('initial_no_target_delta',all(audit[key] is None for key in ('gross_intended_target_l1','net_target_l1','opposing_target_movement')))
  returns=[F(v,10000) for v in fixture['ticks'][i]];gross=sum(w*r for w,r in zip(target,returns));turn=sum(abs(a-b) for a,b in zip(target,drift));fee=turn/1000;net=(1+gross)*(1-fee)-1;wealth*=1+net;drift=[w*(1+r)/(1+gross) for w,r in zip(target,returns)]
  vec('target',out['target'],target);vec('drift',out['drift'],drift)
  for key,value in [('gross',gross),('l1_including_cash',turn),('fee_rate',fee),('net',net),('wealth',wealth)]:near(key,out[key],value)
  turns.append(str(turn));prev_parts,prev_target=parts,target
 ck('expression_digest',sha(canon(spec['expression']))==spec['expression_sha256'] and spec['expression']==lock['expression']==receipt['expression'])
 ck('runid',spec['run_id']==receipt['run_id']=='ket06-'+pins['composition-lock.json'])
 ck('spec_digest',sha(canon(spec))==receipt['spec_sha256']==receipts['spec_sha256'])
 ck('result_digest',sha(canon(receipt['result']))==receipt['result_sha256']==receipts['result_sha256'])
 con=sqlite3.connect((p/'tasks.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)
 ck('db_integrity',con.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
 counts=[con.execute('SELECT COUNT(*) FROM '+n).fetchone()[0] for n in ('tasks','receipts','fixture_worker_claims','research_assets')]
 ck('counts',counts==[1,1,1,0]==receipts['task_counts'])
 t=con.execute('SELECT task_key,spec_sha,payload,state FROM tasks').fetchone();r=con.execute('SELECT task_key,result,result_sha FROM receipts').fetchone();c=con.execute('SELECT task_key,generation,claim_state FROM fixture_worker_claims').fetchone()
 ck('db_bind',t[0]==r[0]==c[0] and t[1]==receipt['spec_sha256'] and json.loads(t[2])==spec and t[3]=='COMPLETED')
 ck('db_receipt',json.loads(r[1])==receipt and r[2]==sha(canon(receipt)))
 ck('commit',c[1:]==(1,'COMMITTED'))
 con.close()
 admission=read('admission.json');ck('admission',admission['admit']['status']=='ADMITTED' and admission['repeat']['status']=='ALREADY_ADMITTED' and admission['admit']['task_key']==admission['repeat']['task_key']==t[0] and admission['composition_lock_sha256']==pins['composition-lock.json'])
 ck('scope',receipt['scope']=='SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION_RESEARCH_ONLY' and receipt['real_execution_authorized'] is False and receipt['esa_granted'] is False and receipt['decision_eligible'] is False and receipt['historical_data_access'] is False and receipt['new_market_requests']==0 and receipt['real_orders']==0 and receipt['result']['scientific_result'] is False and receipts['new_scientific_results']==0)
 ck('movement_negative_controls',movements==[['2','0','2'],['1','1','0']] and turns==['2','1/10','1'])
 for n,h in pins.items():ck('unchanged_'+n,sha((p/n).read_bytes())==h)
 print(json.dumps({'status':'PASS_SCOPED_INDEPENDENT_COLD' if not errors else 'HOLD_MISMATCH','checks':checks,'mismatches':errors,'max_abs_error':maxerr,'pins':pins,'movement_gross_net_gap':movements,'actual_synthetic_l1':turns,'counts':counts,'generation':1,'scope':'Synthetic target cancellation is not realized fee saving. Unknown is unassigned half budget in this research-only fixture. No new scientific result, production inference, market, account, order or ESA; no worker replay. External knowledge lock not worker-native validation.'},sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_EXCEPTION','checks':checks,'mismatches':errors}))
 sys.exit(1)
sys.exit(bool(errors))

