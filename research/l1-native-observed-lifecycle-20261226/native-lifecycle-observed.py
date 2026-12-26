"""Native local perpetual lifecycle using two strictly prior observed 20-level books.
Official funding paid event injected at actual timestamp, rate not visible to entry decision.
Prior mark/index are explicit source proxies. No real exchange order or strategy qualification.
"""
from decimal import Decimal as D,ROUND_DOWN
from fractions import Fraction as F
import json,hashlib,sys
from pathlib import Path
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag,MarkPriceUpdate,IndexPriceUpdate,FundingRateUpdate
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent;raw=(P/"native-lifecycle-input-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="bd9252aee6b1b7f063122380349d0867f026d749963d4c5bb2dcc95d19a5f7d2";pairs=json.loads(raw)
COST=D(".00045");STEP=D(".00001")
def quant(v):return max(D(0),v).quantize(STEP,rounding=ROUND_DOWN)
def run(x,sign,cap,post):
 v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC")
 ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,1,5,Price.from_str("1.0"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
 entry,exit=x["entry"],x["exit"];fund=x["funding"];levels=entry["asks" if sign>0 else "bids"];mid=(D(entry["asks"][0][0])+D(entry["bids"][0][0]))/2
 requested=min(quant(cap*D(".60")/mid),quant(cap*D(".80")/(max(D(p) for p,q in levels)*(1+COST))))
 assert requested>0
 class Round(Strategy):
  def __init__(self):super().__init__(StrategyConfig());self.fills=[];self.orders=[];self.labels={};self.cancels=[];self.rejects=[];self.denied=[];self.callbacks=0;self.pre_exit_position=None
  def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
  def issue(self,label,s,q,book):
   levels=book["asks" if s>0 else "bids"];p=D(levels[-1][0]);o=self.order_factory.limit(iid,OrderSide.BUY if s>0 else OrderSide.SELL,Quantity.from_str(f"{q:.5f}"),Price.from_str(f"{p:.1f}"),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=label=="exit")
   self.orders.append(o.client_order_id);self.labels[str(o.client_order_id)]=label;self.submit_order(o)
  def on_book_depth(self,b):
   self.callbacks+=1
   if self.callbacks==1:self.issue("entry",sign,requested,entry)
   if self.callbacks==2:
    opened=sum((D(f["qty"]) for f in self.fills if f["label"]=="entry"),D(0))
    signed=sum((p.signed_qty for p in self.cache.positions_open()),D(0));self.pre_exit_position=str(signed)
    assert signed==sign*opened
    if opened:self.issue("exit",-sign,opened,exit)
  def on_order_filled(self,f):
   self.fills.append(dict(label=self.labels[str(f.client_order_id)],qty=str(f.last_qty.as_decimal()),price=str(f.last_px.as_decimal()),fee=str(f.commission.as_decimal()) if f.commission else "0",liquidity=str(f.liquidity_side)))
  def on_order_canceled(self,f):self.cancels.append(self.labels[str(f.client_order_id)])
  def on_order_rejected(self,f):self.rejects.append(str(f.client_order_id))
  def on_order_denied(self,f):self.denied.append(str(f.reason))
 def makebook(z,i):
  b=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+1) for j,(p,q) in enumerate(z["bids"])]
  a=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+21) for j,(p,q) in enumerate(z["asks"])]
  t=z["decision_ns"];return OrderBookDepth(iid,b,a,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i,t,t)
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(cap,c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=COST),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
  e.add_instrument(ins);t=fund["time_ns"];r=fund["reference_received_ns"];assert entry["decision_ns"]<r<t<exit["decision_ns"]
  data=[makebook(entry,1),MarkPriceUpdate(iid,Price.from_str(f"{D(fund['mark']):.1f}"),r,r),IndexPriceUpdate(iid,Price.from_str(f"{D(fund['index']):.1f}"),r,r)]
  if post:data.append(FundingRateUpdate(iid,D(fund["rate"]),t,t,next_funding_ns=t))
  data.append(makebook(exit,2));e.add_data(data);st=Round();e.add_strategy(st);e.run()
  orders=[]
  for oid in st.orders:
   o=e.cache.order(oid);orders.append(dict(label=st.labels[str(oid)],status=str(o.status),filled=str(o.filled_qty.as_decimal()),leaves=str(o.leaves_qty.as_decimal())))
  pos=sum((p.signed_qty for p in e.cache.positions_open()),D(0));wallet=e.cache.account_for_venue(v).balance_total(c).as_decimal()
  return dict(cap=str(cap),sign=sign,post=post,entry_ns=entry["decision_ns"],requested=str(requested),orders=orders,fills=st.fills,denied=st.denied,rejects=st.rejects,cancels=st.cancels,callbacks=st.callbacks,pre_exit_position=st.pre_exit_position,ending_position=str(pos),wallet=str(wallet))
 finally:e.dispose()
def verify(x,r):
 s=r["sign"];cap=F(r["cap"]);fee=sum(F(f["fee"]) for f in r["fills"]);assert r["callbacks"]==2 and not r["denied"] and not r["rejects"]
 def consume(book,side,q,label):
  exp=[];rem=q
  for p,z in book["asks" if side>0 else "bids"]:
   p,z=F(p),F(z);a=min(rem,z)
   if a:exp.append((a,p));rem-=a
   if not rem:break
  act=[f for f in r["fills"] if f["label"]==label]
  assert [(F(f["qty"]),F(f["price"])) for f in act]==exp
  assert all(abs(F(f["fee"])-a*p*F(".00045"))<=F(".00000001") for f,(a,p) in zip(act,exp))
  order=[o for o in r["orders"] if o["label"]==label];assert len(order)==int(q>0)
  if order:assert F(order[0]["filled"])==q-rem and F(order[0]["leaves"])==rem and order[0]["status"]==("FILLED" if rem==0 else "CANCELED")
  return q-rem,sum(a*p for a,p in exp)
 opened,entry_cost=consume(x["entry"],s,F(r["requested"]),"entry")
 closed,exit_cost=consume(x["exit"],-s,opened,"exit")
 assert F(r["pre_exit_position"])==s*opened and F(r["ending_position"])==s*(opened-closed)
 realized=s*(exit_cost-closed*entry_cost/opened) if opened else F(0)
 base=cap+realized-fee
 f=x["funding"];mark_funding=-s*opened*F(f["mark"])*F(f["rate"]);index_funding=-s*opened*F(f["index"])*F(f["rate"])
 # Rounding of native average fill price needs an independent measured tolerance.
 residual=F(r["wallet"])-base
 return dict(opened=opened,closed=closed,base=base,residual=residual,mark_funding=mark_funding,index_funding=index_funding,fee=fee,realized=realized)
def main():
 smoke="--smoke" in sys.argv;cases=pairs[:1] if smoke else pairs;caps=[D(1000),D(1000000)] if smoke else list(map(D,[1000,10000,100000,1000000]));rows=[];err=[];stat=dict(base_close=0,mark_match=0,index_match=0,zero_match=0,other=0,fill_path_match=0,partial_exit=0)
 distances=[]
 for x in cases:
  for s in (1,-1):
   for cap in caps:
    try:
     a=run(x,s,cap,False);b=run(x,s,cap,True);va=verify(x,a);vb=verify(x,b)
     assert a["fills"]==b["fills"] and a["ending_position"]==b["ending_position"];stat["fill_path_match"]+=1
     # Independent base comparator reports deviations; don't manufacture a tolerance or settlement match.
     stat["base_close"]+=int(abs(va["residual"])<=F(".000001"))
     delta=F(b["wallet"])-F(a["wallet"]);tol=F(".000001")
     md=abs(delta-vb["mark_funding"]);ind=abs(delta-vb["index_funding"])
     stat["mark_match"]+=int(md<=tol);stat["index_match"]+=int(ind<=tol);stat["zero_match"]+=int(abs(delta)<=tol);stat["other"]+=int(min(md,ind,abs(delta))>tol)
     stat["partial_exit"]+=int(vb["closed"]<vb["opened"]);distances.append((abs(va["residual"]),md,ind))
     rows.append(dict(no_post=a,post=b,oracle={k:str(v) for k,v in vb.items()},actual_post_delta=str(delta)))
    except Exception as ex:
     import traceback;err.append(dict(entry_ns=x["entry"]["decision_ns"],cap=str(cap),sign=s,error=type(ex).__name__,message=str(ex)[:200],line=traceback.extract_tb(ex.__traceback__)[-1].lineno))
 name="smoke" if smoke else "full";(P/f"native-lifecycle-{name}-private.json").write_text(json.dumps(dict(rows=rows,errors=err),sort_keys=True))
 print(json.dumps(dict(status="L1_NATIVE_OBSERVED_LIFECYCLE_DIAGNOSTIC" if not err else "NATIVE_LIFECYCLE_HOLD",pairs_planned=len(cases)*2*len(caps),pairs_compared=len(rows),error_count=len(err),native_runs=len(rows)*2,**stat,max_base_wallet_residual=float(max((z[0] for z in distances),default=F(0))),max_mark_funding_residual=float(max((z[1] for z in distances),default=F(0))),max_index_funding_residual=float(max((z[2] for z in distances),default=F(0))),raw_rows_public=0,real_orders=0,scope="Native virtual one-hour entry/exit, paired zero funding data vs actual official rate at settlement, prior observed mark/index proxies, no actual settlement price or exact exchange equivalence. Match tolerance 1e-6 USDC specified for diagnostic; any deviation reported. No claims of actual trading or strategy utility."),sort_keys=True,indent=2))
 if err:sys.exit(2)
if __name__=="__main__":main()
