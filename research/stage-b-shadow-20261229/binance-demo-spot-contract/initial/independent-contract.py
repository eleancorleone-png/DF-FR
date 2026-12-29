import json,copy,hashlib
from pathlib import Path
import receipts as R
P=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def tr(method,path,scope=R.READ_SCOPE):return dict(scheme='https',host=R.HOST,method=method,path=path,http_status=200,redirect_count=0,tls_verified=True,scope=scope)
def reject(f):
 try:f()
 except ValueError:return True
 return False
body=dict(uid=1,accountType='SPOT',permissions=['SPOT'],canTrade=False,canDeposit=False,canWithdraw=False,updateTime=10,balances=[dict(asset='AAA',free='0',locked='0'),dict(asset='BBB',free='10',locked='0')])
a,t=R.account_receipt(body,tr('GET','/api/v3/account'));ck(t['credential_trade_permission']=='UNKNOWN' and t['order_authorized_by_this_receipt'] is False)
ck(reject(lambda:R.account_receipt(body,{**tr('GET','/api/v3/account'),'redirect_count':False})))
ck(reject(lambda:R.account_receipt(body,{**tr('GET','/api/v3/account'),'host':'testnet.binance.vision'})))
ck(reject(lambda:R.account_receipt(body,tr('GET','/api/v3/account'),expected_uid=2)))
b=copy.deepcopy(body);b['balances'][0]['free']='1';b['balances'][1]['free']='8';z,_=R.account_receipt(b,tr('GET','/api/v3/account'))
intent=dict(symbol='AAABBB',clientOrderId='SYNTH',side='BUY',quantity='1')
q=dict(symbol='AAABBB',clientOrderId='SYNTH',side='BUY',orderId=7,status='FILLED',executedQty='1',cummulativeQuoteQty='2',origQty='1')
o=R.order_query(q,tr('GET','/api/v3/order',R.ORDER_SCOPE),intent)
bad=dict(symbol='WRONG',orderId=999,id=7,price='2',qty='1',quoteQty='2',commission='0',commissionAsset='AAA',isBuyer=True,time=10)
ck(reject(lambda:R.trades_receipt([bad],tr('GET','/api/v3/myTrades',R.ORDER_SCOPE),o,complete_query_proven=True)))
# Direct lower-level reconcile caller can provide unverified order/trades state, despite same synthetic arithmetic.
ck(R.reconcile(a,z,o,[bad],'AAA','BBB')['status']=='EXACT_SYNTHETIC_SPOT_ACCOUNT_TOTALS_RECONCILED')
ck(R.order_query({**q,'status':'NEW'},tr('GET','/api/v3/order',R.ORDER_SCOPE),intent)['executedQty']=='1')
out=dict(status='PASS_SYNTHETIC_READ_SHAPE_ORDER_COMPOSITION_HOLD',checks=n,direct_reconcile_unverified_trade_counterexample=True,new_with_full_execution_accepted=True,actual_requests=0,credentials_read=0,actual_account_qualification='HOLD_NOT_READ')
(P/'independent-contract-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
