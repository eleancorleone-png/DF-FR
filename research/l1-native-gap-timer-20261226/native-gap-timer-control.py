"""Actual backtest clock, source-receive book delivery, fixed minute stale-input fail-closed control.
No synthetic depth: source timestamps retained. Small virtual IOC only in preselected valid controls.
"""
import json,hashlib
from pathlib import Path
from decimal import Decimal as D
from fractions import Fraction as F
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent;raw=(P/"native-gap-timer-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="a9e1f0eebc07e0294115f4d2e80a46c9ae1f1043f304c0b4b7e9db04b340be60";d=json.loads(raw);snap={x["id"]:x for x in d["snapshots"]};times={x["decision_ns"]:x for x in d["decisions"]}
v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC");ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,1,5,Price.from_str("1.0"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
class Control(Strategy):
 def __init__(self):super().__init__(StrategyConfig());self.latest=None;self.book_count=0;self.decisions=[];self.orders=[];self.labels={};self.fills=[];self.denied=[];self.rejected=[]
 def on_start(self):
  self.subscribe_book_depth(iid,BookType.L2_MBP)
  for t in sorted(times):self.clock.set_time_alert_ns("minute:"+str(t),t,callback=self.decision)
 def on_book_depth(self,b):
  self.latest=dict(idx=int(b.sequence)-1,event_ns=int(b.ts_event),received_ns=int(b.ts_init));assert self.latest["idx"] in snap
  self.book_count+=1
 def decision(self,event):
  t=int(event.ts_event);x=times[t];last=self.latest
  fresh=last is not None and last["event_ns"]<t and last["received_ns"]<t and max(t-last["event_ns"],t-last["received_ns"])<=5*10**9
  marks=x["mark_available"] and x["mark_received_ns"]<t
  safe=bool(fresh and marks)
  matches=last is not None and last["idx"]==x["book_idx"]
  self.decisions.append(dict(t=t,book_index=last["idx"] if last else None,book_fresh=bool(fresh),mark_available=bool(marks),snapshot_matches_prior=matches,admission=safe,actual_clock_ns=int(self.clock.timestamp_ns())))
  if not safe:return
  q=Quantity.from_str("0.00010");b=snap[last["idx"]];worst=Price.from_str(f"{D(b['asks'][-1][0]):.1f}")
  o=self.order_factory.limit(iid,OrderSide.BUY,q,worst,time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
  self.orders.append(o.client_order_id);self.labels[str(o.client_order_id)]=t;self.submit_order(o)
 def on_order_filled(self,f):self.fills.append(dict(decision_ns=self.labels[str(f.client_order_id)],fill_ns=int(f.ts_event),qty=str(f.last_qty.as_decimal()),price=str(f.last_px.as_decimal()),fee=str(f.commission.as_decimal())))
 def on_order_rejected(self,f):self.rejected.append(str(f.client_order_id))
 def on_order_denied(self,f):self.denied.append(str(f.reason))
def depth(x):
 b=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),i+1) for i,(p,q) in enumerate(x["bids"])]
 a=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),i+21) for i,(p,q) in enumerate(x["asks"])]
 return OrderBookDepth(iid,b,a,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,x["id"]+1,x["event_ns"],x["received_ns"])
e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
try:
 e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(D(10000),c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(".00045")),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
 e.add_instrument(ins);e.add_data([depth(x) for x in d["snapshots"]]);a=Control();e.add_strategy(a);e.run()
 orders=[dict(t=a.labels[str(oid)],status=str(e.cache.order(oid).status),filled=str(e.cache.order(oid).filled_qty.as_decimal())) for oid in a.orders]
 (P/"native-gap-timer-result-private.json").write_text(json.dumps(dict(decisions=a.decisions,orders=orders,fills=a.fills,denied=a.denied,rejected=a.rejected),sort_keys=True))
 assert len(a.decisions)==len(times) and a.book_count==len(snap) and not a.denied and not a.rejected
 assert all(x["snapshot_matches_prior"] and x["actual_clock_ns"]==x["t"] and x["admission"]==(times[x["t"]]["book_fresh"] and times[x["t"]]["mark_available"]) for x in a.decisions)
 rejected=[x["t"] for x in a.decisions if not x["admission"]];admitted=[x["t"] for x in a.decisions if x["admission"]]
 assert all(o["t"] in admitted for o in orders) and all(f["decision_ns"] in admitted for f in a.fills)
 assert len(rejected)==len(admitted)==4 and len(orders)==4
 delays=[f["fill_ns"]-f["decision_ns"] for f in a.fills]
 print(json.dumps(dict(status="L1_NATIVE_CLOCK_STALE_INPUT_FAIL_CLOSED",actual_book_callbacks=a.book_count,actual_timer_callbacks=len(a.decisions),fresh_controls=len(admitted),rejected_invalid_minutes=len(rejected),virtual_orders=len(orders),virtual_fills=len(a.fills),orders_at_invalid_minutes=0,fill_delay_ns_min=min(delays) if delays else None,fill_delay_ns_max=max(delays) if delays else None,source_snapshot_identity_matches=len(a.decisions),real_orders=0,raw_rows_public=0,scope="Original observed receive/exchange book timestamps and actual backtest clock; selected gap minutes rejected, adjacent fresh controls submit small virtual IOC. No order queue truth, no independent representative sample or real trades."),sort_keys=True,indent=2))
finally:e.dispose()
