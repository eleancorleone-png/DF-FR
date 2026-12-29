import sys,json,hashlib,importlib.util,importlib.metadata as md,os,ssl
from pathlib import Path
R=Path(__file__).parent;H=R.parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ck(sha(R/'native-smoke.py')=='517a71f3f2130177cde06de1843496e772d344cddc3e196de08c8b90b4926417')
a=json.loads((H/'wheelhouse-technical.json').read_bytes())
for q in a['packages']:
 if q['selected_for_native_import']:
  ck(sha(H/'wheelhouse'/q['wheel'])==q['sha256'] and md.version(q['name'])==q['version'])
ck(sys.version.split()[0]=='3.14.11' and sys.flags.isolated==sys.flags.no_site==1)
s=importlib.util.spec_from_file_location('native_smoke',R/'native-smoke.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
ck(sha(R/'receipts.py')=='74720b56530f5cc483801026634c9ca91488813a2c6a7b179f0152ec890a6efa')
q=m.MockProvider()
# Strictly fabricated provider and adapter only, no real vault/transport.
for code in (302,429,451):
 r=m.synthetic_request('/api/v3/account',q,code);ck(r=={'status':'HOLD_REMOTE_STATUS','mock_requests':1})
for path in ('/api/v3/account/','/api/v3/account#x','/api/v3/time?x=1'):
 old=q.calls
 try:m.synthetic_request(path,q)
 except ValueError:ck(q.calls==old)
 else:ck(False)
try:m.credential_contract(lambda *args:None)
except ValueError:ck(True)
else:ck(False)
r=m.synthetic_request('/api/v3/time',q);ck(r['status']=='PASS_MOCK_RESPONSE')
r=m.synthetic_request('/api/v3/account',q);ck(m.receipts.account_receipt(r['body'],r['transport'])[1]['credential_trade_permission']=='UNKNOWN')
out=dict(status='PASS_NATIVE_WINDOWS_MOCK_READ_PREFLIGHT_ONLY',checks=n,actual_credential_reads=0,actual_network_requests=0,actual_signatures=0,actual_tls_connection=False,account_calls=0,real_orders=0,actual_signed_read='NOT_RUN')
(R/'independent-native-smoke-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
