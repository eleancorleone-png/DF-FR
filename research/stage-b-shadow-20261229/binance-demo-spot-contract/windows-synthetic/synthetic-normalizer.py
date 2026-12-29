import json,hashlib,sys,os
from pathlib import Path
p=Path('/mnt/c/Users/NorthStarLab/DF-FR-DEMO-READ-SYNTH-20261229')
r=p/'receipts.py'
assert hashlib.sha256(r.read_bytes()).hexdigest()=='74720b56530f5cc483801026634c9ca91488813a2c6a7b179f0152ec890a6efa'
sys.path.insert(0,str(p));import receipts
q=json.loads((p/'synthetic-fixtures.json').read_text(encoding='utf-8-sig'))
_,a=receipts.time_receipt(q['time']['body'],q['time']['transport'])
_,b=receipts.account_receipt(q['account']['body'],q['account']['transport'])
assert a['status']=='PASS_DEMO_TIME_RESPONSE_SHAPE_ONLY' and b['status']=='PASS_DEMO_SPOT_ACCOUNT_RESPONSE_SHAPE_ONLY'
assert b['order_authorized_by_this_receipt'] is False and b['credential_trade_permission']=='UNKNOWN'
out={'status':'PASS_SYNTHETIC_WINDOWS_TO_EXISTING_RECEIPT_CONTRACT_ONLY','checks':3,'fabricated_values_only':True,'real_cross_host_secret_transfer':False,'actual_credential_reads':0,'vault_entries_enumerated':0,'network_requests':0,'account_calls':0,'credentials_output':0,'balance_values_output':0,'account_ids_output':0,'real_orders':0}
with (p/'normalizer-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
