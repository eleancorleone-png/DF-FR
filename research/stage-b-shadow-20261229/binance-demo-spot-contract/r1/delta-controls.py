"""R1 focused synthetic regression, preserve original result and source."""
import os,json,importlib.util,dataclasses
from pathlib import Path
import receipts as R
os.umask(0o077);N=0
def ck(v):
 global N
 assert v;N+=1
def bad(fn):
 try:fn()
 except Exception:return True
 return False
root=Path(__file__).resolve().parent;old=root.parent/'df-fr-demo-spot-read-contract-20261229-private'
spec=importlib.util.spec_from_file_location('old_spot_demo_contract',old/'receipts.py');V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V)
def t(method,path,scope=R.ORDER_SCOPE):
 return {'scheme':'https','host':R.HOST,'method':method,'path':path,'http_status':200,'redirect_count':0,'tls_verified':True,'scope':scope}
intent={'symbol':'DEMOBASEDEMOQUOTE','clientOrderId':'synthetic-client','side':'BUY','quantity':'0.003'}
q={'symbol':intent['symbol'],'clientOrderId':intent['clientOrderId'],'side':'BUY','orderId':3,'status':'FILLED','executedQty':'0.003','cummulativeQuoteQty':'3.002','origQty':'0.003','time':1000,'updateTime':1002}
oq=t('GET','/api/v3/order');mt=t('GET','/api/v3/myTrades')
order=R.order_query(q,oq,intent);old_order=V.order_query(q,oq,intent)
old_new=V.order_query({**q,'status':'NEW'},oq,intent)
ck(old_new['status']=='NEW' and old_new['executedQty']=='3/1000')
ck(bad(lambda:R.order_query({**q,'status':'NEW'},oq,intent)))
base={'symbol':intent['symbol'],'orderId':3,'isBuyer':True,'time':1001}
x={**base,'id':1,'price':'1000','qty':'0.001','quoteQty':'1','commission':'0.000013','commissionAsset':'DEMOBASE'}
y={**base,'id':2,'price':'1001','qty':'0.002','quoteQty':'2.002','commission':'0.00000007','commissionAsset':'DEMOFEE'}
trades=R.trades_receipt([x,y],mt,order,complete_query_proven=True)
before={'scope':R.READ_SCOPE,'uid':1,'account_type':'SPOT','balances':{'DEMOBASE':{'free':'0','locked':'0'},'DEMOQUOTE':{'free':'100','locked':'0'},'DEMOFEE':{'free':'1','locked':'0'}}}
after={'scope':R.READ_SCOPE,'uid':1,'account_type':'SPOT','balances':{'DEMOBASE':{'free':'0.002987','locked':'0'},'DEMOQUOTE':{'free':'96.998','locked':'0'},'DEMOFEE':{'free':'0.99999993','locked':'0'}}}
for wrong in ({**x,'symbol':'WRONGDEMOQUOTE'},{**x,'orderId':999}):
 ck(V.reconcile(before,after,old_order,[wrong,y],'DEMOBASE','DEMOQUOTE')['status']=='EXACT_SYNTHETIC_SPOT_ACCOUNT_TOTALS_RECONCILED')
 ck(bad(lambda:R.reconcile(before,after,order,[wrong,y],'DEMOBASE','DEMOQUOTE')))
 forged=dataclasses.replace(trades,rows=(json.dumps(wrong),trades.rows[1]))
 ck(bad(lambda:R.reconcile(before,after,order,forged,'DEMOBASE','DEMOQUOTE')))
ck(bad(lambda:R.reconcile(before,after,{**order,'orderId':999},trades,'DEMOBASE','DEMOQUOTE')))
for status,qty,quote in [('PARTIALLY_FILLED','0','0'),('PARTIALLY_FILLED','0.003','3.002'),('FILLED','0.001','1'),('REJECTED','0.001','1'),('CANCELED','0.003','3.002')]:
 ck(bad(lambda:R.order_query({**q,'status':status,'executedQty':qty,'cummulativeQuoteQty':quote},oq,intent)))
ck(R.order_query({**q,'status':'NEW','executedQty':'0','cummulativeQuoteQty':'0'},oq,intent)['status']=='NEW')
ck(R.order_query({**q,'status':'PARTIALLY_FILLED','executedQty':'0.001','cummulativeQuoteQty':'1'},oq,intent)['status']=='PARTIALLY_FILLED')
ck(bad(lambda:R.order_query({k:v for k,v in q.items() if k!='time'},oq,intent)))
ck(bad(lambda:R.order_query({**q,'updateTime':999},oq,intent)))
ck(bad(lambda:R.trades_receipt([{**x,'time':999},y],mt,order,complete_query_proven=True)))
ck(bad(lambda:R.trades_receipt([x,{**y,'time':1003}],mt,order,complete_query_proven=True)))
ck(bad(lambda:R.trades_receipt([x,y],mt,order)))
result=R.reconcile(before,after,order,trades,'DEMOBASE','DEMOQUOTE')
ck(result['actual_exclusive_activity']==result['actual_query_completeness']==result['actual_time_causality']=='HOLD_UNPROVEN')
ck(result['attribution']=='SYNTHETIC_ISOLATED_ASSUMPTION_ONLY')
out={'status':'PASS_SPOT_DEMO_R1_BOUND_TRADE_AND_ORDER_STATE_REGRESSION','checks':N,'old_false_reconciliation_reproduced':True,'old_new_full_quantity_reproduced':True,'actual_query_completeness':'HOLD_UNPROVEN','actual_exclusive_activity':'HOLD_UNPROVEN','actual_time_causality':'HOLD_UNPROVEN','actual_requests':0,'credentials_read':0,'demo_orders':0,'real_orders':0,'market_values_output':0}
with (root/'delta-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
