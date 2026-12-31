import os, pathlib, json, shutil, tempfile, hashlib, sys, time
from unittest.mock import patch
os.umask(0o077)
H=pathlib.Path.home(); src=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r2'
R=H/'df-fr-pfr-spot-preheat-r2-independent-private'
R.mkdir(mode=0o700,exist_ok=False)
for f in ('combined.py','readiness.py','stage_gate.py'):
 shutil.copy2(src/f,R/f)
sys.path.insert(0,str(R))
import combined as c, readiness as ready,stage_gate as gate
ck=[]
def check(label, x):
 assert x,label
 ck.append(label)
def write(path,obj):
 path.write_text(json.dumps(obj));path.chmod(0o600)
def denied(f):
 try:f()
 except Exception:return True
 return False
prior=R/'predecessor';prior.mkdir(mode=0o700)
c.LONG_PRIOR=prior;c.LONG_CODE=prior/'combined.py';c.LONG_CODE.write_text('# synthetic independent predecessor source\n');c.LONG_CODE_PIN=c.sha(c.LONG_CODE)
pre={'symbols':[f'COLDPRE{i}USDT' for i in range(30)],'source_code_pins':{'synthetic':'TEST'}}
write(prior/'batch-prelock.private.json',pre)
term={'status':'PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY','selected':30,'actual_lane_receipt_count':30,'closed_unique':90,'durable_witnesses':90,'attempts':1,'handshake_101':1,'local_held_lanes':0,'real_orders':0,'raw_market_values_output':0,'economic_values_output':0,'data_hashes_output':0}
write(prior/'run-technical.json',term)
auth={'scope':'PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800','code_sha256':c.LONG_CODE_PIN,'source_code_pins':pre['source_code_pins'],'selected_count':30,'prelock_private_sha':c.sha(prior/'batch-prelock.private.json')}
write(prior/'run-authorized.json',auth)
marker={'connections_reserved':1,'retries':0,'scope':'PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800'}
write(prior/'run-attempt.json',marker)
old=c.long_predecessor()[1]
check('shape-valid predecessor accepted without terminal lane journals', not any(prior.glob('lane-*')))
term['closed_unique']=9999;term['durable_witnesses']=9999;write(prior/'run-technical.json',term)
new=c.long_predecessor()[1]
check('different shape-valid predecessor terminal accepted and hash changes',new!=old)
term['closed_unique']=9998;write(prior/'run-technical.json',term)
check('mismatched predecessor count denied',denied(c.long_predecessor))
term['closed_unique']=9999;write(prior/'run-technical.json',term)
marker['retries']=1;write(prior/'run-attempt.json',marker)
check('prior retry denied',denied(c.long_predecessor))
marker['retries']=0;write(prior/'run-attempt.json',marker)
c.R=R;ready.R=R
meta=b'{"synthetic":true}'
(R/'metadata.private.json').write_bytes(meta);(R/'metadata.private.json').chmod(0o600)
def config_seed(n):
 cfg={'schema':'LOCAL_BATCH_PRELOCK_V1','source_code_pins':c.source_pins(),'author_code_sha256':c.sha(R/'combined.py'),'symbols':[f'COLDCAND{i}USDT' for i in range(n)],'eligible_metadata':n,'private_catalog_sha':hashlib.sha256(meta).hexdigest()}
 write(R/'batch-prelock.private.json',cfg)
 write(R/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
 write(R/'directory-attempt.json',{'requests_reserved':1,'scope':c.DIRECTORY_SCOPE})
 write(R/'directory-technical.json',{'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':n,'selected':n,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0})
 return cfg
c.remaining=lambda _: (c.DURATION+c.EPOCH_MARGIN)*10**9
cfg=config_seed(2)
check('actual direct directory proof accepts only 2 selected',c.directory_proof(cfg)==meta)
cfg=config_seed(30)
check('exact 30 control passes',c.directory_proof(cfg)==meta)
c.remaining=lambda _: 2
check('readiness directory proof accepts 2 ns lease',c.directory_proof(cfg,1)==meta)
check('actual new-run minimum runway rejects short lease',denied(lambda:c.directory_proof(cfg)))
# Runtime receive cutoff does stop if stop flag, zero lease, or deadline.
c.STOP=True
check('explicit stop prevents receive',denied(lambda:c.receive_cutoff(100,1,1000)))
c.STOP=False
check('zero lease prevents receive',denied(lambda:c.receive_cutoff(0,1,1000)))
check('elapsed deadline prevents receive',denied(lambda:c.receive_cutoff(100,1000,1000)))
check('receive bounded by lease',c.receive_cutoff(2000000000,1,10000000000)==2)
out={'status':'HOLD_PREFLIGHT_SCOPE_AND_PREDECESSOR_EXACTNESS','checks':len(ck),'names':ck,'network_requests':0,'market_reads':0,'service_changes':0,'actual_predecessor_terminal_reads':0}
write(R/'cold-technical.json',out);print(json.dumps(out,sort_keys=True))
