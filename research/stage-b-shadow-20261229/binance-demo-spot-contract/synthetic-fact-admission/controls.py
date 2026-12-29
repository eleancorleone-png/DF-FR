import os,json,copy
from fractions import Fraction as F
from fixture import *
os.umask(0o077);N=0
def ck(v):
 global N
 assert v;N+=1
def rejected(fn):
 try:fn()
 except Exception:return True
 return False
host='https://synthetic-demo.invalid'
ck(route('GET',host+'/fixture/account')==('GET','/fixture/account'))
ck(route('POST',host+'/fixture/order')==('POST','/fixture/order'))
for h in ('https://api.binance.com','https://fapi.binance.com','https://synthetic-demo.invalid.evil','http://synthetic-demo.invalid','https://synthetic-demo.invalid@api.binance.com','https://api.binance.com@synthetic-demo.invalid','https://synthetic-demo.invalid:443'):
 ck(rejected(lambda:route('GET',h+'/fixture/account')))
ck(rejected(lambda:route('GET',host+'/fixture/account',True)))
ck(rejected(lambda:route('POST',host+'/fixture/account')))
ck(rejected(lambda:route('GET',host+'/fixture/account?x=1')))
ck(mock_sign('POST',host+'/fixture/order',{'qty':'0.003'})!=mock_sign('POST',host+'/fixture/order',{'qty':'0.004'}))
for state in ('STOP_REQUESTED','UNKNOWN_DISPATCH','RECONCILIATION_HOLD','ALREADY_RESERVED'):
 ck(admission(state,'FIXED_NEW_ORDER')=='REFUSED_NEW_ORDER' and admission(state,'READ_RECONCILE')=='READ_ONLY_FIXTURE')
ck(admission('AUTHORIZED_FIXED_FIXTURE','FIXED_NEW_ORDER')=='ONE_FIXTURE_ORDER_INTENT_NO_DISPATCH')
base={'scope':DEMO,'order_id':ORDER,'client_id':CLIENT,'side':'BUY','realized_quote_pnl':'0'}
a={**base,'id':'fixture-fill-1','qty':'0.001','price':'1000','commission':'0.000013','commission_asset':'DEMO_QUOTE'}
b={**base,'id':'fixture-fill-2','qty':'0.002','price':'1001','commission':'0.00000007','commission_asset':'DEMO_FEE_ASSET'}
ex=[C.event_row(i,f,rec(f),APP) for i,f in enumerate((a,b),1)];prior=[]
ck(disposition(prior,ex,a,1)=='NEW_FIXED_MARKER');prior.append(ex[0])
ck(disposition(prior,ex,a,1)=='REPLAY_NO_NEW_EFFECT')
ck(rejected(lambda:disposition(prior,ex,{**a,'commission':'0.000014'},1)))
ck(rejected(lambda:disposition([],ex,b,2)))
ck(disposition(prior,ex,b,2)=='NEW_FIXED_MARKER');prior.append(ex[1])
ck(C.audit_prefix(prior,ex)==2 and disposition(prior,ex,b,2)=='REPLAY_NO_NEW_EFFECT')
p=project({'DEMO_QUOTE':'100','DEMO_FEE_ASSET':'1'},[a,b])
# Independent literal arithmetic, preserving fee precision well beyond PAPER cents.
ck(p['wallet']=={'DEMO_QUOTE':F('99.999987'),'DEMO_FEE_ASSET':F('0.99999993')})
ck(p['position_qty']==F('0.003') and p['filled_notional']==F('3.002'))
ck(p['fees_by_asset']=={'DEMO_QUOTE':F('0.000013'),'DEMO_FEE_ASSET':F('0.00000007')})
obs={'wallet':{'DEMO_QUOTE':'99.999987','DEMO_FEE_ASSET':'0.99999993'},'position_qty':'0.003'}
ck(account_matches(p,obs))
bad=copy.deepcopy(obs);bad['position_qty']='0.002';ck(rejected(lambda:account_matches(p,bad)))
bad=copy.deepcopy(obs);bad['wallet']['DEMO_QUOTE']='100';ck(rejected(lambda:account_matches(p,bad)))
for f in ({**a,'scope':'LIVE'},{**a,'order_id':'other'},{**a,'commission_asset':'UNKNOWN'},{**a,'commission':0.01},{**a,'realized_quote_pnl':None}):ck(rejected(lambda:fill(f)))
ck(C.risk_decision(100,0,True,0,1)=='REFUSED_STOPPED')
out={'status':'PASS_SYNTHETIC_DEMO_SCOPE_AND_EXACT_FACT_ADMISSION_ONLY','checks':N,'account_connections':0,'demo_orders':0,'real_orders':0,'real_funds':False,'credentials_read':0,'network_requests':0,'fixture_fills':2,'c5_reuse':'EXACT_SYNTHETIC_EVENT_DISPOSITION_ONLY','formal_qualification':'NOT_EVALUATED','demo_host_and_account_qualification':'HOLD'}
with (R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
