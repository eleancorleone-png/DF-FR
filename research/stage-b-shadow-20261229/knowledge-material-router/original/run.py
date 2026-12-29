import route as R,json
from pathlib import Path
cat=R.load();rows=R.material(cat);knowledge=R.verify_knowledge(cat)
N=0
def check(v):
 global N;assert v;N+=1
def c(period,warm,inputs,domain='SPOT_STYLE_LONG_CASH_REFERENCE_ONLY'):
 return {'period':period,'domain':domain,'inputs':inputs,'warmup_complete_count':warm,'purpose':'RESEARCH_PROPOSAL_ONLY'}
minute=c(60,6,['CLOSED_OPEN_CLOSE','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'])
daily=c(86400,60,['CLOSED_OHLC','SAME_SYMBOL','CONTIGUOUS','ARRIVAL_WITNESS'])
a=R.propose(rows,minute,12,knowledge);b=R.propose(rows,daily,8,knowledge)
check(len(rows)==20);check(len(a['selected'])==12 and len(b['selected'])==8)
check({x['source_group'] for x in b['selected']}=={'mature-daily','chan-daily'})
check(a==R.propose(rows,minute,12,knowledge))
small=R.propose(rows,daily,2,knowledge);check(len(small['selected'])==2 and len({x['source_group'] for x in small['selected']})==2)
check(len(R.propose(rows,daily,0,knowledge)['selected'])==0)
check(len(R.propose(rows,{**daily,'warmup_complete_count':23},20,knowledge)['selected'])==6)
check(not R.propose(rows,{**daily,'domain':'USDM_PERPETUAL'},20,knowledge)['selected'])
check(not R.propose(rows,{**daily,'inputs':[]},20,knowledge)['selected'])
check(len(R.propose(rows+[rows[0]],minute,20,knowledge)['selected'])==12)
check(any(x['reason']=='IDENTITY_ALREADY_SUPPLIED' for x in R.propose(rows+[rows[0]],minute,20,knowledge)['held']))
check(len(knowledge)==3 and all(not x['candidate_exclusion'] for x in knowledge))
check(all(not x['task_admission'] and not x['economic_ranking'] for x in (a,b,small)))
with open('proposals.json','x') as f:json.dump({'scope':'SYNTHETIC_CONTEXT_PROPOSAL_ONLY','minute':a,'daily':b,'small_daily':small},f,sort_keys=True)
receipt={'status':'PASS_ACTUAL_MATERIAL_AND_KNOWLEDGE_LOOKUP_CONTEXT_PROPOSALS_ONLY','checks':N,'native_material_count':len(rows),'reviewed_knowledge_lookups':len(knowledge),'minute_proposals':len(a['selected']),'daily_proposals':len(b['selected']),'small_daily_proposals':len(small['selected']),'new_market_requests':0,'actual_market_rows':0,'economic_scoring':False,'real_orders':0,'task_admission':False,'live_consumer_connected':False,'outcome':'NO_NEW_ECONOMIC_EVIDENCE'}
with open('technical.json','x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))
