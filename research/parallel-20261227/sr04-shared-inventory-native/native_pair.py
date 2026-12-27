"""One fixed offline SR04 netting mechanism diagnostic. No live interfaces."""
import json,sys
from decimal import Decimal as D
from importlib.metadata import version
from literal_oracle import CASES,verify,require
TARGET={'full':(-1,1),'partial':(-3,3),'disagreement':(-3,4),'r0':(0,1)}
START=1735862400000
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def requests(case):
 scene,arm=case
 if arm=='STATIC':return []
 if arm=='CASH_TARGET':return [('POOL',-4)]
 a,b=TARGET[scene]
 if arm=='NET':return [] if a+b==0 else [('POOL',a+b)]
 return sorted([(name,q) for name,q in [('A',a),('B',b)] if q],key=lambda x:x[1]>0)
def run_case(case):
 from nautilus_trader.backtest import BacktestEngine
 from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
 from nautilus_trader.common import LogLevel
 from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
 from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Bar,BarType,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
 from nautilus_trader.trading import Strategy
 from nautilus_trader.testkit.providers import TestInstrumentProvider
 ins=TestInstrumentProvider.btcusdt_binance();iid=ins.id;venue=Venue('BINANCE');btc=Currency.from_str('BTC');usdt=Currency.from_str('USDT')
 require(ins.min_notional.as_decimal()==10 and ins.size_increment.as_decimal()==D('.000001') and ins.price_increment.as_decimal()==D('.01'),'FIXTURE_RULE')
 bt=BarType.from_str(str(iid)+'-1-MINUTE-LAST-EXTERNAL')
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 def price(x):return Price.from_str(format(D(x),'.2f'))
 def qty(x):return Quantity.from_str(format(D(x),'.6f'))
 def norm(v):return format(v.normalize(),'f')
 class Seat(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.bars=[];self.books=[];self.orders=[];self.fills=[];self.cancels=[];self.errors=[];self.before=None;self.after=None;self.decision_ns=None
  def balance(self):
   a=self.cache.account_for_venue(venue);cash=a.balance_total(usdt).as_decimal();base=a.balance_total(btc).as_decimal()
   require(a.balance_free(usdt).as_decimal()==cash and a.balance_free(btc).as_decimal()==base and self.cache.orders_open_count()==0,'OPEN_OR_RESERVED')
   return [norm(cash),norm(base)]
  def on_start(self):self.subscribe_bars(bt);self.subscribe_book_depth(iid,BookType.L2_MBP)
  def on_bar(self,b):
   t=b.ts_event;require(t==b.ts_init==self.clock.timestamp_ns() and str(b.bar_type)==str(bt),'BAR_EVENT')
   i=len(self.bars);require(i<2 and t==(START+(i+1)*60000)*1000000 and b.close.as_decimal()==(1000,1010)[i],'BAR_BINDING')
   self.bars.append([t,norm(b.close.as_decimal())])
  def on_book_depth(self,b):
   i=len(self.books);require(i<2 and len(self.bars)==i+1,'BOOK_ORDER')
   ns=b.ts_event;mark=D(self.bars[i][1]);require(ns==b.ts_init==self.clock.timestamp_ns()==self.bars[i][0]+1000000 and b.instrument_id==iid,'BOOK_TIME')
   require(len(b.bids)==len(b.asks)==1 and b.bids[0].price.as_decimal()==mark-D('.05') and b.asks[0].price.as_decimal()==mark+D('.05') and b.bids[0].size.as_decimal()==b.asks[0].size.as_decimal()==2,'DEPTH')
   self.books.append([ns,str(mark),'2','2'])
   if i:self.after=self.balance();return
   self.before=self.balance();self.decision_ns=ns;require(self.before==['100000','4'],'ACTUAL_START_INVENTORY')
   req=requests(case)
   # Conservative reserve: all sells covered by existing base and all buys by
   # initial cash, without relying on unsettled proceeds. Maximum target=5.
   require(sum(-q for _,q in req if q<0)<=4 and sum(D(q)*D('1000.05')*D('1.001') for _,q in req if q>0)<=100000,'RESERVE')
   for owner,q in req:
    side=OrderSide.BUY if q>0 else OrderSide.SELL;px=b.asks[0].price if q>0 else b.bids[0].price
    o=self.order_factory.limit(iid,side,qty(abs(q)),px,time_in_force=TimeInForce.IOC,post_only=False)
    self.orders.append((o.client_order_id,owner));self.submit_order(o)
  def on_order_filled(self,f):
   commission,ccy=str(f.commission).split()
   self.fills.append({'id':str(f.client_order_id),'side':str(f.order_side),'qty':str(f.last_qty.as_decimal()),'price':str(f.last_px.as_decimal()),'commission':commission,'commission_ccy':ccy,'ns':f.ts_event,'liquidity':str(f.liquidity_side)})
  def on_order_canceled(self,f):self.cancels.append(str(f.client_order_id))
  def on_order_denied(self,f):self.errors.append(str(f.reason))
  def on_order_rejected(self,f):self.errors.append(str(f.reason))
 try:
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L2_MBP,starting_balances=[Money(100000,usdt),Money(4,btc)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D('.001')),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False,liquidity_consumption=True)
  e.add_instrument(ins);data=[]
  for i,c in enumerate((1000,1010)):
   t=(START+(i+1)*60000)*1000000;tt=t+1000000
   data.append(Bar(bt,price(c),price(c+1),price(c-1),price(c),qty(10),t,t))
   data.append(OrderBookDepth(iid,[BookOrder(OrderSide.BUY,price(D(c)-D('.05')),qty(2),1)],[BookOrder(OrderSide.SELL,price(D(c)+D('.05')),qty(2),2)],[1],[1],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,tt,tt))
  e.add_data(data);s=Seat();e.add_strategy(s);e.run()
  actual={'bars':s.bars,'books':s.books,'before':s.before,'after':s.after,'decision_ns':s.decision_ns,'orders':[],'fills':s.fills,'cancels':s.cancels,'errors':s.errors,'open':e.cache.orders_open_count(),'final_balance':s.balance()}
  for oid,owner in s.orders:
   o=e.cache.order(oid);actual['orders'].append({'id':str(oid),'owner':owner,'side':str(o.side),'price':str(o.price.as_decimal()),'requested':str(o.quantity.as_decimal()),'filled':str(o.filled_qty.as_decimal()),'leaves':str(o.leaves_qty.as_decimal()),'status':str(o.status)})
  require(len(s.bars)==len(s.books)==2 and actual['after']==actual['final_balance'],'FINAL_MARK_COVERAGE')
  try:metrics=verify(case,actual)
  except Exception as exc:return {'status':'HOLD','case':case,'reason':type(exc).__name__+':'+str(exc)[:180],'actual':actual}
  scene,arm=case;target=4+sum(TARGET[scene]) if scene in TARGET else 4 if arm=='STATIC' else 0
  return {'status':'PASS_SCOPED','case':case,'initial_sleeve_intent':[3,1],'target_delta':TARGET.get(scene),'pool_target':target,'pool_target_residual':target-metrics['final_inventory'],'external_sleeve_attribution':'ORDER_OWNER_ONLY_NO_INTERNAL_TRANSFER' if arm=='SLEEVE' else 'NOT_ATTRIBUTED_NO_VIRTUAL_FILL','actual':actual,'metrics':metrics}
 finally:e.dispose()
def main():
 require(len(sys.argv)==1,'NO_OPTIONS');require(version('nautilus-trader')=='2.0.0rc11','ENGINE_PIN')
 allrows=[]
 for case in CASES:
  try:r=run_case(case)
  except Exception as exc:r={'status':'HOLD','case':case,'reason':type(exc).__name__+':'+str(exc)[:180]}
  print(canonical(r),flush=True);allrows.append(r)
  if r['status']!='PASS_SCOPED':return 2
 for scene in TARGET:
  a,b=[next(r for r in allrows if r['case']==(scene,arm)) for arm in ('SLEEVE','NET')]
  x,y=a['metrics'],b['metrics'];same=(x['final_inventory']==y['final_inventory'] and a['actual']['books']==b['actual']['books'])
  delta={k:str(D(y[k])-D(x[k])) for k in ('gross','cost','net')}
  print(canonical({'status':'PAIR','scene':scene,'same_mark_inventory':same,'net_minus_sleeve':delta,'scope':'COST_ONLY_AT_COMMON_MARKS_NOT_INTRAEVENT_RISK' if same else 'GROSS_AND_COST_SEPARATE','transient_inventory':[x['fill_order_inventory'],y['fill_order_inventory']],'real_orders':0}),flush=True)
 print(canonical({'status':'COMPLETE_SCOPED_SYNTHETIC','case_count':len(allrows),'real_orders':0,'real_market_requests':0,'formal_qualification':False,'native_version':version('nautilus-trader')}),flush=True)
 return 0
if __name__=='__main__':raise SystemExit(main())
