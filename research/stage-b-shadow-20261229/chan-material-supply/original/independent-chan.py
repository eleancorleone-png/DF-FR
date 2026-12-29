import sys,json,hashlib,random,copy
from pathlib import Path
sys.dont_write_bytecode=True
import supply as S
from df_fr_runtime.contract import digest
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
m=S.read_manifest();ctx={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
mat=json.loads((R/'candidate-material.json').read_bytes());cs=S.candidates(m,ctx)
ck(cs==mat['entries'] and cs[0]['parent_id'] is None and cs[1]['parent_id']==cs[0]['candidate_id'])
ck(all(digest({k:v for k,v in c.items() if k!='candidate_id'})==c['candidate_id'] for c in cs))
ck(S.sha(S.P/'daily.py')==m['source']['daily_sha256'] and S.sha(S.P/'trial.py')==m['source']['trial_sha256'])
lic=(S.P/'upstream/LICENSE').read_bytes()
ck(hashlib.sha1(b'blob '+str(len(lic)).encode()+b'\x00'+lic).hexdigest()==m['source']['upstream_LICENSE_blob'])
rng=random.Random(643)
rows=[]
for i in range(36):
 lo=rng.randint(10,35);hi=lo+rng.randint(1,12);rows.append([lo,hi,lo,hi])
cs,signals,events=S.targets(m,ctx,rows)
base=0;raw=[]
for i,r in enumerate(rows):
 if i>=2:
  a,b,c=rows[i-2:i+1];top=b[1]>max(a[1],c[1]);bot=b[2]<min(a[2],c[2])
  if top!=bot:base=int(bot)
 raw.append(base)
ck(signals[cs[0]['candidate_id']]==raw)
for k in (23,29,35):
 _,ss,ee=S.targets(m,ctx,rows[:k])
 ck(all(ss[id]==v[:k] for id,v in signals.items()))
 ck(ee==[x for x in events if x['at']<=k])
ck(all(e['at']>e['center'][1] for e in events if e['kind']=='RIGHT_BAR_SEALED'))
# Material API currently caller-supplied m, not authenticated from disk; scope remains trusted isolated invocation.
alter=copy.deepcopy(m);alter['context']['target_fraction']='1/8';mismatch=S.candidates(alter,ctx)
ck(mismatch[0]['manifest_sha256']==cs[0]['manifest_sha256'] and mismatch[0]['candidate_id']!=cs[0]['candidate_id'])
out=dict(status='PASS_TRUSTED_FIXED_MANIFEST_SYNTHETIC_ONLY',checks=n,live_consumption='HOLD',manifest_caller_input='REQUIRES_FIXED_DISK_BIND_BEFORE_GENERAL_CONSUMPTION',market_requests=0,actual_market_rows=0,economic_scoring_runs=0)
(R/'independent-chan-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
