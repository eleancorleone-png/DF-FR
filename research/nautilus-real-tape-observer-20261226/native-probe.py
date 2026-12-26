"""Mature NautilusTrader rc11 read-only real Binance tape event replay.
No orders, no execution claims, no raw row output. Prior fixture instrument used only as data adapter.
"""
import argparse,csv,decimal,hashlib,io,json,time,zipfile,resource,datetime as dt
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
def run(path,limit,ledger):
 raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN;assert 0<limit<=946860
 ins=TestInstrumentProvider.btcusdt_binance();iid=ins.id;venue=Venue("BINANCE");btc=Currency.from_str("BTC");usdt=Currency.from_str("USDT")
 assert ins.price_precision==2 and ins.size_precision==6
 source_hash=hashlib.sha256();ticks=[];first=None;last=None
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  with z.open(z.namelist()[0]) as f:
   for row in csv.reader(io.TextIOWrapper(f,encoding="utf8")):
    n=row[0];p=D(row[1]);q=D(row[2]);t=int(row[5])*1000;side="SELL" if row[6].lower()=="true" else "BUY"
    assert p.quantize(D(".01"))==p and q.quantize(D(".000001"))==q
    source_hash.update(canonical(n,p,q,side,t));first=t if first is None else first;last=t
    ticks.append(TradeTick(iid,Price.from_str(f"{p:.2f}"),Quantity.from_str(f"{q:.6f}"),AggressorSide.SELL if side=="SELL" else AggressorSide.BUY,TradeId(n),t,t))
    if len(ticks)==limit:break
 assert len(ticks)==limit
 class Observer(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.digest=hashlib.sha256();self.count=0;self.prev=-1;self.regressions=0
   base=int(dt.datetime(2026,12,20,tzinfo=dt.timezone.utc).timestamp())*1000000000
   self.probes=sorted((base+h*3600*1000000000+d*1000000000,h,d) for h in range(24) for d in (0,1,5,30))
   self.i=0;self.selected={}
  def on_start(self):self.subscribe_trades(iid)
  def on_trade(self,x):
   t=x.ts_event;self.regressions+=t<self.prev;self.prev=t;self.count+=1
   self.digest.update(canonical(str(x.trade_id),x.price.as_decimal(),x.size.as_decimal(),"BUY" if x.aggressor_side==AggressorSide.BUY else "SELL",t))
   while self.i<len(self.probes) and self.probes[self.i][0]<=t:
    target,h,d=self.probes[self.i];self.selected[h,d]=(target,t,str(x.trade_id),x.price.as_decimal());self.i+=1
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L1_MBP,starting_balances=[Money(1000,usdt),Money(0,btc)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(0)),fill_model=DefaultFillModel(prob_fill_on_limit=0.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False)
  e.add_instrument(ins);e.add_data(ticks);o=Observer();e.add_strategy(o);t0=time.perf_counter();e.run()
  elapsed=time.perf_counter()-t0
  a=o.cache.account_for_venue(venue)
  balances_unchanged=(a.balance_total(usdt).as_decimal()==D(1000) and a.balance_total(btc).as_decimal()==D(0))
  assert o.count==limit and o.regressions==0 and o.digest.hexdigest()==source_hash.hexdigest() and balances_unchanged
  expected=json.loads(Path(ledger).read_text());assert len(expected)==288 and len(o.selected)==96
  posts=0
  for row in expected:
   h=row["hour"];d=row["hypothetical_delay_seconds"];target,t,aid,p=o.selected[h,d]
   assert target==row["earliest_us"]*1000 and t==row["observed_print_us"]*1000 and aid==str(row["agg_trade_id"]) and p==D(row["proxy_price"])
   expected_flow=-D(row["side_sign"])*D(row["qty"])*p-D(row["qty"])*p*D(row["fee_bps_per_side_assumed"])/10000
   assert expected_flow==D(row["cashflow"]);posts+=1
  return {"status":"PASS_SCOPED_NATIVE_TAPE_OBSERVER","source_sha256":PIN,"engine_version":version,"records":o.count,"input_digest":source_hash.hexdigest(),"native_callback_digest":o.digest.hexdigest(),"first_ns":first,"last_ns":last,"timestamp_regressions":o.regressions,"engine_wall_seconds":elapsed,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"balances_unchanged":balances_unchanged,"matching_virtual_probe_points":len(o.selected),"verified_hypothetical_cashflow_rows":posts,"private_ledger_sha256":hashlib.sha256(Path(ledger).read_bytes()).hexdigest(),"actual_orders":0,"raw_rows_public":0,"scope":"native callback fixed hypothetical timing probe and arithmetic matched private independent stream, no actual execution or trading"}
 finally:e.dispose()
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("limit",type=int);a.add_argument("ledger");p=a.parse_args();print(json.dumps(run(p.source,p.limit,p.ledger),indent=2,sort_keys=True))
