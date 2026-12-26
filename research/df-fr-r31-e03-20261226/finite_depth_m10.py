from decimal import Decimal as D
import json
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,QuoteTick,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
from nautilus_trader.testkit.providers import TestInstrumentProvider
T=1728000000*10**9
def case(sign,qs=('0.400',),limit=None,market=False,empty=False,prior_quote=False,market_ioc=False,wallet='10000',depth_sizes=('0.100','0.200')):
 ins=TestInstrumentProvider.btcusdt_perp_binance();iid=ins.id;v=Venue('BINANCE');c=Currency.from_str('USDT');side=OrderSide.BUY if sign>0 else OrderSide.SELL
 class One(Strategy):
  def __init__(self):super().__init__(StrategyConfig());self.fills=[];self.orders=[];self.cancels=[];self.rejects=[];self.denied=[];self.calls=0;self.second_started_after_first_terminal=False
  def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
  def issue(self,qty):
   o=self.order_factory.market(iid,side,Quantity.from_str(qty),time_in_force=TimeInForce.IOC if market_ioc else None,reduce_only=False) if market else self.order_factory.limit(iid,side,Quantity.from_str(qty),Price.from_str(limit or ('1004.0' if sign>0 else '996.0')),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
   self.orders.append(o.client_order_id);self.submit_order(o)
  def on_book_depth(self,b):
   self.calls+=1
   if self.calls==1:self.issue(qs[0])
  def on_order_filled(self,f):
   self.fills.append({'order':str(f.client_order_id),'qty':str(f.last_qty.as_decimal()),'price':str(f.last_px.as_decimal()),'fee':str(f.commission.as_decimal()) if f.commission else None,'liquidity':str(f.liquidity_side)})
   if len(qs)>1 and len(self.orders)==1 and str(self.cache.order(self.orders[0]).status)=='FILLED':
    self.second_started_after_first_terminal=True;self.issue(qs[1])
  def on_order_canceled(self,x):self.cancels.append(str(x.client_order_id))
  def on_order_rejected(self,x):self.rejects.append(str(x.client_order_id))
  def on_order_denied(self,x):self.denied.append(x.reason)
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(D(wallet),c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D('.001')),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
  e.add_instrument(ins)
  def bo(s,p,q,i):return BookOrder(s,Price.from_str(p),Quantity.from_str(q),i)
  bids=[] if empty else [bo(OrderSide.BUY,'999.0',depth_sizes[0],1),bo(OrderSide.BUY,'997.0',depth_sizes[1],2)]
  asks=[] if empty else [bo(OrderSide.SELL,'1001.0',depth_sizes[0],3),bo(OrderSide.SELL,'1003.0',depth_sizes[1],4)]
  depth=OrderBookDepth(iid,bids,asks,[1]*len(bids),[1]*len(asks),RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,1,T,T)
  e.add_data(([QuoteTick(iid,Price.from_str('999.0'),Price.from_str('1001.0'),Quantity.from_str('0.100'),Quantity.from_str('0.100'),T-1,T-1)] if prior_quote else [])+[depth]);a=One();e.add_strategy(a);e.run()
  status=[]
  for oid in a.orders:
   o=e.cache.order(oid);status.append({'id':str(oid),'status':str(o.status),'filled':str(o.filled_qty.as_decimal()),'leaves':str(o.leaves_qty.as_decimal())})
  try:position=str(sum((p.signed_qty for p in e.cache.positions_open()),D(0)))
  except Exception:position=None
  return {'wallet':str(e.cache.account_for_venue(v).balance_total(c).as_decimal()),'fills':a.fills,'orders':status,'cancels':a.cancels,'rejects':a.rejects,'denied':a.denied,'depth_callbacks':a.calls,'position':position,'second_after_first_terminal':a.second_started_after_first_terminal}
 finally:e.dispose()
if __name__ == "__main__":
 specs=[('buy',{'sign':1}),('sell',{'sign':-1}),('repeat',{'sign':1,'qs':('0.200','0.200')}),('narrow',{'sign':1,'limit':'1001.0'}),('no_cross',{'sign':1,'limit':'1000.0'}),('empty',{'sign':1,'empty':True}),('market_no_reference',{'sign':1,'market':True}),('market_default_with_reference',{'sign':1,'market':True,'prior_quote':True}),('market_ioc_with_reference',{'sign':1,'market':True,'prior_quote':True,'market_ioc':True}),('market_sell_no_reference',{'sign':-1,'market':True}),('market_sell_default_with_reference',{'sign':-1,'market':True,'prior_quote':True}),('market_sell_ioc_with_reference',{'sign':-1,'market':True,'prior_quote':True,'market_ioc':True})]
 actual={}
 for name,kw in specs:
  try:
   r=case(**kw);sign=D(kw['sign']);f=r['fills'];qty=sum((D(x['qty']) for x in f),D(0));notional=sum((D(x['qty'])*D(x['price']) for x in f),D(0));fee=sum((D(x['fee']) for x in f),D(0));spread=qty;depth=sum((D(x['qty'])*(D(x['price'])-(D(1000)+sign))*sign for x in f),D(0))
   r.update(filled_qty_total=str(qty),notional=str(notional),fee_total=str(fee),spread_cost=str(spread),depth_cost=str(depth));actual[name]=r
  except Exception as ex:actual[name]={'error_type':type(ex).__name__,'error':str(ex)[:300]}
 print(json.dumps({'scope':'SYNTHETIC_L2_ONLY','cases':actual},sort_keys=True))
