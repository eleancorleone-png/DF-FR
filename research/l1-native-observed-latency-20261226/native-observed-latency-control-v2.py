"""Actual native local IOC arrival-latency diagnostics on observed depth windows.
0/1/5s are frozen hypothetical execution delays, not a trading decision cycle or measured network delay.
"""
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
import json,hashlib,sys
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel,StaticLatencyModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent;raw=(P/"native-latency-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="fbadacbe2295e927e66a297f319cc043819c5fe564600b4bc59cfcb76de22cc7";windows=json.loads(raw);N=10**9
def run(w,sign,seconds):
 v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC")
 ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,1,5,Price.from_str("1.0"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
 t=w["decision_ns"];ix={b["id"]:b for b in w["snapshots"]};orig=ix[w["initial_book_idx"]];limit=D(orig["asks" if sign>0 else "bids"][-1][0]);q=D(".05");assert q*max(D(p) for p,z in orig["asks"]+orig["bids"])*D("1.001")<D(9000)
 class Order(Strategy):
  def __init__(self):super().__init__(StrategyConfig());self.latest=None;self.order_id=None;self.fills=[];self.denied=[];self.rejected=[];self.callbacks=0;self.decisions=0
  def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP);self.clock.set_time_alert_ns("entry",t,callback=self.submit)
  def on_book_depth(self,b):self.latest=int(b.sequence)-1;self.callbacks+=1
  def submit(self,event):
   assert int(event.ts_event)==t and self.latest==w["initial_book_idx"];self.decisions+=1
   o=self.order_factory.limit(iid,OrderSide.BUY if sign>0 else OrderSide.SELL,Quantity.from_str(f"{q:.5f}"),Price.from_str(f"{limit:.1f}"),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False);self.order_id=o.client_order_id;self.submit_order(o)
  def on_order_filled(self,f):self.fills.append(dict(qty=str(f.last_qty.as_decimal()),price=str(f.last_px.as_decimal()),fee=str(f.commission.as_decimal()),ts=int(f.ts_event)))
  def on_order_denied(self,f):self.denied.append(str(f.reason))
  def on_order_rejected(self,f):self.rejected.append(str(f.client_order_id))
 def make(b):
  bids=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+1) for j,(p,q) in enumerate(b["bids"])]
  asks=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+21) for j,(p,q) in enumerate(b["asks"])]
  return OrderBookDepth(iid,bids,asks,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,b["id"]+1,b["event_ns"],b["received_ns"])
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(D(10000),c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(".00045")),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),latency_model=StaticLatencyModel(insert_latency_nanos=seconds*N),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
  e.add_instrument(ins);e.add_data([make(b) for b in w["snapshots"]]);st=Order();e.add_strategy(st);e.run()
  o=e.cache.order(st.order_id)
  return dict(t=t,sign=sign,seconds=seconds,limit=str(limit),requested=str(q),terminal=str(o.status),terminal_ns=int(o.ts_last),filled=str(o.filled_qty.as_decimal()),leaves=str(o.leaves_qty.as_decimal()),fills=st.fills,denied=st.denied,rejected=st.rejected,book_callbacks=st.callbacks,decisions=st.decisions)
 finally:e.dispose()
def audit(w,r):
 t=r["t"];arrival=t+r["seconds"]*N;sign=r["sign"];q=F(r["requested"]);limit=F(r["limit"]);initial=[b for b in w["snapshots"] if b["id"]==w["initial_book_idx"]][0]
 assert r["decisions"]==1 and r["book_callbacks"]==len(w["snapshots"]) and not r["denied"] and not r["rejected"]
 effective=arrival if r["seconds"]==0 else min(x["received_ns"] for x in w["snapshots"] if x["received_ns"]>=arrival)
 eligible=[b for b in w["snapshots"] if b["received_ns"]<=effective and b["event_ns"]<=effective];assert eligible
 b=max(eligible,key=lambda b:b["received_ns"]);rem=q;exp=[]
 for p,z in b["asks" if sign>0 else "bids"]:
  p,z=F(p),F(z)
  if (sign>0 and p>limit) or (sign<0 and p<limit):break
  a=min(rem,z)
  if a:exp.append((a,p));rem-=a
  if not rem:break
 act=[(F(z["qty"]),F(z["price"])) for z in r["fills"]];assert act==exp
 assert r["terminal"]==("FILLED" if rem==0 else "CANCELED") and F(r["filled"])==q-rem and F(r["leaves"])==rem
 assert all(z["ts"]==effective and abs(F(z["fee"])-a*p*F(".00045"))<=F(".00000001") for z,(a,p) in zip(r["fills"],exp))
 assert r["terminal_ns"]==effective
 mid=(F(initial["asks"][0][0])+F(initial["bids"][0][0]))/2
 return dict(filled=q-rem,expected=q,complete=not rem,partial=bool(rem and rem!=q),zero=rem==q,arrival_book_changes=int(b["id"]!=initial["id"]),effective_extra_ns=effective-arrival,cost_bp=float(sign*(sum(a*p for a,p in exp)/(q-rem)-mid)/mid*10000) if rem!=q else None)
def main():
 smoke="--smoke" in sys.argv;Ws=windows[:1] if smoke else windows;rows=[];errors=[];arms={s:[] for s in (0,1,5)}
 for w in Ws:
  for sign in (1,-1):
   for sec in (0,1,5):
    r=None
    try:
     r=run(w,sign,sec);a=audit(w,r);rows.append(r);arms[sec].append(a)
    except Exception as ex:
     import traceback;errors.append(dict(t=w["decision_ns"],sign=sign,seconds=sec,error=type(ex).__name__,line=traceback.extract_tb(ex.__traceback__)[-1].lineno,detail=str(ex)[:200],actual=r))
 name="smoke" if smoke else "full";(P/f"native-observed-latency-{name}-private.json").write_text(json.dumps(dict(rows=rows,errors=errors),sort_keys=True))
 print(json.dumps(dict(status="L1_NATIVE_NEXT_BOOK_LATENCY_DIFFERENTIAL" if not errors else "NATIVE_LATENCY_DIFFERENTIAL_HOLD",cases_planned=len(Ws)*6,cases_matched=len(rows),errors=len(errors),arms=[dict(delay_s=k,matched=len(g),full=sum(x["complete"] for x in g),partial=sum(x["partial"] for x in g),zero=sum(x["zero"] for x in g),arrival_book_changed=sum(x["arrival_book_changes"] for x in g),effective_extra_ns_max=max((x["effective_extra_ns"] for x in g),default=None),effective_extra_ns_mean=sum(x["effective_extra_ns"] for x in g)/len(g) if g else None,mean_cost_bps_on_full_only=sum(x["cost_bp"] for x in g if x["complete"])/max(1,sum(x["complete"] for x in g)) if any(x["complete"] for x in g) else None) for k,g in arms.items()],raw_rows_public=0,real_orders=0,scope="One fixed decision per hour, artificial insert delays 0/1/5s; actual earlier and later collector depth used at runtime, limit fixed at decision. V1 exact due-time assumption failed; V2 tests independently predicted next received book processing for positive delay, same fixed intent and delay; no actual measured latency, queue truth, or real fills."),sort_keys=True,indent=2))
 if errors:sys.exit(2)
if __name__=="__main__":main()
