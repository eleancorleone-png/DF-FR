import json,hashlib,stat,sys,ast
from pathlib import Path
from decimal import Decimal
from fractions import Fraction as F
R=Path(__file__).resolve().parent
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
def read(n):return j(private(R/n))
def codehash(n):return hashlib.sha256(private(R/n)).hexdigest()
try:
 ck(stat.S_IMODE(R.stat().st_mode)==0o700 and not R.is_symlink())
 p=read('protocol.json');l=read('lock.json');c=read('capture-lock.json');cap=read('capture-technical-receipt.json');ref=read('reference-technical.json')
 ck(codehash('protocol.json')==l['protocol_sha256']==c['protocol_sha256']=='78c8e632c75059bc035f6656cd5ef27cba20fb2d26a25ebbb88bc8892a0178d9')
 ck(codehash('reference.py')==l['code_sha256']=='60c58c4607b8507f7829ef89377fe620d8f2ba463d6f8409f38d94136c1f5720' and codehash('capture.py')==c['capture_code_sha256']=='4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3')
 ck(codehash('lock.json')==c['reference_lock_sha256'] and l['locked_ms']==1798542418780 and c['locked_wall_ns']>l['locked_ms']*1000000)
 ck(p['scope']=='ARRIVAL_ORDER_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD' and p['connections']==1 and p['max_closed_records']==3 and p['max_seconds']==210 and p['accounts']==[['cash-fixed-v1','0'],['quarter-fixed-v1','1/4']] and p['no_trade'] and p['no_scores'])
 ck(cap['status']=='PASS_LOCAL_THREE_ARRIVAL_ORDERED_CLOSED_REFERENCE_ONLY' and cap['connected'] and cap['connection_attempts']==1 and cap['closed_records']==3 and cap['counts']=={'closed_flag_frames':3,'raw_cross_clock_fail_frames':50,'received_messages':50,'unclosed_flag_frames':47,'validated_frames':50})
 for name in ['decision_order_verified','decision_persisted','local_private_readback_verified','monotonic_arrival_order_verified','source_intra_clock_verified']:ck(cap[name] is True)
 ck(cap['absolute_cross_clock_qualification']=='HOLD' and cap['source_delay_qualification']=='UNKNOWN' and cap['raw_cross_clock_strict_all_observed_frames'] is False and cap['formal_qualification']=='NOT_EVALUATED')
 for name in ['raw_market_values_output','derived_economic_hashes_output','economic_values_output','real_orders','new_paid_cost']:ck(cap[name]==0)
 ck(cap['credentials_used'] is False and cap['virtual_fills'] is False)
 ck(ref['status']=='PASS_LOCAL_ARRIVAL_ORDER_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD' and ref['accounts']==2 and ref['reference_intervals']==1 and ref['closed_records']==3 and ref['arithmetic_checks']==20 and ref['private_readback'] and ref['process_order_verified'])
 ck(ref['decision_eligible'] is False and ref['source_clock_verified'] is False and ref['formal_qualification']=='NOT_EVALUATED')
 for name in ['raw_values_output','derived_hashes_output','economic_values_output','real_orders','virtual_fills']:ck(ref[name]==0)
 rows=[j(x) for x in private(R/'closed.private.jsonl').splitlines()]
 ck(len(rows)==3 and [x['record_index'] for x in rows]==[1,2,3])
 marks=[];raw_fail=0
 for x in rows:
  ck(set(x)=={'record_index','received_wall_ns','received_mono_ns','connected_wall_ns','connected_mono_ns','event_ms','open_ms','close_inclusive_ms','end_exclusive_ms','payload','wire_text','raw_cross_clock_strict_diagnostic_pass'})
  ck(all(type(x[k]) is int for k in ['received_wall_ns','received_mono_ns','connected_wall_ns','connected_mono_ns']) and c['locked_mono_ns']<x['connected_mono_ns']<x['received_mono_ns'])
  o=j(x['wire_text']);ck(o==x['payload']);k=o['k'];ck(o['e']=='kline' and o['s']==k['s']=='SOLUSDT' and k['i']=='1m' and k['x'] is True)
  a,b,e=k['t'],k['T'],o['E'];ck(all(type(y) is int for y in (a,b,e)) and a%60000==0 and b-a==59999 and e>=b)
  ck((a,b,b+1,e)==(x['open_ms'],x['close_inclusive_ms'],x['end_exclusive_ms'],x['event_ms']))
  vals={}
  for name in 'ohlcvq':
   q=k[name];ck(type(q) is str and 1<=len(q)<=64);v=Decimal(q);ck(v.is_finite() and v>=0);vals[name]=v
  ck(0<vals['l']<=min(vals['o'],vals['c'])<=max(vals['o'],vals['c'])<=vals['h'])
  rx=x['received_wall_ns']//1000000;cn=x['connected_wall_ns']//1000000
  expect=bool(e<=rx and a>l['locked_ms'] and b+1>cn and rx>=b+1 and rx-(b+1)<=15000 and rx>=cn)
  ck(expect is x['raw_cross_clock_strict_diagnostic_pass']);raw_fail+=not expect
  marks.append(F(vals['c']))
 ck(raw_fail==3)
 for a,b in zip(rows,rows[1:]):
  ck(a['open_ms']+60000==b['open_ms'] and a['event_ms']<b['event_ms'] and a['received_mono_ns']<b['received_mono_ns'])
  ck(a['connected_mono_ns']==b['connected_mono_ns'] and a['connected_wall_ns']==b['connected_wall_ns'])
 ck(rows[-1]['received_mono_ns']-rows[0]['connected_mono_ns']<=210*10**9)
 d=read('decision.private.json');m=read('decision-commit.private.json')
 a,b,z=[x['received_mono_ns'] for x in rows];dt=d['decision_mono_ns'];ct=m['decision_committed_mono_ns']
 ck(a<dt<ct<b<z)
 ck(d=={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.DECISION.v1','scope':'ARRIVAL_ORDER_REFERENCE_ONLY','first_closed_received_mono_ns':a,'decision_mono_ns':dt,'targets':p['accounts'],'decision_rule':'PRELOCKED_FIXED_NOT_PRICE_DEPENDENT','real_orders':0,'virtual_fills':False})
 ck(m=={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.COMMIT.v1','decision_committed_mono_ns':ct,'decision_mono_ns':dt,'first_closed_received_mono_ns':a})
 ledger=read('reference-ledger.private.json');ck(ledger['records']==rows and ledger['targets']==d and ledger['decision']==m)
 ck(ledger['scope']==p['scope'] and ledger['real_orders']==0 and ledger['virtual_fills'] is False and ledger['formal_qualification']=='NOT_EVALUATED')
 # Independent arithmetic; no execution of original reference or kernel.
 ret=marks[2]/marks[1]-1
 results=ledger['results'];ck(len(results)==4)
 arith=0
 for item,(acct,weight,fee) in zip(results,[(a,F(w),f) for a,w in p['accounts'] for f in (F(0),F(25,10000))]):
  g=weight*ret;turn=2*weight;net=(1-fee*turn)*(1+g)-1;nextw=[weight*(1+ret)/(1+g),(1-weight)/(1+g)]
  ck(item['account']==acct and item['target']==list(map(str,[weight,1-weight])) and F(item['hypothetical_fee'])==fee);arith+=3
  for k,v in [('reference_return',ret),('net_reference_return',net),('gross_turnover',turn)]:ck(F(item[k])==v);arith+=1
  ck([F(i) for i in item['next_weights']]==nextw);arith+=2
  ck(net>-1 and min(nextw)>=0 and sum(nextw)==1 and 0<=weight<=F(1,4) and turn<=F(1,2));arith+=5
 ck(ledger==read('reference-ledger.private.json') and rows==[j(x) for x in private(R/'closed.private.jsonl').splitlines()])
 out={'status':'PASS_INDEPENDENT_ARRIVAL_REFERENCE_ONLY','checks':checks,'independent_economic_arithmetic_checks':arith,'persisted_closed_records':3,'source_labels_contiguous_verified':True,'source_intra_clock_verified':True,'monotonic_fixed_decision_order_verified':True,'strict_cross_clock_failed_closed_records':raw_fail,'strict_fifty_frame_failure_counter_receipt_only':True,'reference_accounts':2,'reference_intervals':1,'reference_rows':4,'reference_private_readback':True,'no_new_connections':True,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'actual_fills':0,'real_orders':0,'decision_eligible':False,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED','limits':'process receipt order not venue availability, executable prices, clock synchrony, real trading, or Stage B acceptance'}
 with (R/'independent-arrival-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_ARRIVAL_CHECK','checks':checks,'no_new_connections':True,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0}));sys.exit(1)

