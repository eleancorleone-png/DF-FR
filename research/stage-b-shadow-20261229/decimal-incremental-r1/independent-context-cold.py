import json,copy
from decimal import localcontext,ROUND_DOWN,ROUND_UP,Inexact,Rounded
from pathlib import Path
import consumer_decimal as c
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def events(op,cl,n=9):
 return [{'session_id':'COLD-R1','record_index':i+1,'received_mono_ns':100+i,'open_ms':120000+i*60000,'event_ms':180000+i*60000,'open':op,'close':cl if i%2==0 else op} for i in range(n)]
def run(rows,mode):
 with localcontext() as ctx:
  if mode:
   ctx.prec=9 if mode==1 else 17;ctx.Emin=0;ctx.Emax=10;ctx.rounding=ROUND_DOWN if mode==1 else ROUND_UP;ctx.traps[Inexact]=True;ctx.traps[Rounded]=True
  s=None;results=[]
  for x in rows:
   r=c.advance(s,x);s=r['state'];results.append(r)
  return results
try:
 for mode in (0,1,2):
  try:run(events('1e-200','2e-200'),mode)
  except ValueError as e:ck(str(e)=='PILOT_PRICE_DOMAIN')
  else:raise AssertionError
 for pair in [('1e-64','2e-64'),('1.0000000000000000000000000000000000000000000000000','1.0000000000000000000000000000000000000000000000001'),('1','1000000')]:
  rows=events(*pair);a=run(rows,0)
  for mode in (1,2):ck(run(rows,mode)==a)
  ck(a[-1]['state']['schema']=='df-fr/incremental-arrival-reference-decimal-state/v2-context-r1')
  ck(a[-1]['receipt']['schema']=='df-fr/incremental-arrival-reference-decimal-receipt/v2-context-r1')
  ck(a[-1]['state']['reference_intervals']==2 and len(a[-1]['state']['window'])==6)
 for price in ['0','NaN','Infinity','1e65','1e-65','1.000e-129']:
  try:c.price(price)
  except (ValueError,ArithmeticError):ck(True)
  else:raise AssertionError
 state=run(events('1','1.01',8),0)[-1]['state'];e=events('1','1.01',9)[-1];old=copy.deepcopy(state);old['schema']='df-fr/incremental-arrival-reference-decimal-state/v2'
 try:c.advance(old,e)
 except ValueError as ex:ck(str(ex)=='STATE')
 else:raise AssertionError
 out={'status':'PASS_INDEPENDENT_DECIMAL_CONTEXT_R1','checks':checks,'old_counterexample_rejected':True,'valid_boundary_context_invariant':True,'market_requests':0,'real_orders':0,'economic_values_output':0}
 with Path('independent-context-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_CONTEXT_R1','checks':checks,'market_requests':0}));raise SystemExit(1)

