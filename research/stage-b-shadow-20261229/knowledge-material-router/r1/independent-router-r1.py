import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import route as A
R=Path(__file__).parent;O=R.parent/'df-fr-knowledge-material-router-20261229-private';n=0
def ck(x):
 global n
 assert x
 n+=1
ck(A.sha(R/'route.py')=='10fb444f460a4c3ef9a51509257c2942c7bf0c327a7773ec047ca486995ec052')
ck((R/'catalog.json').read_bytes()==(O/'catalog.json').read_bytes())
p=A.synthetic_proposer();old=json.loads((O/'proposals.json').read_bytes())
d=dict(period=86400,domain='SPOT_STYLE_LONG_CASH_REFERENCE_ONLY',inputs=['CLOSED_OHLC','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'],warmup_complete_count=60,purpose='SYNTHETIC_CONTEXT_PROPOSAL_ONLY')
m={**d,'period':60,'inputs':['CLOSED_OPEN_CLOSE','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'],'warmup_complete_count':6}
ck(p(m,12)==old['minute'] and p(d,8)==old['daily'] and p(d,2)==old['small_daily'])
for k,v in [('rows',[{'candidate_id':'FORGED'}]),('knowledge',[{'candidate_exclusion':True}])]:
 try:p(d,2,**{k:v})
 except TypeError:ck(True)
 else:ck(False)
try:p({**d,'purpose':'LIVE_SOURCE'},2)
except ValueError:ck(True)
else:ck(False)
a=p(d,2);a['selected'][0]['candidate_id']='FORGED';a['knowledge'][0]['candidate_exclusion']=True;a['selected'][1]['inputs'].clear()
ck(p(d,2)==old['small_daily'])
out=dict(status='PASS_INDEPENDENT_R1_FACTORY_DELTA',checks=n,old_proposal_results_equal=True,live_consumer_connected=False,market_requests=0,economic_scoring=False)
(R/'independent-router-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
