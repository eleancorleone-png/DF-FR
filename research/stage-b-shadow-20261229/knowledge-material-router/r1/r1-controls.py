import route as R,json,copy
from pathlib import Path
N=0
def ck(v):
 global N;assert v;N+=1
def fail(f,reason=None):
 try:f()
 except (TypeError,ValueError) as e:ck(reason is None or str(e)==reason)
 else:raise AssertionError('UNEXPECTED_ACCEPT')
p=R.synthetic_proposer()
old=json.loads((Path.home()/'df-fr-knowledge-material-router-20261229-private/proposals.json').read_bytes())
def c(period,warm,inputs,domain='SPOT_STYLE_LONG_CASH_REFERENCE_ONLY'):
 return {'period':period,'domain':domain,'inputs':inputs,'warmup_complete_count':warm,'purpose':'SYNTHETIC_CONTEXT_PROPOSAL_ONLY'}
minute=c(60,6,['CLOSED_OPEN_CLOSE','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS']);daily=c(86400,60,['CLOSED_OHLC','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'])
a=p(minute,12);b=p(daily,8);small=p(daily,2)
ck(a==old['minute']);ck(b==old['daily']);ck(small==old['small_daily'])
fail(lambda:p(minute,12,rows=[{'period':60}]))
fail(lambda:p(minute,12,knowledge=[{'status':'FORGED'}]))
fail(lambda:p({**minute,'purpose':'REAL_SOURCE'},12),'CONTEXT')
# A caller mutating returned data must not mutate captured identity/knowledge.
a['selected'][0]['period']=86400;a['knowledge'][0]['use']='FORGED';ck(p(minute,12)==old['minute'])
ck(len(p({**daily,'warmup_complete_count':23},20)['selected'])==6)
ck(not p({**daily,'inputs':[]},20)['selected'])
ck(not p({**daily,'domain':'USDM_PERPETUAL'},20)['selected'])
out={'status':'PASS_R1_INTERNAL_MATERIAL_AND_KNOWLEDGE_BINDING','checks':N,'prior_proposals_exact':True,'public_caller_rows_knowledge_input':False,'synthetic_context_only':True,'actual_market_rows':0,'new_get':0,'economic_scoring':False,'real_orders':0}
with open('technical-r1.json','x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
