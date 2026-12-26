"""Mature NautilusTrader rc11 read-only real Binance tape event replay.
No orders, no execution claims, no raw row output. Prior fixture instrument used only as data adapter.
"""
import argparse,csv,decimal,hashlib,io,json,time,zipfile,resource
from pathlib import Path
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel, DefaultFillModel
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Price,Quantity,TradeTick,TradeId,AggressorSide
from nautilus_trader.trading import Strategy
from nautilus_trader.testkit.providers import TestInstrumentProvider
from nautilus_trader import __version__ as version
D=decimal.Decimal
PIN="0737ae1f13ec7f33177e711df06cc43cc64406c2a18929053aa29f248c33ea95"
def canonical(n,p,q,side,t):
 return f"{n}|{p:.2f}|{q:.6f}|{side}|{t}\n".encode()
def run():
 start_total=time.perf_counter()
 P=Path(__file__).resolve().parent
 sources=[(P.parent/"df-fr-binance-official-private/BTCUSDT-aggTrades-2026-12-20.zip",PIN,946860,"2026-12-20"),(P/"BTCUSDT-aggTrades-2026-12-21.zip","ccece3e31c1f1956438a4917e522a4882d9bd74e4531ac641f66d35b49df4fcc",53140,"2026-12-21")]
 limit=1000000
 ins=TestInstrumentProvider.btcusdt_binance();iid=ins.id;venue=Venue("BINANCE");btc=Currency.from_str("BTC");usdt=Currency.from_str("USDT")
 assert ins.price_precision==2 and ins.size_precision==6
 source_hash=hashlib.sha256();ticks=[];first=None;last=None;prev_id=None;gaps=0;source_counts=[]
 for path,pin,count,day in sources:
  raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==pin
  bound=int(__import__("datetime").datetime.fromisoformat(day).replace(tzinfo=__import__("datetime").timezone.utc).timestamp())*10**9
  nrows=0
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   with z.open(z.namelist()[0]) as f:
    reader=csv.reader(io.TextIOWrapper(f,encoding="utf8"))
    for row in reader:
     n=row[0];p=D(row[1]);q=D(row[2]);t=int(row[5])*1000;side="SELL" if row[6].lower()=="true" else "BUY"
     assert p.quantize(D(".01"))==p and q.quantize(D(".000001"))==q and bound<=t<bound+86400*10**9
     if last is not None:assert t>=last
     if prev_id is not None:
      assert int(n)>prev_id
      gaps+=int(n)!=prev_id+1
     prev_id=int(n)
     source_hash.update(canonical(n,p,q,side,t));first=t if first is None else first;last=t
     ticks.append(TradeTick(iid,Price.from_str(f"{p:.2f}"),Quantity.from_str(f"{q:.6f}"),AggressorSide.SELL if side=="SELL" else AggressorSide.BUY,TradeId(n),t,t))
     nrows+=1
     if nrows==count:
      if day=="2026-12-20":assert next(reader,None) is None
      break
  assert nrows==count
  source_counts.append({"date":day,"source_sha256":pin,"records":count})
 parse_s=time.perf_counter()-start_total
 assert len(ticks)==limit
 class Observer(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.digest=hashlib.sha256();self.count=0;self.prev=-1;self.regressions=0
  def on_start(self):self.subscribe_trades(iid)
  def on_trade(self,x):
   t=x.ts_event;self.regressions+=t<self.prev;self.prev=t;self.count+=1
   self.digest.update(canonical(str(x.trade_id),x.price.as_decimal(),x.size.as_decimal(),"BUY" if x.aggressor_side==AggressorSide.BUY else "SELL",t))
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L1_MBP,starting_balances=[Money(1000,usdt),Money(0,btc)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(0)),fill_model=DefaultFillModel(prob_fill_on_limit=0.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False)
  e.add_instrument(ins);e.add_data(ticks);o=Observer();e.add_strategy(o);t0=time.perf_counter();e.run()
  elapsed=time.perf_counter()-t0
  a=o.cache.account_for_venue(venue)
  balances_unchanged=(a.balance_total(usdt).as_decimal()==D(1000) and a.balance_total(btc).as_decimal()==D(0))
  assert o.count==limit and o.regressions==0 and o.digest.hexdigest()==source_hash.hexdigest() and balances_unchanged
  return {"status":"L1_REAL_MILLION_NATIVE_TAPE_OBSERVER","sources":source_counts,"input_id_gap_steps":gaps,"source_parse_seconds":parse_s,"engine_version":version,"records":o.count,"input_digest":source_hash.hexdigest(),"native_callback_digest":o.digest.hexdigest(),"first_ns":first,"last_ns":last,"timestamp_regressions":o.regressions,"engine_wall_seconds":elapsed,"end_to_end_seconds":time.perf_counter()-start_total,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"balances_unchanged":balances_unchanged,"actual_orders":0,"raw_rows_public":0,"scope":"read-only event callback using previously verified fixture instrument encoding; no historical instrument-rule validation, market execution, trading or performance acceptance"}
 finally:e.dispose()
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
