import sys,json,copy,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import receipts as R
P=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def reject(f):
 try:f()
 except ValueError:return True
 return False
def tr(method,path,scope=R.READ_SCOPE):return dict(scheme='https',host=R.HOST,method=method,path=path,http_status=200,redirect_count=0,tls_verified=True,scope=scope)
body=dict(uid=1,accountType='SPOT',permissions=['SPOT'],canTrade=False,canDeposit=False,canWithdraw=False,updateTime=10,balances=[dict(asset='AAA',free='0',locked='0'),dict(asset='BBB',free='10',locked='0')])
a,_=R.account_receipt(body,tr('GET','/api/v3/account'));b=copy.deepcopy(body);b['balances'][0]['free']='1';b['balances'][1]['free']='8';z,_=R.account_receipt(b,tr('GET','/api/v3/account'))
intent=dict(symbol='AAABBB',clientOrderId='SYNTH',side='BUY',quantity='1')
q=dict(symbol='AAABBB',clientOrderId='SYNTH',side='BUY',orderId=7,status='FILLED',executedQty='1',cummulativeQuoteQty='2',origQty='1',time=10,updateTime=12)
t=tr('GET','/api/v3/order',R.ORDER_SCOPE);mt=tr('GET','/api/v3/myTrades',R.ORDER_SCOPE)
o=R.order_query(q,t,intent)
good=dict(symbol='AAABBB',orderId=7,id=7,price='2',qty='1',quoteQty='2',commission='0',commissionAsset='AAA',isBuyer=True,time=11)
bad={**good,'symbol':'WRONG','orderId':999}
ck(reject(lambda:R.reconcile(a,z,o,[bad],'AAA','BBB')))
forged=R.ValidatedSyntheticTrades(R.order_binding(o),(json.dumps(bad),),'SYNTHETIC_DECLARED_COMPLETE_ONLY')
ck(reject(lambda:R.reconcile(a,z,o,forged,'AAA','BBB')))
ck(reject(lambda:R.order_query({**q,'status':'NEW'},t,intent)))
ck(reject(lambda:R.trades_receipt([{**good,'time':13}],mt,o,complete_query_proven=True)))
ck(reject(lambda:R.trades_receipt([good],mt,o,complete_query_proven=False)))
valid=R.trades_receipt([good],mt,o,complete_query_proven=True)
r=R.reconcile(a,z,o,valid,'AAA','BBB')
ck(r['actual_exclusive_activity']==r['actual_query_completeness']==r['actual_time_causality']=='HOLD_UNPROVEN' and r['attribution']=='SYNTHETIC_ISOLATED_ASSUMPTION_ONLY')
ck(reject(lambda:R.reconcile(a,z,{**o,'clientOrderId':'OTHER'},valid,'AAA','BBB')))
out=dict(status='PASS_INDEPENDENT_BOUND_TRADE_DELTA_SYNTHETIC_ONLY',checks=n,actual_exclusive_activity='HOLD_UNPROVEN',actual_query_completeness='HOLD_UNPROVEN',actual_time_causality='HOLD_UNPROVEN',actual_requests=0,credentials_read=0,demo_orders=0,real_orders=0)
(P/'independent-contract-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
