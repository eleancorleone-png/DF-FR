"""Fixed independent literal results, no native import or order generator."""
from decimal import Decimal as D
# (side, requested BTC, filled BTC, owner), final cash/base, gross, costs, net
# common initial account=100000 quote +4 base, initial mark1000, final1010.
CASES={
 ('full','SLEEVE'):([('SELL',1,1,'A'),('BUY',1,1,'B')],'99997.9',4,'40','2.1','37.9'),
 ('full','NET'):([], '100000',4,'40','0','40'),
 ('partial','SLEEVE'):([('SELL',3,2,'A'),('BUY',3,2,'B')],'99995.8',4,'40','4.2','35.8'),
 ('partial','NET'):([], '100000',4,'40','0','40'),
 ('disagreement','SLEEVE'):([('SELL',3,2,'A'),('BUY',4,2,'B')],'99995.8',4,'40','4.2','35.8'),
 ('disagreement','NET'):([('BUY',1,1,'POOL')],'98998.94995',5,'50','1.05005','48.94995'),
 ('r0','SLEEVE'):([('BUY',1,1,'B')],'98998.94995',5,'50','1.05005','48.94995'),
 ('r0','NET'):([('BUY',1,1,'POOL')],'98998.94995',5,'50','1.05005','48.94995'),
 ('representative','STATIC'):([], '100000',4,'40','0','40'),
 ('representative','CASH_TARGET'):([('SELL',4,2,'POOL')],'101997.9001',2,'20','2.0999','17.9001')
}
def require(v,msg):
 if not v: raise ValueError(msg)
def verify(case,actual):
 expected,cash,base,gross,cost,net=CASES[case]
 require(actual['before']==['100000','4'],'INITIAL_BALANCE')
 orders=actual['orders'];fills=actual['fills'];cancel=actual['cancels']
 require(len(orders)==len(expected) and not actual['errors'] and actual['open']==0,'ORDER_COVERAGE')
 ids=[x['id'] for x in orders];require(len(set(ids))==len(ids),'DUPLICATE_ORDER')
 expected_fills=[];expected_cancel=[];running=D(4);c=D(100000);fee=spread=D(0);risk=[str(running)]
 for o,(side,want,q,owner) in zip(orders,expected):
  px=D('1000.05' if side=='BUY' else '999.95')
  require((o['side'],D(o['requested']),D(o['filled']),D(o['leaves']),o['owner'],D(o['price']))==(side,want,q,want-q,owner,px),'ORDER_LITERAL')
  require(o['status']==('FILLED' if want==q else 'CANCELED'),'ORDER_TERMINAL')
  expected_fills.append(o['id'])
  if want!=q:expected_cancel.append(o['id'])
  f=[f for f in fills if f['id']==o['id']]
  require(len(f)==1,'FILL_COVERAGE')
  f=f[0];v=D(q)*px;commission=v*D('.001')
  require(f['ns']==actual['decision_ns'] and f['side']==side and D(f['qty'])==q and D(f['price'])==px and f['commission_ccy']=='USDT' and D(f['commission'])==commission and f['liquidity']=='TAKER','FILL_LITERAL')
  running+=D(q)*(1 if side=='BUY' else -1);c+=(-v if side=='BUY' else v)-commission;fee+=commission;spread+=D(q)*D('.05');risk.append(str(running))
  require(0<=running<=5 and c>=0,'TRANSIENT_RISK')
 require([f['id'] for f in fills]==expected_fills and cancel==expected_cancel,'FILL_SEQUENCE')
 require(list(map(D,actual['after']))==[D(cash),D(base)] and c==D(cash) and running==D(base),'FINAL_BALANCE')
 require(D(base)*10==D(gross) and fee+spread==D(cost) and D(cash)+D(base)*1010-104000==D(net) and D(gross)-D(cost)==D(net),'LITERAL_PNL')
 return {'gross':gross,'fee':str(fee),'spread':str(spread),'cost':cost,'net':net,'final_inventory':base,'fill_order_inventory':risk,'max_transient_inventory':str(max(map(D,risk))),'pool_equity':str(D(cash)+D(base)*1010),'unfilled_external':sum(w-q for _,w,q,_ in expected),'scope':'ONE_ARTIFICIAL_ACCOUNT_CONFIRMED_EVENTS_ONLY'}
