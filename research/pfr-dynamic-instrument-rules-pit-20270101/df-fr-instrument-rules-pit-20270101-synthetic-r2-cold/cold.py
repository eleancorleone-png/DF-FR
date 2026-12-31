import sys,hashlib,json,ast
from pathlib import Path
from datetime import datetime,timezone
base=Path('/home/northstarlab/df-fr-instrument-rules-pit-20270101-synthetic-r2')
for n,h in [('rules.py','474aa7633edbcf47408d888aa1350b3a5289f0691d8d963095b1d3480d612d02'),('controls.py','b86357db4b21a106aac584a4fcea11b7502bdacdfdc0853bb84f25bf92bcc952')]:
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
ck(R.A.MARK_SCHEDULE_INTERVAL_MS==3000 and R.OKX_MARK_EVENT_MAX_MS==10000 and R.MARK_AGE==15*10**9)
for v,m,pol,mf,gap,eq in [(C.v,C.um,C.pol,C.mf,3000,'100'),(C.vi,C.inv,C.pi,C.mi,10000,'1')]:
 ck(C.run([v],pol,mf,event_ms=C.t+gap,equity=eq)['status']=='PAPER_RULE_FEASIBILITY_ONLY')
 reject(lambda:C.run([v],pol,mf,event_ms=C.t+gap+1,equity=eq))
 reject(lambda:C.run([v],pol,mf,event_ms=C.t+86400000,equity=eq))
 ck(C.run([v],pol,mf,cut=mf['witness']+R.MARK_AGE,equity=eq)['status']=='PAPER_RULE_FEASIBILITY_ONLY')
 reject(lambda:C.run([v],pol,mf,cut=mf['witness']+R.MARK_AGE+1,equity=eq))
 reject(lambda:C.run([v],pol,mf,event_ms=C.t-1,equity=eq))
e=int(datetime(2024,1,1,0,0,tzinfo=timezone.utc).timestamp()*1000)
raw={**C.linear,'instType':'FUTURES','instId':'FIX-USDT-240101','expTime':str(e)}
ck(R.okx(raw)['expiry_ms']==e)
for suffix in ('TEST','231231','240102','SWAP'):
 reject(lambda suffix=suffix:R.okx({**raw,'instId':'FIX-USDT-'+suffix}))
old=ast.parse((base.parent/'df-fr-instrument-rules-pit-20270101-synthetic-r1/rules.py').read_text());new=ast.parse((base/'rules.py').read_text())
def node(tree,name):return next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name)
for f in ('seal','asof','notional','hypothetical_signed_um','unpack'):ck(ast.dump(node(old,f))==ast.dump(node(new,f)))
a=node(old,'feasibility');b=node(new,'feasibility');b.body=[x for x in b.body if 'MARK_EVENT_LABEL_STALE' not in ast.unparse(x) and not ast.unparse(x).startswith('event_gap =')]
ck(ast.dump(a)==ast.dump(b))
ck(C.run([C.vi],C.pi,C.mi,target_qty='9',equity='1')['modeled_initial_quote_equivalent']=='45')
reject(lambda:C.run([C.vi],C.pi,C.mi,target_qty='10',equity='1'))
z=C.run([C.vi],C.pi,C.mi,target_qty='10',equity='1.001')
ck(z['modeled_initial_quote_equivalent']=='100' and z['actual_feasibility']=='HOLD_NO_ACCOUNT_RULES_OR_AUTHORITY')
report={'status':'GO_SYNTHETIC_PIT_FRESHNESS_AND_DATED_ID_ONLY','author_checks':67,'independent_checks':n,'prior_counterexamples_fixed':2,'actual_rules_admitted':False,'actual_requests':0,'actual_source_reads':0,'account_calls':0,'real_orders':0,'economic_values_output':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
