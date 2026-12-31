import os,sys,json,hashlib,shutil
from pathlib import Path
from unittest.mock import patch
import combined as c
os.umask(0o077)
R=Path(__file__).parent
src=c.LONG_CODE
assert c.sha(src)==c.LONG_CODE_PIN
for p,h in c.PIN.items():assert c.sha(p)==h
p,t,s,j,b,m=c.modules()
n=0
def ck(x):
 global n
 assert x
 n+=1
def deny(fn):
 try:fn()
 except Exception:return True
 return False
c.R=R;c.LONG_PRIOR=R/'prior';c.LONG_PRIOR.mkdir(mode=0o700)
c.PREVIOUS_APPROVAL=R/'approval.json';c.PREVIOUS_COLD=R/'cold.json'
pdir=c.LONG_PRIOR
term=pdir/'run-technical.json';pre=pdir/'batch-prelock.private.json';auth=pdir/'run-authorized.json';attempt=pdir/'run-attempt.json'
z=dict(status='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY',selected=30,actual_lane_receipt_count=30,closed_unique=900,durable_witnesses=900,attempts=1,handshake_101=1,local_held_lanes=0,real_orders=0,raw_market_values_output=0,economic_values_output=0,data_hashes_output=0)
c.save(term,z)
c.save(pre,dict(symbols=['SYNTH'+str(i)+'USDT' for i in range(30)],source_code_pins={}))
c.save(auth,dict(scope='PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800',code_sha256=c.LONG_CODE_PIN,source_code_pins={},selected_count=30,prelock_private_sha=c.sha(pre)))
c.save(attempt,dict(connections_reserved=1,retries=0,scope='PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800'))
c.save(c.PREVIOUS_COLD,dict(schema='PFR_PREDECESSOR_COLD_READBACK_V1',status='PASS_INDEPENDENT_PREDECESSOR_READBACK',predecessor_code_sha256=c.LONG_CODE_PIN,terminal_sha256=c.sha(term),selected=30,actual_lanes=30,closed_unique=900,durable_witnesses=900,active_sessions=0,released_writer_locks=30,released_source_fences=30,independent_checks=150,real_orders=0,economic_values_output=0))
c.save(c.PREVIOUS_APPROVAL,dict(schema='PFR_PREDECESSOR_ROOT_APPROVAL_V1',scope=c.RUN_SCOPE,predecessor_code_sha256=c.LONG_CODE_PIN,predecessor_terminal_sha256=c.sha(term),predecessor_prelock_private_sha256=c.sha(pre),predecessor_auth_private_sha256=c.sha(auth),independent_receipt_path=str(c.PREVIOUS_COLD),independent_receipt_sha256=c.sha(c.PREVIOUS_COLD),selected=30,durable_witnesses=900,independent_status='PASS_INDEPENDENT_PREDECESSOR_READBACK'))
ck(len(c.long_predecessor()[0])==30)
def mutate(f,k,v):
 raw=f.read_bytes();d=json.loads(raw);d[k]=v;f.write_text(json.dumps(d))
 ck(deny(c.long_predecessor));f.write_bytes(raw)
for f,k,v in [(term,'closed_unique',9999),(term,'closed_unique',True),(term,'raw_market_values_output',1),(term,'selected',29),(attempt,'retries',1),(attempt,'connections_reserved',True),(c.PREVIOUS_COLD,'released_writer_locks',29),(c.PREVIOUS_COLD,'released_source_fences',29),(c.PREVIOUS_COLD,'active_sessions',1),(c.PREVIOUS_COLD,'independent_checks',0),(c.PREVIOUS_APPROVAL,'predecessor_terminal_sha256','0'*64),(c.PREVIOUS_APPROVAL,'predecessor_auth_private_sha256','0'*64),(c.PREVIOUS_APPROVAL,'predecessor_prelock_private_sha256','0'*64),(c.PREVIOUS_APPROVAL,'scope','OTHER'),(c.PREVIOUS_APPROVAL,'independent_receipt_path','OTHER')]:mutate(f,k,v)
for f in (term,pre,auth,attempt,c.PREVIOUS_COLD,c.PREVIOUS_APPROVAL):
 tmp=f.with_suffix('.tmp');f.rename(tmp);ck(deny(c.long_predecessor));tmp.rename(f)
def row(i):
 base='SYN'+str(i);return dict(symbol=base+'USDT',baseAsset=base,quoteAsset='USDT',status='TRADING',isSpotTradingAllowed=True,filters=[dict(filterType='PRICE_FILTER',tickSize='0.1'),dict(filterType='LOT_SIZE',stepSize='0.01',minQty='0.01',maxQty='100'),dict(filterType='MIN_NOTIONAL',minNotional='1')])
ck(deny(lambda:c.choose(dict(symbols=[row(i) for i in range(29)]),s,p,set())))
ck(len(c.choose(dict(symbols=[row(i) for i in range(30)]),s,p,set())[0])==30)
cfg={'boot':'SYN','received_mono':100,'received_wall':200}
ck(c.lease_remaining(cfg,'SYN',100+c.AGE-600*10**9,200)==600*10**9)
ck(c.lease_remaining(cfg,'SYN',100,200+c.AGE-600*10**9+1)==600*10**9-1)
ck(deny(lambda:c.lease_remaining(cfg,'BAD',100,200)))
print(json.dumps(dict(status='PASS_INDEPENDENT_SYNTHETIC_CONTROLS',checks=n)))
