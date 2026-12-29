import supply as S,json
from pathlib import Path
N=0
def check(x):
 global N;assert x;N+=1
def failed(fn,reason):
 try:fn()
 except ValueError as e:check(str(e)==reason)
 else:raise AssertionError(reason)
m=S.read_manifest()
ctx={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
cs=S.candidates(m,ctx);check(len(cs)==2);check(cs[1]['parent_id']==cs[0]['candidate_id']);check(cs==S.candidates(m,ctx));check(all(c['qualification']=='NOT_EVALUATED' for c in cs))
for changes in ({'timeframe_seconds':60},{'market_domain':'USDM_PERPETUAL'},{'same_symbol_source':False},{'contiguous_warmup_proved':False},{'purpose':'LIVE_REFERENCE'}):
 failed(lambda:S.candidates(m,{**ctx,**changes}),'RESEARCH_CONTEXT_HOLD')
# Fixed artificial direction/inside/strict pivot patterns. No market data or economic scoring.
ranges=[(10,20),(12,25),(14,22),(8,15),(9,11),(13,18),(15,30),(17,25),(9,14),(12,19)]
rows=[[lo,hi,lo,hi] for lo,hi in ranges*4]
cand,sig,ev=S.targets(m,ctx,rows)
check(cand==cs);check(set(sig)=={c['candidate_id'] for c in cs})
check(any(e['kind']=='RIGHT_BAR_SEALED' for e in ev))
check(any(a!=b for a,b in zip(*sig.values())))
for n in range(23,len(rows)+1):
 _,x,e=S.targets(m,ctx,rows[:n])
 check(all(x[k]==v[:n] for k,v in sig.items()))
 check(e==[z for z in ev if z['at']<=n])
check(all(e['at']>e['center'][1] for e in ev if e['kind']=='RIGHT_BAR_SEALED'))
failed(lambda:S.targets(m,ctx,rows[:22]),'SYNTHETIC_INPUT_ONLY')
failed(lambda:S.targets(m,ctx,rows[:-1]+[[1,2,3,4]]),'BAR_DOMAIN')
out={'schema':'df-fr/research-prototype-material/v1','manifest_sha256':S.sha(S.R/'material.json'),'entries':cs,'actual_live_service_consumption':'NOT_CONNECTED','source':'EXISTING_FKD_SCOPED_CHAN_DAILY_CODE','qualification':'NOT_EVALUATED','lineage':m['lineage'],'real_orders':0}
with (S.R/'candidate-material.json').open('x') as f:json.dump(out,f,sort_keys=True)
receipt={'status':'PASS_SOURCE_DRIVEN_CANDIDATE_SUPPLY_AND_SYNTHETIC_TARGETS_ONLY','checks':N,'candidate_count':len(cs),'actual_signal_source_invoked':True,'native_identity_digest':True,'new_market_requests':0,'actual_market_rows':0,'economic_scoring_runs':0,'real_orders':0,'new_worker_family':False,'live_consumption':'HOLD_DAILY_STATE_NOT_CONNECTED'}
with (S.R/'technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))
