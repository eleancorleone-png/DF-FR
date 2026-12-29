import sys,json,copy,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import route as A
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
c=A.load();rows=A.material(c);p=json.loads((R/'proposals.json').read_bytes())
ck(len(rows)==20 and len({x['candidate_id'] for x in rows})==20)
ck(all(y in {x['candidate_id'] for x in rows} for r in rows for y in r['parent_ids']))
ctx=dict(period=86400,domain='SPOT_STYLE_LONG_CASH_REFERENCE_ONLY',inputs=['CLOSED_OHLC','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'],warmup_complete_count=23,purpose='RESEARCH_PROPOSAL_ONLY')
k=p['daily']['knowledge']
proposal=A.propose(rows,ctx,1,k)
ck(len(proposal['selected'])==1 and any(x['reason']=='RESEARCH_BUDGET_DEFERRED_NOT_REJECTED' for x in proposal['held']))
ck(all(x['source_group']=='mature-daily' for x in proposal['selected']) and not proposal['task_admission'])
bad=copy.deepcopy(c);bad['sources'][0]['period']=86400
try:A.material(bad)
except ValueError as e:ck(str(e)=='CATALOG_MISMATCH')
else:ck(False)
r=next(x for x in rows if x['source_group']=='typed-minute')
badrow={**r,'period':86400,'warmup':0,'inputs':[]}
z=A.propose([badrow],ctx,1,k)
ck(z['selected']==[badrow] and not z['task_admission'])
unknown={'id':'UNVERIFIED','candidate_exclusion':True}
z=A.propose(rows,ctx,1,[unknown])
ck(z['selected']==proposal['selected'] and z['knowledge']==[unknown])
out=dict(status='PASS_TRUSTED_FIXED_ROUTER_ONLY',checks=n,caller_rows_unverified_counterexample=True,caller_knowledge_unverified_counterexample=True,live_consumer_connected=False,market_requests=0,economic_scoring=False)
(R/'independent-router-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
