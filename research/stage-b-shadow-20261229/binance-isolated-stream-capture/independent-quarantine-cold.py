import ast,json,hashlib,stat,sys
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parent;OLD=R.parent/'df-fr-binance-ws-diagnostic-r2-20261229-private';REF=R.parent/'df-fr-prospective-reference-weight-r1-20261229-private'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def j(s):
 def pairs(xs):
  d=dict(xs);ck(len(d)==len(xs));return d
 return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
def read(p):return j(p.read_text())
def hash_code(p):return hashlib.sha256(p.read_bytes()).hexdigest()
try:
 p=read(R/'protocol.json');l=read(R/'lock.json');prior=read(R/'independent-preflight.json');r=read(R/'technical.json')
 ck(hash_code(R/'capture.py')==l['code_sha256']==prior['code_sha256'])
 ck(hash_code(R/'protocol.json')==l['protocol_sha256']==prior['protocol_sha256'] and hash_code(OLD/'capture.py')==p['strict_sha256'])
 ck(l['locked_ms']==1798541737457 and p['max_seconds']==150 and p['connections']==1 and p['max_closed_records']==2 and p['no_retry'] and p['scope']=='QUARANTINED_CLOCK_UNCERTAIN' and p['strict_rejection_is_sticky'])
 ck(prior['checks']==1023 and prior['network_connections']==0)
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 for n in ['capture.py','lock.json','protocol.json','technical.json','quarantine.private.jsonl']:
  x=R/n;ck(x.is_file() and not x.is_symlink() and stat.S_IMODE(x.stat().st_mode)==0o600)
 ck(r['status']=='PASS_LOCAL_QUARANTINE_CAPTURE_ONLY' and r['failure_category']=='NONE' and r['http_status']==101 and r['connections']==1 and r['closed_records']==2 and r['received_frames']==36 and r['private_readback'] is True)
 ck(r['strict_rejection_counts']=={'EVENT_AFTER_LOCAL_RECEIVE':23})
 for k in ['decision_eligible','economic_scoring','source_clock_verified','strict_window_all_passed']:ck(r[k] is False)
 for k in ['raw_market_values_output','derived_hashes_output','economic_values_output','real_orders','virtual_fills']:ck(r[k]==0)
 ck(r['scope']=='QUARANTINED_CLOCK_UNCERTAIN' and r['formal_qualification']=='NOT_EVALUATED')
 # Only read the two persisted private records with deterministic local checks. No values or file digest are emitted.
 path=R/'quarantine.private.jsonl'
 z=path.read_text().splitlines();ck(len(z)==2 and all(z));records=[j(x) for x in z];q=[]
 for x in records:
  ck(set(x)=={'schema','scope','decision_eligible','formal_qualification','economic_scoring','real_orders','seq','received_wall_ms_unqualified','received_monotonic_ns','wire'})
  ck(x['schema']=='df-fr/private-quarantine-observation/v1' and x['scope']=='QUARANTINED_CLOCK_UNCERTAIN' and x['decision_eligible'] is False and x['formal_qualification']=='NOT_EVALUATED' and x['economic_scoring'] is False and x['real_orders']==0)
  ck(type(x['seq']) is int and 1<=x['seq']<=r['received_frames'] and type(x['received_wall_ms_unqualified']) is int and type(x['received_monotonic_ns']) is int)
  w=x['wire'];ck(type(w) is str and 0<len(w)<=65536)
  o=j(w);k=o['k'];ck(type(o) is dict and o['e']=='kline' and o['s']=='SOLUSDT' and type(k) is dict and k['s']=='SOLUSDT' and k['i']=='1m' and k['x'] is True)
  a,b,e=k['t'],k['T'],o['E'];ck(all(type(v) is int for v in (a,b,e)) and a%60000==0 and b-a==59999 and e>=b)
  vals=[]
  for n in ['o','h','l','c','v','q']:
   s=k[n];ck(type(s) is str and 1<=len(s)<=64)
   d=Decimal(s);ck(d.is_finite() and d>=0);vals.append(d)
  op,hi,lo,cl,vol,quote=vals;ck(0<lo<=min(op,cl)<=max(op,cl)<=hi)
  q.append((a,b,e,x['seq'],x['received_monotonic_ns'],x['received_wall_ms_unqualified']))
 # Validate only source labels and actual recorded monotonic ordering; no wall clock qualification.
 ck(q[1][0]==q[0][0]+60000 and q[1][2]>q[0][2] and q[1][3]>q[0][3] and q[1][4]>q[0][4])
 ck(0<q[1][4]-q[0][4]<=150*10**9)
 closed_clock_reject_count=sum(e>rx for a,b,e,i,m,rx in q)
 ck(closed_clock_reject_count<=r['strict_rejection_counts']['EVENT_AFTER_LOCAL_RECEIVE'])
 # 36-frame counter covers discarded open frames not persisted; cannot independently recompute all 23.
 ck(r['strict_rejection_counts']['EVENT_AFTER_LOCAL_RECEIVE']<=r['received_frames'])
 ck(records==[j(x) for x in path.read_text().splitlines()])
 ck(not (REF/'private-reference-ledger.json').exists() and not (REF/'technical.json').exists())
 a=ast.parse((R/'capture.py').read_text());calls=[x for x in ast.walk(a) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)]
 ck(sum(x.func.attr=='create_connection' for x in calls)==1 and not any(x.func.attr in ('send','reconnect') for x in calls))
 out={'status':'PASS_INDEPENDENT_QUARANTINE_CAPTURE_ONLY','checks':checks,'persisted_closed_structure_count':2,'continuous_source_labels_verified':True,'monotonic_receipt_order_verified':True,'pair_monotonic_span_within_bound':True,'private_readback':True,'connection_receipt_count':1,'received_frames_receipt_count':36,'strict_rejection_count_receipt':23,'strict_all_messages_counter_independently_recomputed':False,'reason':'discarded unclosed frames were not retained','source_clock_verified':False,'strict_window_all_passed':False,'formal_qualification':'NOT_EVALUATED','decision_eligible':False,'economic_scoring':False,'reference_ledger_not_run':True,'new_connections':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'virtual_fills':0,'real_orders':0}
 with (R/'independent-quarantine-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_QUARANTINE_CHECK','checks':checks,'new_connections':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0}));sys.exit(1)

