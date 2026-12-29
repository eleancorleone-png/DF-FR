"""All inputs synthetic; official field names only, no calls."""
import os,copy,json,sys,hashlib
from pathlib import Path
from fractions import Fraction as F
import receipts as R
os.umask(0o077);N=0
def ck(v):
 global N
 assert v;N+=1
def bad(fn):
 try:fn()
 except Exception:return True
 return False
def transport(method,path,scope=R.READ_SCOPE):
 return {'scheme':'https','host':R.HOST,'method':method,'path':path,'http_status':200,'redirect_count':0,'tls_verified':True,'scope':scope}
tr=transport('GET','/api/v3/account')
account={'uid':1,'accountType':'SPOT','permissions':['SPOT'],'canTrade':True,'canDeposit':True,'canWithdraw':True,'updateTime':1000,'balances':[{'asset':'DEMOBASE','free':'0','locked':'0'},{'asset':'DEMOQUOTE','free':'100.00000000','locked':'0'},{'asset':'DEMOFEE','free':'1','locked':'0'}]}
pre,t=R.account_receipt(account,tr)
ck(t['credential_trade_permission']=='UNKNOWN' and t['balance_values_output']==t['account_ids_output']==0 and not t['order_authorized_by_this_receipt'])
ck(pre['balances']['DEMOQUOTE']['free']=='100.00000000' and pre['uid']==1)
ck(R.time_receipt({'serverTime':1000},transport('GET','/api/v3/time'))[1]['time_values_output']==0)
ck(bad(lambda:R.account_receipt(account,tr,expected_uid=2)))
for field,value in [('host','api.binance.com'),('host','demo-api.binance.com.evil'),('redirect_count',1),('tls_verified',False),('http_status',302),('path','/sapi/v1/account'),('scope',R.ORDER_SCOPE),('scheme','http')]:
 ck(bad(lambda:R.account_receipt(account,{**tr,field:value})))
for field,value in [('accountType','MARGIN'),('uid',None),('permissions',[]),('canTrade',1),('balances',account['balances']+[account['balances'][0]])]:
 ck(bad(lambda:R.account_receipt({**account,field:value},tr)))
a=copy.deepcopy(account);a['balances'][0]['free']=0.1;ck(bad(lambda:R.account_receipt(a,tr)))
# Account canTrade false still read-only safe, does not claim trade permission.
a={**account,'canTrade':False};ck(R.account_receipt(a,tr)[0]['account_flags']['canTrade'] is False)
# Spot base-quantity fixed order only, wholly artificial.
intent={'symbol':'DEMOBASEDEMOQUOTE','clientOrderId':'synthetic-client','side':'BUY','quantity':'0.003'}
o={'symbol':intent['symbol'],'clientOrderId':intent['clientOrderId'],'side':'BUY','orderId':3,'status':'FILLED','executedQty':'0.003','cummulativeQuoteQty':'3.002','origQty':'0.003','time':1000,'updateTime':1002}
oq=transport('GET','/api/v3/order',R.ORDER_SCOPE);mt=transport('GET','/api/v3/myTrades',R.ORDER_SCOPE);po=transport('POST','/api/v3/order',R.ORDER_SCOPE)
order=R.order_query(o,oq,intent)
ck(order['terminal'])
ck(R.order_test({},transport('POST','/api/v3/order/test',R.ORDER_SCOPE))['fills']==0)
ck(bad(lambda:R.order_query(o,transport('GET','/api/v3/order'),intent)))
ck(bad(lambda:R.order_query({**o,'executedQty':'0.002'},oq,intent)))
base={'symbol':intent['symbol'],'orderId':3,'isBuyer':True,'time':1001}
x={**base,'id':1,'price':'1000','qty':'0.001','quoteQty':'1','commission':'0.000013','commissionAsset':'DEMOBASE'}
y={**base,'id':2,'price':'1001','qty':'0.002','quoteQty':'2.002','commission':'0.00000007','commissionAsset':'DEMOFEE'}
trades=R.trades_receipt([x,y,x],mt,order,complete_query_proven=True)
ck(len(R.bound_rows(trades,order))==2)
ck(bad(lambda:R.trades_receipt([x,y],mt,order)))
ck(bad(lambda:R.trades_receipt([x,{**x,'commission':'0.000014'},y],mt,order,complete_query_proven=True)))
ck(bad(lambda:R.trades_receipt([x,{**y,'orderId':99}],mt,order,complete_query_proven=True)))
ck(bad(lambda:R.trades_receipt([x],mt,order,complete_query_proven=True)))
ack=R.placement_response({k:o[k] for k in ('symbol','clientOrderId','orderId')},po,intent)
ck(ack['effect']=='NONE_PENDING_AUTHORITATIVE_QUERY' and R.compare_full(ack,trades,order)=='ACK_NO_FILL_CLAIM')
full=R.placement_response({**o,'fills':[{**{k:x[k] for k in ('price','qty','commission','commissionAsset')},'tradeId':1}]},po,intent)
ck(R.compare_full(full,trades,order)=='PLACEMENT_FILLS_MATCH_QUERY_SUBSET')
full['placement_fills'][0]['commission']='0.000014';ck(bad(lambda:R.compare_full(full,trades,order)))
post=copy.deepcopy(account);post['balances'][0]['free']='0.002987';post['balances'][1]['free']='96.998';post['balances'][2]['free']='0.99999993'
after,_=R.account_receipt(post,tr,expected_uid=1)
value=R.reconcile(pre,after,order,trades,'DEMOBASE','DEMOQUOTE')
ck(value['asset_effects']=={'DEMOBASE':F('0.002987'),'DEMOQUOTE':-F('3.002'),'DEMOFEE':-F('0.00000007')})
z=copy.deepcopy(after);z['balances']['DEMOFEE']['free']='1';ck(bad(lambda:R.reconcile(pre,z,order,trades,'DEMOBASE','DEMOQUOTE')))
z=copy.deepcopy(after);z['uid']=2;ck(bad(lambda:R.reconcile(pre,z,order,trades,'DEMOBASE','DEMOQUOTE')))
ck(bad(lambda:R.reconcile(pre,after,{**order,'terminal':False},trades,'DEMOBASE','DEMOQUOTE')))
for s in ('UNKNOWN','STOPPED','REJECTED','ACKNOWLEDGED','TERMINAL','CONFLICT'):
 ck(R.request_disposition(s)=='READ_RECONCILE_ONLY_NO_POST')
# Exact C5 event admission reused only on synthetic fixture receipts: no live scope.
src=Path(__file__).resolve().parent.parent/'df-fr-usdm-linear-c5-fixture-20261229-private'
ck(hashlib.sha256((src/'df_fr_c/mock_contract.py').read_bytes()).hexdigest()=='7dc0c286717269d087608aff2980124660f60c8a88107f7035311969fdeab2f3')
sys.path.insert(0,str(src))
from df_fr_c import mock_contract as C
a={'id':'SYNTHETIC-DEMO-TRADE-1','trade':x}
r={'scope':C.EFFECT_LEDGER_SCOPE,'event_id':a['id'],'status':'SYNTHETIC_SPOT_FIXTURE_ONLY','external_dispatches':0,'real_orders':0,'real_funds':False}
row=C.event_row(1,a,r,C.EFFECT_LEDGER_APP)
ck(C.audit_prefix([row],[row])==1 and C.event_disposition(row,1,1,a,r,C.EFFECT_LEDGER_APP)=='REPLAY_NO_NEW_EFFECT')
ck(bad(lambda:C.event_disposition(row,1,1,{**a,'trade':y},r,C.EFFECT_LEDGER_APP)))
root=Path(__file__).resolve().parent;out={'status':'PASS_SPOT_DEMO_READ_RECEIPT_AND_SYNTHETIC_ORDER_CONTRACT','checks':N,'official_host_allowlist':True,'actual_requests':0,'account_connections':0,'credentials_read':0,'demo_orders':0,'real_orders':0,'real_funds':False,'economic_values_output':0,'account_ids_output':0,'market_values_output':0,'actual_account_qualification':'HOLD_NOT_READ','formal_qualification':'NOT_EVALUATED'}
with (root/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
