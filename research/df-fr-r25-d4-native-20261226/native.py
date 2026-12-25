"""D4-N fixed synthetic observation-only native bridge; no order, strategy or network path."""
import ast, hashlib, json, sys, tempfile
from decimal import Decimal as D
from pathlib import Path
from importlib.metadata import version
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
def need(x,why):
 if not x:raise ValueError(why)
def sha(x):return hashlib.sha256(x).hexdigest()
need(sha((ROOT/'projection.py').read_bytes())=='8adc743906c3eab29a206dcc409e0a04df27272769258431d15214324e2a5a8b','D4_PIN')
need(sha((ROOT/'fr013.json').read_bytes())=='6804669f4caffcedad6a93af422db66fcf26f901b7f62ca3c4212c96e6a75ca0','FR013_RECEIPT_PIN')
source=json.loads((ROOT/'fr013.json').read_bytes())['source']
need(sha(source.encode())=='d70b7a59ceaf7fb57e90ddb46942c45ea861ca0a72c451a3fa0b4efd966deeda','FR013_SOURCE_PIN')
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Bar,BarType,Price,Quantity
from nautilus_trader.trading import Strategy
from nautilus_trader.execution import MakerTakerFeeModel
from nautilus_trader.testkit.providers import TestInstrumentProvider
import projection as P
import store
ns={'need':need,'D':D}
node=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='exact']
need(len(node)==1,'FR013_AST')
exec(compile(ast.Module(node,type_ignores=[]),'fr013-pinned-exact','exec'),ns)
exact=ns['exact']
def run(db,policy):
 r=P.project(db,policy)
 events=r['canonical_events']
 need(version('nautilus-trader')=='2.0.0rc11','ENGINE_PIN')
 ins=TestInstrumentProvider.btcusdt_binance();venue=Venue('BINANCE')
 need(str(ins.id)=='BTCUSDT.BINANCE' and ins.price_precision==2 and ins.size_precision==6,'FIXTURE_PROXY')
 bt=BarType.from_str(str(ins.id)+'-1-MINUTE-LAST-EXTERNAL')
 bars=[];expected=[]
 for ev in events:
  need(ev['historical_available_us'] is None and ev['strategy_eligible'] is False,'ELIGIBILITY')
  t=ev['synthetic_clock_ns'];o,h,l,c=[exact(v,ins.price_precision,Price) for v in ev['ohlcv'][:4]];v=exact(ev['ohlcv'][4],ins.size_precision,Quantity)
  need(t==ev['end_exclusive_us']*1000,'TIME')
  bars.append(Bar(bt,o,h,l,c,v,t,t))
  expected.append([str(bt),t,t,t,*ev['ohlcv']])
 class Observer(Strategy):
  def __init__(self):super().__init__(StrategyConfig());self.observed=[];self.fill_count=0
  def on_start(self):self.subscribe_bars(bt)
  def on_bar(self,b):
   self.observed.append([str(b.bar_type),b.ts_event,b.ts_init,self.clock.timestamp_ns(),*[str(x.as_decimal()) for x in (b.open,b.high,b.low,b.close,b.volume)]])
  def on_order_filled(self,event):self.fill_count+=1
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  q=Currency.from_str('USDT');base=Currency.from_str('BTC')
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L1_MBP,starting_balances=[Money(10000,q),Money(0,base)],trade_execution=False,bar_execution=False,fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(0)))
  e.add_instrument(ins);e.add_data(bars);obs=Observer();e.add_strategy(obs);e.run()
  def norm(x):return x[:4]+[str(D(v).normalize()) for v in x[4:]]
  need(len(obs.observed)==4 and [norm(i) for i in obs.observed]==[norm(i) for i in expected],'ACTUAL_CALLBACK_MISMATCH')
  account=e.cache.account_for_venue(venue);a=account.balance_total(q).as_decimal();b=account.balance_total(base).as_decimal()
  orders=e.cache.orders();positions=e.cache.positions()
  need(not orders and not positions and obs.fill_count==0 and a==D(10000) and b==D(0),'UNEXPECTED_ACTIVITY')
  return {'status':'PASS_FIXED_SYNTHETIC_NATIVE_OBSERVATION_ONLY','engine':version('nautilus-trader'),'callback_count':len(obs.observed),'callbacks':obs.observed,'orders':len(orders),'positions':len(positions),'fill_callbacks':obs.fill_count,'wallet_usdt':str(a),'wallet_btc':str(b),'trade_execution':False,'bar_execution':False,'source_observations':r['source_observations'],'source_logical_digest':r['source_logical_digest'],'availability_policy':policy,'historical_available_us':[v['historical_available_us'] for v in events],'strategy_eligible':[v['strategy_eligible'] for v in events],'market_requests':0,'formal_acceptance':'HOLD','instrument':'BTCUSDT.BINANCE (native package fixture proxy only)'}
 finally:e.dispose()
if __name__=='__main__':
 try:
  need(len(sys.argv)==4 and sys.argv[1]=='observe','ARGUMENTS')
  print(json.dumps(run(Path(sys.argv[2]),sys.argv[3]),sort_keys=True))
 except Exception as exc:print(json.dumps({'status':'HOLD','reason':type(exc).__name__+':'+str(exc)[:200]},sort_keys=True));sys.exit(2)
