"""Native rc11 order-book-depth observer for actual Hypeliquid snapshot aggregate levels.
Instruments encode observed precision only; no historical trade-rule assertion, no orders.
"""
import argparse,hashlib,json,time,resource
from pathlib import Path
from decimal import Decimal as D
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Price,Quantity,OrderBookDepth,BookOrder,OrderSide,RecordFlag,CryptoPerpetual,InstrumentId,Symbol
from nautilus_trader.trading import Strategy
PIN="9823ccc1a3eb3172b4205121301eeccdd159078746ad60fbd261aa08dde61e49"
def canonical(ts,bids,asks,pp,qp):
 def fix(x):return [[f"{D(p):.{pp}f}",f"{D(q):.{qp}f}",int(n)] for p,q,n in x]
 return (json.dumps([ts,fix(bids),fix(asks)],separators=(",",":"))+"\n").encode()
def run_asset(asset,data):
 pp=data["encoding_price_decimals"];qp=data["encoding_qty_decimals"]
 venue=Venue("HYPERLIQUID");iid=InstrumentId.from_str(f"{asset}-PERP.HYPERLIQUID");base=Currency.from_str(asset);q=Currency.from_str("USDC")
 first=data["rows"][0]["ts_ns"]
 # Encoding parameters are derived from observed decimal representation; not exchange execution rules.
 ins=CryptoPerpetual(iid,Symbol(asset),base,q,q,False,pp,qp,Price.from_str(f"{D(1).scaleb(-pp):.{pp}f}"),Quantity.from_str(f"{D(1).scaleb(-qp):.{qp}f}"),first,first)
 exp=hashlib.sha256();events=[]
 for i,r in enumerate(data["rows"]):
  t=r["ts_ns"];b=r["bids"];a=r["asks"];assert len(b)==len(a)==20
  exp.update(canonical(t,b,a,pp,qp))
  def typed(rows,side,start):
   return [BookOrder(side,Price.from_str(f"{D(p):.{pp}f}"),Quantity.from_str(f"{D(q):.{qp}f}"),start+j) for j,(p,q,n) in enumerate(rows)]
  events.append(OrderBookDepth(iid,typed(b,OrderSide.BUY,1),typed(a,OrderSide.SELL,21),[x[2] for x in b],[x[2] for x in a],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,t,t))
 class Obs(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.digest=hashlib.sha256();self.count=0;self.level_counts=set();self.prev=0
  def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP,20)
  def on_book_depth(self,x):
   assert x.ts_event>=self.prev;self.prev=x.ts_event
   b=[[t.price.as_decimal(),t.size.as_decimal(),n] for t,n in zip(x.bids,x.bid_counts)]
   a=[[t.price.as_decimal(),t.size.as_decimal(),n] for t,n in zip(x.asks,x.ask_counts)]
   self.level_counts.add((len(b),len(a)));self.count+=1;self.digest.update(canonical(x.ts_event,b,a,pp,qp))
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money(1000,q)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(0)),fill_model=DefaultFillModel(prob_fill_on_limit=0.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False)
  e.add_instrument(ins);e.add_data(events);o=Obs();e.add_strategy(o);t0=time.perf_counter();e.run();dt=time.perf_counter()-t0
  a=o.cache.account_for_venue(venue);balance=a.balance_total(q).as_decimal();assert balance==D(1000)
  assert o.count==1440 and o.digest.hexdigest()==exp.hexdigest() and o.level_counts=={(20,20)}
  return {"asset":asset,"native_callbacks":o.count,"level_counts":sorted(o.level_counts),"expected_digest":exp.hexdigest(),"native_digest":o.digest.hexdigest(),"engine_s":dt,"balance_unchanged":True,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 finally:e.dispose()
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("bridge");a=p.parse_args();b=Path(a.bridge).read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
 r=json.loads(b);out=[run_asset(k,v) for k,v in r["assets"].items()]
 print(json.dumps({"status":"PASS_SCOPED_NATIVE_REAL_BOOK_OBSERVER","bridge_sha256":PIN,"assets":out,"raw_rows_public":0,"real_orders":0,"scope":"actual historical aggregate price-level callbacks with research-only encoding fixtures; no execution rules, fills, liquidity, actual account or market qualification"},indent=2,sort_keys=True))
