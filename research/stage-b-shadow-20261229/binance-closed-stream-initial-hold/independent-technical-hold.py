import ast,hashlib,json,stat,os,sys
from pathlib import Path
R=Path(__file__).resolve().parent; REF=R.parent/'df-fr-prospective-reference-weight-20261229-private'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def read(p):return json.loads(p.read_text())
def hash_code(p):return hashlib.sha256(p.read_bytes()).hexdigest()
try:
 protocol=read(R/'capture-protocol.json'); lock=read(R/'capture-lock.json'); receipt=read(R/'capture-technical-receipt.json'); dep=read(R/'dependency-technical-receipt.json')
 ref=read(REF/'lock.json'); ck(hash_code(REF/'protocol.json')==ref['protocol_sha256']);ck(hash_code(REF/'reference.py')==ref['code_sha256'])
 ck(ref['locked_ms']==lock['reference_prelock_ms']==protocol['reference_prelock_ms']);ck(ref['protocol_sha256']==protocol['reference_protocol_sha256']);ck(lock['locked_ms']>ref['locked_ms']);ck(hash_code(R/'capture-protocol.json')==lock['capture_protocol_sha256']);ck(hash_code(R/'capture.py')==protocol['source_code_sha256'])
 ck(protocol['max_closed_rows']==2 and protocol['max_seconds']==150 and protocol['interval_seconds']==60 and protocol['receive_delay_ms_max']==15000 and protocol['decision_eligible'] is False)
 for folder in (R,REF):ck(stat.S_IMODE(folder.stat().st_mode)==0o700 and not folder.is_symlink())
 for name in ['capture.py','capture-protocol.json','capture-lock.json','capture-technical-receipt.json','closed.private.jsonl']:
  p=R/name;ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 ck((R/'closed.private.jsonl').stat().st_size==0)
 ck(receipt['status']=='HOLD_WS_NETWORK_OR_CONTRACT_NO_RETRY' and receipt['connected'] is True and receipt['connection_attempts']==1 and receipt['closed_records']==0)
 for k in ('source_clock_verified','closed_after_connect_verified','strict_unique_contiguous_verified','local_private_readback_verified','credentials_used','virtual_fills'):ck(receipt[k] is False)
 for k in ('raw_market_values_output','economic_values_output','derived_economic_hashes_output','real_orders','new_paid_cost'):ck(receipt[k]==0)
 ck(receipt['formal_qualification']=='NOT_EVALUATED')
 ck(receipt['synthetic_checks']==10)
 ck(not (REF/'private-reference-ledger.json').exists() and not (REF/'technical.json').exists())
 tree=ast.parse((R/'capture.py').read_text())
 def callattr(a,n):return isinstance(a,ast.Call) and isinstance(a.func,ast.Attribute) and a.func.attr==n
 ck(sum(callattr(a,'create_connection') for a in ast.walk(tree))==1)
 ck(sum(callattr(a,'recv') for a in ast.walk(tree))==1)
 ck(sum(callattr(a,'shutdown') for a in ast.walk(tree))==1)
 ck(not any(callattr(a,'send') or callattr(a,'reconnect') for a in ast.walk(tree)))
 # Test static validator only with fabricated messages, no main/import execution.
 from decimal import Decimal
 funcs=[a for a in tree.body if isinstance(a,ast.FunctionDef) and a.name in ('need','safe_json','validate')]
 ns={'json':json,'Decimal':Decimal,'LOCK_MS':ref['locked_ms'],'MAX_DELTA':15000}
 code=ast.Module(body=funcs,type_ignores=[]);exec(compile(code,'synthetic-validator-only','exec'),ns)
 t=((ref['locked_ms']//60000)+1)*60000;end=t+59999
 k={'e':'kline','s':'SOLUSDT','E':t+1,'k':{'s':'SOLUSDT','i':'1m','x':False,'t':t,'T':end}}
 ck(ns['validate'](json.dumps(k),t+1,t) is None)
 try:ns['validate'](json.dumps(k),t,t)
 except ValueError:pass
 else:raise AssertionError
 checks+=1
 # Expected mid-minute connection's first postlock event may have opened before connection.
 k['E']=end+1;k['k'].update(x=True,o='1',h='1',l='1',c='1',v='1',q='1')
 ck(ns['validate'](json.dumps(k),end+2,t+1000) is not None)
 out={'status':'PASS_TECHNICAL_HOLD_CONFIRMED','checks':checks,'capture_connection_attempt_receipt':1,'handshake_101_implied_by_checked_code':True,'closed_persisted_record_count':0,'restricted_source_file_empty':True,'retry_detected_in_static_code':False,'reference_ledger_not_created':True,'cause_class':'UNKNOWN_NETWORK_OR_CONTRACT','synthetic_clock_skew_open_frame_holds':True,'synthetic_closed_after_connection_with_open_before_connect_allowed':True,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'new_requests':0}
 p=R/'independent-technical-hold.json'
 with p.open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_CHECK','checks':checks,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'new_requests':0}));sys.exit(1)

