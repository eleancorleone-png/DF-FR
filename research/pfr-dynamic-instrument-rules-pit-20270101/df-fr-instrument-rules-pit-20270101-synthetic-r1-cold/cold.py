import sys,hashlib,json,copy
from pathlib import Path
base=Path('/home/northstarlab/df-fr-instrument-rules-pit-20270101-synthetic-r1')
for n,h in [('rules.py','ed1cac4c804539704b121d43e45ddae2081eb0da9aba6f50e8043db61cdecfc4'),('controls.py','4642cec850e90d5b67829dbeff0834be7e9605c14c5258addf01d52d83a05a8e')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
R=C.R;n=0
def ck(b):
 global n
 assert b;n+=1
def reject(fn):
 try:fn()
 except (ValueError,TypeError,KeyError,AttributeError):ck(True)
 else:raise AssertionError('expected hold')
def run(*a,**kw):return C.run(*a,**kw)
# Independent tier exact threshold, no use of future known cut.
z=run([C.vi],C.pi,C.mi,target_qty='9',equity='1')
ck(z['modeled_initial_quote_equivalent']=='45')
reject(lambda:run([C.vi],C.pi,C.mi,target_qty='10',equity='1'))
z=run([C.vi],C.pi,C.mi,target_qty='10',equity='1.001')
ck(z['modeled_initial_quote_equivalent']=='100')
ck(z['modeled_fee_quote_equivalent']=='1/10')
ck(z['actual_feasibility']=='HOLD_NO_ACCOUNT_RULES_OR_AUTHORITY')
ck(run([C.v,C.v2],C.pol,C.mf)['version_id']==C.v.version_id)
ck(run([C.v,C.future],C.pol,C.mf)['version_id']==C.v.version_id)
reject(lambda:run([C.v],C.pol,C.mf,cut=R.MARK_AGE+151))
# Defect: same event domain stale mark is accepted with recent local witness.
# Event label one day later; no rule expiry. No cross-clock arithmetic used.
stale=run([C.v],C.pol,C.mf,event_ms=C.t+86400000)
ck(stale['status']=='PAPER_RULE_FEASIBILITY_ONLY')
# Defect: arbitrary delivery identity ("TEST") admitted despite explicit date.
bad=R.okx({**C.linear,'instType':'FUTURES','instId':'FIX-USDT-TEST','expTime':str(C.t+100000)})
vd=R.seal(bad,1,None,'boot','clock',110,120)
ck(R.asof([vd],vd.instrument,'boot','clock',200,C.t)[1]['symbol']=='FIX-USDT-TEST')
report={'status':'HOLD_SYNTHETIC_MARK_EVENT_FRESHNESS_AND_DATED_ID','author_checks':56,'independent_checks':n,'counterexamples':['STALE_MARK_EVENT_LABEL_LOCAL_WITNESS_FRESH','ARBITRARY_DATED_FUTURE_SYMBOL_SUFFIX'],'actual_requests':0,'actual_source_reads':0,'account_calls':0,'economic_values_output':0,'real_orders':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
