import json,hashlib,stat,sys
from pathlib import Path
from decimal import Decimal
from fractions import Fraction as F
R=Path(__file__).resolve().parent
S=R.parent/'df-fr-wide-shadow-seeds-20261229-private'/'candidate-seeds.json'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def j(s):
 def pairs(xs):
  d=dict(xs);ck(len(d)==len(xs));return d
 return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
def private(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return p.read_bytes()
def rd(n):return j(private(R/n))
def hs(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
try:
 ck(stat.S_IMODE(R.stat().st_mode)==0o700 and not R.is_symlink())
 p=rd('protocol.json');l=rd('lock.json');c=rd('capture-lock.json');cap=rd('capture-technical-receipt.json');ref=rd('reference-technical.json');state=rd('run-state-technical.json')
 ck(hs(R/'protocol.json')==l['protocol_sha256']==c['protocol_sha256']=='eb7df5f0d37364765b1f25cfa09ed93c30287efe358c5da323ceb6f1c92e3c94')
 ck(hs(R/'reference.py')==l['code_sha256']=='83506d51eaa54893d2c9f15c48743a3c97d294cc33cbb8135eb61e4121300ba8')
 ck(hs(R/'capture.py')==c['capture_code_sha256']=='d1ecbeaeeea43f5cd8465d6198630c7c392abc5332a0c6887fc857368c9f62a5')
 ck(hs(R/'lock.json')==c['reference_lock_sha256'] and c['locked_wall_ns']>l['locked_ms']*1000000 and l['locked_ms']==1798543007843)
 ck(hs(S)==p['seed_sha256']==c['seed_sha256']=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902')
 ck(p['scope']=='ARRIVAL_WIDE_REFERENCE_ONLY' and p['connections']==1 and p['max_seconds']==900 and p['closed_records']==12 and p['decision_after_records']==list(range(6,11)) and p['reference_intervals']==[[i,i+1] for i in range(7,12)])
 ck(cap['status']=='PASS_LOCAL_TWELVE_ARRIVAL_WIDE_REFERENCE_ONLY' and cap['connection_attempts']==1 and cap['connected'] and cap['closed_records']==12 and cap['decision_records']==5)
 ck(cap['counts']=={'closed_flag_frames':12,'raw_cross_clock_fail_frames':239,'received_messages':249,'unclosed_flag_frames':237,'validated_frames':249})
 for k in ('decision_order_verified','decision_persisted','local_private_readback_verified','monotonic_arrival_order_verified','source_intra_clock_verified'):ck(cap[k] is True)
 ck(cap['absolute_cross_clock_qualification']=='HOLD' and cap['source_delay_qualification']=='UNKNOWN' and cap['raw_cross_clock_strict_all_observed_frames'] is False and cap['formal_qualification']=='NOT_EVALUATED')
 for k in ('derived_economic_hashes_output','economic_values_output','new_paid_cost','raw_market_values_output','real_orders'):ck(cap[k]==0)
 ck(cap['credentials_used'] is False and cap['virtual_fills'] is False)
 ck(ref['status']=='PASS_LOCAL_WIDE_ARRIVAL_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD' and ref['closed_records']==12 and ref['decision_records']==5 and ref['candidates']==12 and ref['reference_account_paths']==24 and ref['reference_intervals']==5 and ref['fee_arms']==2 and ref['arithmetic_checks']==720 and ref['private_readback'])
 for k in ('decision_eligible','economic_scoring','source_clock_verified'):ck(ref[k] is False)
 for k in ('raw_values_output','economic_values_output','derived_hashes_output','real_orders','virtual_fills'):ck(ref[k]==0)
 ck(state['reference_calculation_status']==ref['status'] and state['status']==cap['status'])
 seeds=j(S.read_bytes())['rows'];ck(len(seeds)==12 and len({r['native_candidate_id'] for r in seeds})==12)
 def astv(a,f,t='b',d=0):
  ck(type(a) is list and a and d<=4)
  if a[0]=='term':
   ck(len(a)==3 and a[1]==t)
   if t=='b':ck(type(a[2]) is bool);return a[2]
   ck(a[2] in ('body','delta1','delta5','0'));return f[a[2]] if a[2] in f else F(0)
  ck(t=='b' and len(a)==3 and a[0] in ('gt','lt','and'))
  if a[0]=='and':return astv(a[1],f,'b',d+1) & astv(a[2],f,'b',d+1)
  x,y=astv(a[1],f,'n',d+1),astv(a[2],f,'n',d+1);return x>y if a[0]=='gt' else x<y
 for r in seeds:ck(r['native_candidate_id']==digest({'grammar':'M12_S0_TYPED_BOOL_V1','decision_ms':60000,'ast':r['ast']}))
 rows=[j(x) for x in private(R/'closed.private.jsonl').splitlines()];ck(len(rows)==12 and [x['record_index'] for x in rows]==list(range(1,13)))
 labels=[];strictfails=0
 for row in rows:
  ck(all(type(row[k]) is int for k in ('received_wall_ns','received_mono_ns','connected_wall_ns','connected_mono_ns')) and c['locked_mono_ns']<row['connected_mono_ns']<row['received_mono_ns'])
  o=j(row['wire_text']);ck(o==row['payload']);k=o['k'];ck(o['s']==k['s']=='SOLUSDT' and o['e']=='kline' and k['i']=='1m' and k['x'] is True)
  a,b,e=k['t'],k['T'],o['E'];ck(all(type(x) is int for x in (a,b,e)) and a%60000==0 and b-a==59999 and e>=b)
  ck((a,b,b+1,e)==(row['open_ms'],row['close_inclusive_ms'],row['end_exclusive_ms'],row['event_ms']))
  v={}
  for n in 'ohlcvq':
   ck(type(k[n]) is str and 1<=len(k[n])<=64);x=Decimal(k[n]);ck(x.is_finite() and x>=0);v[n]=F(x)
  ck(0<v['l']<=min(v['o'],v['c'])<=max(v['o'],v['c'])<=v['h'])
  rt=row['received_wall_ns']//1000000;cn=row['connected_wall_ns']//1000000
  strict=(e<=rt and a>l['locked_ms'] and b+1>cn and rt>=b+1 and rt-(b+1)<=15000 and rt>=cn)
  ck(strict is row['raw_cross_clock_strict_diagnostic_pass']);strictfails+=not strict
  labels.append((a,e,v['o'],v['c']))
 for i in range(11):
  a,b=rows[i],rows[i+1];ck(labels[i+1][0]==labels[i][0]+60000 and labels[i+1][1]>labels[i][1] and a['received_mono_ns']<b['received_mono_ns'])
  ck(a['connected_mono_ns']==b['connected_mono_ns'] and a['connected_wall_ns']==b['connected_wall_ns'])
 ck(rows[-1]['received_mono_ns']-rows[0]['connected_mono_ns']<=900*10**9 and strictfails<=cap['counts']['raw_cross_clock_fail_frames'])
 ds=[];cs=[];targets=[]
 for i in range(6,11):
  d=rd(f'decision-{i:02}.private.json');m=rd(f'decision-{i:02}-commit.private.json');ds.append(d);cs.append(m)
  now=rows[i-1]['received_mono_ns'];nxt=rows[i]['received_mono_ns'];dt=d['decision_mono_ns'];ct=m['decision_committed_mono_ns'];ck(now<dt<ct<nxt)
  ck(d['schema']=='DF-FR.ARRIVAL.WIDE.TARGET.DECISION.v1' and d['scope']=='ARRIVAL_WIDE_REFERENCE_ONLY' and d['after_record_index']==i and d['prior_receive_mono_ns']==now and d['real_orders']==0 and d['virtual_fills'] is False)
  ck(m=={'schema':'DF-FR.ARRIVAL.WIDE.TARGET.COMMIT.v1','after_record_index':i,'prior_receive_mono_ns':now,'decision_mono_ns':dt,'decision_committed_mono_ns':ct})
  jx=i-1;cl=labels[jx][3];f={'body':cl-labels[jx][2],'delta1':cl-labels[jx-1][3],'delta5':cl-labels[jx-5][3]}
  t=[{'candidate_id':s['native_candidate_id'],'target':'1/4' if astv(s['ast'],f) else '0'} for s in seeds]
  ck(d['decisions']==t and t[0]['target']=='0' and t[1]['target']=='1/4');targets.append({x['candidate_id']:F(x['target']) for x in t})
 book=rd('reference-ledger.private.json');ck(book['rows']==rows and book['decisions']==ds and book['commits']==cs)
 ck(book['scope']==p['scope'] and book['real_orders']==0 and book['virtual_fills'] is False and book['formal_qualification']=='NOT_EVALUATED')
 ck(len(book['book'])==24)
 arithmetic=0
 for s in seeds:
  id=s['native_candidate_id']
  for fee in (F(0),F(25,10000)):
   a=book['book'][id+'|'+str(fee)];ck(a['candidate_id']==id and F(a['hypothetical_fee'])==fee and len(a['steps'])==5)
   prev=[F(0),F(1)];wealth=F(1)
   for jx,step in enumerate(a['steps']):
    w=targets[jx][id];rr=labels[7+jx][3]/labels[6+jx][3]-1;g=w*rr
    turn=abs(w-prev[0])+abs(1-w-prev[1]);net=(1-fee*turn)*(1+g)-1
    drift=[w*(1+rr)/(1+g),(1-w)/(1+g)];wealth*=1+net
    ck(step['decision_after_record']==6+jx and step['reference_start_record']==7+jx and step['reference_end_record']==8+jx)
    for k,v in [('target',w),('reference_return',rr),('net_reference_return',net),('gross_l1',turn),('wealth',wealth)]:ck(F(step[k])==v);arithmetic+=1
    ck([F(z) for z in step['next_weights']]==drift);arithmetic+=2
    ck(0<=w<=F(1,4) and net>-1 and wealth>0 and min(drift)>=0 and sum(drift)==1 and 0<=turn<=2)
    prev=drift
 ck(book==rd('reference-ledger.private.json') and rows==[j(x) for x in private(R/'closed.private.jsonl').splitlines()])
 out={'status':'PASS_INDEPENDENT_WIDE_ARRIVAL_REFERENCE_ONLY','checks':checks,'exact_arithmetic_field_checks':arithmetic,'persisted_closed_records':12,'candidate_structures':12,'decision_records':5,'reference_account_paths':24,'reference_intervals':5,'reference_steps':120,'source_labels_contiguous_verified':True,'prefix_target_recomputed':True,'monotonic_commit_order_verified':True,'private_readback':True,'all_frame_failure_count_receipt_only':True,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED','decision_eligible':False,'economic_scoring':False,'new_connections':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0,'virtual_fills':0}
 with (R/'independent-wide-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_WIDE_CHECK','checks':checks,'new_connections':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0}));sys.exit(1)

