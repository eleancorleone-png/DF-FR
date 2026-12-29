import ast,json,hashlib,stat,sys
from pathlib import Path
R=Path(__file__).resolve().parent;O=R.parent/'df-fr-binance-ws-qualification-20261229-private';L=R.parent/'df-fr-prospective-reference-weight-r1-20261229-private'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
try:
 p=read(R/'capture-protocol.json');lock=read(R/'capture-lock.json');pre=read(R/'independent-preflight.json');r=read(R/'capture-technical-receipt.json');ref=read(L/'lock.json')
 ck(sha(R/'capture.py')==p['source_code_sha256']==pre['code_sha256']);ck(pre['checks']==628 and pre['guard_comparison_cases']==606 and pre['network_connections']==0)
 ck(sha(R/'capture-protocol.json')==lock['capture_protocol_sha256']);ck(ref['locked_ms']==lock['reference_prelock_ms']==p['reference_prelock_ms']==1798541240380 and lock['locked_ms']>ref['locked_ms'])
 ck(sha(L/'protocol.json')==ref['protocol_sha256']==p['reference_protocol_sha256']);ck(sha(L/'reference.py')==ref['code_sha256'])
 for n in ['protocol.json','reference.py']:ck((L/n).read_bytes()==(L.parent/'df-fr-prospective-reference-weight-20261229-private'/n).read_bytes())
 ck(p['endpoint']=='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m' and p['max_closed_rows']==2 and p['max_seconds']==150 and p['receive_delay_ms_max']==15000 and p['decision_eligible'] is False)
 ck(r['status']=='HOLD_WS_STRICT_CONTRACT_NO_RETRY' and r['failure_category']=='EVENT_AFTER_LOCAL_RECEIVE' and r['last_stage']=='VALIDATE')
 ck(r['connection_attempts']==1 and r['connected'] and r['closed_records']==0)
 ck(r['counts']=={'received_messages':1,'unclosed_flag_frames':1,'closed_flag_frames':0,'closed_before_window_frames':0,'eligible_closed_frames':0})
 ck(r['synthetic_checks']==26)
 for k in ['source_clock_verified','local_private_readback_verified','closed_after_connect_verified','strict_unique_contiguous_verified','credentials_used','virtual_fills']:ck(r[k] is False)
 for k in ['real_orders','new_paid_cost','raw_market_values_output','economic_values_output','derived_economic_hashes_output']:ck(r[k]==0)
 ck(r['formal_qualification']=='NOT_EVALUATED')
 for n in ['capture.py','capture-lock.json','capture-protocol.json','capture-technical-receipt.json','closed.private.jsonl']:
  x=R/n;ck(x.is_file() and not x.is_symlink() and stat.S_IMODE(x.stat().st_mode)==0o600)
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 ck((R/'closed.private.jsonl').stat().st_size==0)
 ck((O/'closed.private.jsonl').stat().st_size==0 and read(O/'capture-technical-receipt.json')['status']=='HOLD_WS_NETWORK_OR_CONTRACT_NO_RETRY')
 ck(not (L/'private-reference-ledger.json').exists() and not (L/'technical.json').exists())
 a=ast.parse((R/'capture.py').read_text());calls=[x for x in ast.walk(a) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)]
 ck(sum(x.func.attr=='create_connection' for x in calls)==1 and sum(x.func.attr=='shutdown' for x in calls)==1 and not any(x.func.attr in ('send','reconnect') for x in calls))
 v=next(x for x in a.body if isinstance(x,ast.FunctionDef) and x.name=='validate')
 c=[x for x in ast.walk(v) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='need' and len(x.args)==2 and isinstance(x.args[1],ast.Constant) and x.args[1].value=='EVENT_AFTER_LOCAL_RECEIVE'];ck(len(c)==1 and ast.unparse(c[0].args[0])=='event <= rx')
 out={'status':'PASS_INDEPENDENT_TECHNICAL_HOLD','checks':checks,'connection_attempts_receipt':1,'http101_implied_by_checked_code':True,'first_unclosed_frame_rejected':True,'failure_category':'EVENT_AFTER_LOCAL_RECEIVE','closed_persisted_records':0,'reference_not_run':True,'old_hold_preserved':True,'no_new_network':True,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'root_cause':'TIMESTAMP_ORDER_VIOLATION_CONFIRMED; CLOCK_SOURCE_CAUSE_NOT_IDENTIFIED'}
 with (R/'independent-diagnostic-hold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_CHECK','checks':checks,'no_new_network':True}));sys.exit(1)

