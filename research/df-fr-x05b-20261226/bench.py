"""Synthetic no-order callback-load test; not catalog or real-market performance acceptance."""
import sys,json,hashlib,time,resource,os
from importlib.metadata import version
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from decimal import Decimal as D
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Bar,BarType,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,RecordFlag
from nautilus_trader.trading import Strategy
from nautilus_trader.testkit.providers import TestInstrumentProvider
mode,n,chunk=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
assert mode in ('whole','stream') and n in (10000,50000) and chunk==500
assert version('nautilus-trader')=='2.0.0rc11'
ins=TestInstrumentProvider.btcusdt_binance();iid=ins.id;v=Venue('BINANCE');usdt=Currency.from_str('USDT');btc=Currency.from_str('BTC')
bt=BarType.from_str(str(iid)+'-1-MINUTE-LAST-EXTERNAL')
e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L2_MBP,starting_balances=[Money(5000,usdt),Money(0,btc)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(".001")),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False,liquidity_consumption=True)
e.add_instrument(ins)
start_ns=1735689600000000000
dt=60000000000
def generate(lo,hi):
 for i in range(lo,hi):
  t=start_ns+(i+1)*dt; price=1000+i%100
  p=Price.from_str(f'{price}.00');q=Quantity.from_str('1.000000')
  yield Bar(bt,p,p,p,p,q,t,t)
  yield OrderBookDepth(iid,[BookOrder(OrderSide.BUY,Price.from_str(f'{price-1}.95'),q,1)],[BookOrder(OrderSide.SELL,Price.from_str(f'{price}.05'),q,2)],[1],[1],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,t+1000000,t+1000000)
class Seat(Strategy):
 def __init__(self):
  super().__init__(StrategyConfig());self.h=hashlib.sha256();self.n=0;self.b=0;self.d=0
 def on_start(self):self.subscribe_bars(bt);self.subscribe_book_depth(iid,BookType.L2_MBP)
 def on_bar(self,x):
  i=self.b; t=start_ns+(i+1)*dt
  assert self.n==2*i and x.ts_event==t and int(x.close.as_decimal())==1000+i%100
  self.h.update(f'B:{t}:{1000+i%100}\n'.encode());self.b+=1;self.n+=1
 def on_book_depth(self,x):
  i=self.d;t=start_ns+(i+1)*dt+1000000
  assert self.n==2*i+1 and x.ts_event==t and len(x.bids)==len(x.asks)==1
  assert x.bids[0].price.as_decimal()*100==100*(1000+i%100)-5 and x.asks[0].price.as_decimal()*100==100*(1000+i%100)+5
  self.h.update(f'D:{t}:{1000+i%100}\n'.encode());self.d+=1;self.n+=1
def rss():
 v=next(l for l in open('/proc/self/status') if l.startswith('VmRSS:'))
 return int(v.split()[1])
a=Seat(); e.add_strategy(a)
samples=[];t0=time.perf_counter();initial=rss()
try:
 if mode=='whole':
  data=list(generate(0,n));samples.append([0,rss()]);e.add_data(data);del data;e.run();samples.append([n,rss()])
 else:
  for i in range(0,n,chunk):
   batch=list(generate(i,min(n,i+chunk)));e.add_data(batch);del batch;e.run(streaming=True);e.clear_data()
   samples.append([min(n,i+chunk),rss()])
  e.end()
 assert a.n==2*n and a.b==a.d==n and e.cache.orders_open_count()==0
 account=a.cache.account_for_venue(v);assert account.balance_total(usdt).as_decimal()==5000 and account.balance_total(btc).as_decimal()==0
 print(json.dumps({'mode':mode,'minute_pairs':n,'events':a.n,'sha256':a.h.hexdigest(),'elapsed_seconds':time.perf_counter()-t0,'initial_rss_kib':initial,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'rss_samples':samples,'orders':0,'cash':5000,'base':0,'source':'generated_synthetic','version':version('nautilus-trader')},sort_keys=True))
finally:e.dispose()
