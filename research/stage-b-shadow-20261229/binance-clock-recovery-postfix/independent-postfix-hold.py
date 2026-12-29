import json,hashlib,stat,sys
from pathlib import Path
R=Path(__file__).resolve().parent;O=R.parent/'df-fr-binance-ws-diagnostic-r2-20261229-private';L=R.parent/'df-fr-prospective-reference-weight-postfix-20261229-private'
n=0
def ck(v):
 global n
 n+=1
 if not v:raise AssertionError
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rd(p):return json.loads(p.read_bytes())
try:
 p=rd(R/'capture-protocol.json');l=rd(R/'capture-lock.json');r=rd(R/'capture-technical-receipt.json');ref=rd(L/'lock.json')
 ck(sha(R/'capture.py')==p['source_code_sha256']=='024a94fc6a9f90bd55249399bb44d78fd3575129a82d62cde5dce603c28a206c')
 ck((R/'capture.py').read_bytes()==(O/'capture.py').read_bytes().replace(b'df-fr-binance-ws-diagnostic-r2-20261229-private',b'df-fr-binance-ws-postfix-20261229-private').replace(b'df-fr-prospective-reference-weight-r1-20261229-private',b'df-fr-prospective-reference-weight-postfix-20261229-private').replace(b'1798541240380',b'1798542186875'))
 ck(sha(R/'capture-protocol.json')==l['capture_protocol_sha256']);ck(l['reference_prelock_ms']==p['reference_prelock_ms']==ref['locked_ms']==1798542186875 and l['locked_ms']>ref['locked_ms'])
 ck(sha(L/'protocol.json')==p['reference_protocol_sha256']==ref['protocol_sha256']);ck(sha(L/'reference.py')==ref['code_sha256'])
 ck(r['status']=='HOLD_WS_STRICT_CONTRACT_NO_RETRY' and r['failure_category']=='EVENT_AFTER_LOCAL_RECEIVE' and r['last_stage']=='VALIDATE')
 ck(r['connection_attempts']==1 and r['connected'] and r['closed_records']==0)
 ck(r['counts']=={'received_messages':1,'closed_flag_frames':1,'unclosed_flag_frames':0,'closed_before_window_frames':0,'eligible_closed_frames':0})
 for k in ['source_clock_verified','local_private_readback_verified','closed_after_connect_verified','strict_unique_contiguous_verified','credentials_used','virtual_fills']:ck(r[k] is False)
 for k in ['real_orders','new_paid_cost','raw_market_values_output','economic_values_output','derived_economic_hashes_output']:ck(r[k]==0)
 ck(r['formal_qualification']=='NOT_EVALUATED')
 ck(r['synthetic_checks']==26 and p['interval_seconds']==60 and p['max_seconds']==150 and p['max_closed_rows']==2 and p['receive_delay_ms_max']==15000 and not p['decision_eligible'])
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 for k in ['capture.py','capture-protocol.json','capture-lock.json','capture-technical-receipt.json','closed.private.jsonl']:
  x=R/k;ck(x.is_file() and not x.is_symlink() and stat.S_IMODE(x.stat().st_mode)==0o600)
 ck((R/'closed.private.jsonl').stat().st_size==0)
 ck(not (L/'private-reference-ledger.json').exists() and not (L/'technical.json').exists())
 out={'status':'PASS_INDEPENDENT_POSTFIX_STRICT_HOLD','checks':n,'new_market_requests':0,'connection_receipt_count':1,'first_closed_frame_rejected':True,'failure_category':'EVENT_AFTER_LOCAL_RECEIVE','closed_records':0,'reference_not_run':True,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
 with (R/'independent-postfix-hold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_CHECK','checks':n,'new_market_requests':0}));sys.exit(1)

