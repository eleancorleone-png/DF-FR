"""Exploratory real observed hourly book strategy paths, native local virtual execution.
Frozen four research policy arms; none is eligible for deployment. Native rate updates carry no settlement boundary;
the venue-specific prior-index proxy ledger alone posts funding. No user account, exchange order or price forecast claim.
"""
import json,hashlib,sys,collections
from pathlib import Path
from decimal import Decimal as D,ROUND_DOWN,getcontext
from fractions import Fraction as F
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag,FundingRateUpdate
from nautilus_trader.trading import Strategy
getcontext().prec=50
P=Path(__file__).resolve().parent;raw=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d"
data=json.loads(raw);books=data["books"];rates=data["rates"];bookmap={b["decision_ns"]:b for b in books};ratemap={r["time_ns"]:r for r in rates}
STEP=D(".00001");FEE=D(".00045")
def quant(q):return max(D(0),q).quantize(STEP,rounding=ROUND_DOWN)
def run(policy,cap):
 firstmid=(D(books[0]['asks'][0][0])+D(books[0]['bids'][0][0]))/2
 fixed=quant(cap*(D('.20') if policy=='union' else D('.40'))/firstmid)
 v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC")
 ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,1,5,Price.from_str("1.0"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
 class Policy(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.mids=[];self.pos=D(0);self.avg=D(0);self.base=cap;self.funding=D(0);self.fee=D(0);self.fills=[];self.rates=[];self.decisions=[];self.orders=[];self.labels={};self.denied=[];self.rejected=[];self.cancels=[];self.book_count=0
  def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP);self.subscribe_funding_rates(iid)
  def stable(self):
   for oid in self.orders[-1:]:
    o=self.cache.order(oid);assert str(o.status) in ("FILLED","CANCELED")
    seen=sum((D(f["qty"]) for f in self.fills if f["label"]==self.labels[str(oid)]),D(0));assert seen==D(o.filled_qty.as_decimal())
   assert self.pos==sum((p.signed_qty for p in self.cache.positions_open()),D(0))
  def on_funding_rate(self,r):
   t=int(r.ts_event);source=ratemap[t];assert D(r.rate)==D(source["rate"]);self.stable()
   if source["ref"] is None:
    assert self.pos==0;flow=D(0);ref=None;state="MISSING_REFERENCE_FLAT"
   else:
    ref=source["ref"];assert ref["received_ns"]<t;flow=-self.pos*D(ref["index"])*D(source["rate"]);state="PRIOR_INDEX_PROXY"
   self.funding+=flow;self.rates.append(dict(time_ns=t,kind=state,qty=str(self.pos),flow=str(flow)))
  def on_book_depth(self,b):
   t=int(b.ts_event);x=bookmap[t];assert x["received_ns"]<t and x["event_ns"]<t and x["ref"]["received_ns"]<t
   self.stable();self.book_count+=1
   last=self.book_count==len(books);signal=False
   if not last:
    if policy=="hold":signal=True
    elif policy=="trend":signal=len(self.mids)>=2 and self.mids[-1]>self.mids[-2]
    elif policy=="reversion":signal=len(self.mids)>=2 and self.mids[-1]<self.mids[-2]
    elif policy=="union":signal=len(self.mids)>=2 and self.mids[-1]!=self.mids[-2]
   mid=(D(x["asks"][0][0])+D(x["bids"][0][0]))/2;mark=D(x["ref"]["mark"])
   wallet=self.base+self.funding;equity=wallet+self.pos*(mark-self.avg);native=D(self.cache.account_for_venue(v).balance_total(c).as_decimal())
   # Only admission from flat, with half of the smaller native and venue-proxy equity wallet.
   qty=D(0);side=None
   target=fixed if signal else D(0)
   if target>self.pos:
    worst=max(D(p) for p,q in x["asks"]);budget=max(D(0),min(equity,native))*D(".80")-self.pos*mark
    qty=min(target-self.pos,quant(max(D(0),budget)/(worst*(1+FEE))));side="buy" if qty else None
   elif target<self.pos:qty=self.pos-target;side="sell"
   label=str(t);self.decisions.append(dict(time_ns=t,signal=signal,prior_mids_count=len(self.mids),target_qty=str(target),position_before=str(self.pos),admission_wallet=str(wallet),marked_equity=str(equity),native_wallet=str(native),quantity=str(qty),side=side))
   self.mids.append(mid)
   if side:
    levels=x["asks" if side=="buy" else "bids"];p=D(levels[-1][0])
    o=self.order_factory.limit(iid,OrderSide.BUY if side=="buy" else OrderSide.SELL,Quantity.from_str(f"{qty:.5f}"),Price.from_str(f"{p:.1f}"),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=side=="sell")
    self.orders.append(o.client_order_id);self.labels[str(o.client_order_id)]=label;self.submit_order(o)
  def on_order_filled(self,f):
   label=self.labels[str(f.client_order_id)];d=self.decisions[-1];assert str(d["time_ns"])==label
   q,p,fee=D(f.last_qty.as_decimal()),D(f.last_px.as_decimal()),D(f.commission.as_decimal())
   if d["side"]=="buy":
    self.avg=(self.avg*self.pos+p*q)/(self.pos+q);self.pos+=q
   else:
    assert q<=self.pos;self.base+=q*(p-self.avg);self.pos-=q
    if self.pos==0:self.avg=D(0)
   self.fee+=fee;self.base-=fee
   self.fills.append(dict(label=label,side=d["side"],qty=str(q),price=str(p),fee=str(fee),liquidity=str(f.liquidity_side)))
  def on_order_canceled(self,f):self.cancels.append(self.labels[str(f.client_order_id)])
  def on_order_rejected(self,f):self.rejected.append(str(f.client_order_id))
  def on_order_denied(self,f):self.denied.append(str(f.reason))
 def book(z,i):
  b=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+1) for j,(p,q) in enumerate(z["bids"])]
  a=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+21) for j,(p,q) in enumerate(z["asks"])]
  t=z["decision_ns"];return OrderBookDepth(iid,b,a,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i,t,t)
 e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 try:
  e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(cap,c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=FEE),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
  e.add_instrument(ins);events=[book(b,i+1) for i,b in enumerate(books)]+[FundingRateUpdate(iid,D(r["rate"]),r["time_ns"],r["time_ns"]) for r in rates]
  events.sort(key=lambda a:int(a.ts_init));e.add_data(events);st=Policy();e.add_strategy(st);e.run();st.stable()
  os=[]
  for oid in st.orders:
   o=e.cache.order(oid);os.append(dict(label=st.labels[str(oid)],status=str(o.status),filled=str(o.filled_qty.as_decimal()),leaves=str(o.leaves_qty.as_decimal())))
  native=D(e.cache.account_for_venue(v).balance_total(c).as_decimal());final_mark=D(books[-1]["ref"]["mark"]);eq=st.base+st.funding+st.pos*(final_mark-st.avg)
  return dict(policy=policy,cap=str(cap),fixed_qty=str(fixed),book_count=st.book_count,rates=st.rates,decisions=st.decisions,orders=os,fills=st.fills,denied=st.denied,rejected=st.rejected,cancels=st.cancels,ending_position=str(st.pos),base_wallet=str(st.base),native_wallet=str(native),funding=str(st.funding),ending_sample_equity=str(eq))
 finally:e.dispose()
def audit(r):
 cap=F(r["cap"]);base=cap;funding=pos=avg=F(0);prev=[];count=0;orders={o["label"]:o for o in r["orders"]};ds={x["time_ns"]:x for x in r["decisions"]};fs=collections.defaultdict(list)
 for f in r["fills"]:fs[f["label"]].append(f)
 rs={x["time_ns"]:x for x in r["rates"]}
 assert len(ds)==len(rs)==168 and r["book_count"]==168 and not r["denied"] and not r["rejected"]
 for t in sorted(set(ds)|set(rs)):
  if t in rs:
   z=rs[t];rsource=ratemap[t];assert F(z["qty"])==pos
   if rsource["ref"] is None:assert pos==0;flow=F(0)
   else:flow=-pos*F(rsource["rate"])*F(rsource["ref"]["index"])
   assert F(z["flow"])==flow;funding+=flow;count+=1
  else:
   d=ds[t];source=bookmap[t];assert F(d["position_before"])==pos and abs(F(d["admission_wallet"])-(base+funding))<F(".000001")
   assert abs(F(d["native_wallet"])-base)<F(".000001") # no native rate payment
   assert abs(F(d["marked_equity"])-(base+funding+pos*(F(source["ref"]["mark"])-avg)))<F(".000001")
   last=t==books[-1]["decision_ns"]
   signal=not last and (r["policy"]=="hold" or (r["policy"]=="trend" and len(prev)>=2 and prev[-1]>prev[-2]) or (r["policy"]=="reversion" and len(prev)>=2 and prev[-1]<prev[-2]) or (r["policy"]=="union" and len(prev)>=2 and prev[-1]!=prev[-2]));assert signal==d["signal"] and d["prior_mids_count"]==len(prev)
   prev.append((F(source["asks"][0][0])+F(source["bids"][0][0]))/2)
   q=F(d["quantity"]);side=d["side"];rem=q;f=fs[str(t)];target=F(r["fixed_qty"]) if signal else F(0);assert F(d["target_qty"])==target
   if not q:assert not f and str(t) not in orders;continue
   assert side in ("buy","sell");assert side=="sell" and q==pos-target or side=="buy" and signal and q<=target-pos
   if side=="buy":
    worst=max(F(p) for p,z in source["asks"]);bound=min(base+funding+pos*(F(source["ref"]["mark"])-avg),F(d["native_wallet"]))*F(".80")-pos*F(source["ref"]["mark"])
    assert q*worst*(1+F(".00045"))<=bound
   exp=[]
   for p,z in source["asks" if side=="buy" else "bids"]:
    p,z=F(p),F(z);a=min(rem,z)
    if a:exp.append((a,p));rem-=a
    if not rem:break
   assert [(F(z["qty"]),F(z["price"])) for z in f]==exp
   for z,(a,p) in zip(f,exp):
    fee=F(z["fee"]);assert abs(fee-a*p*F(".00045"))<=F(".00000001")
    if side=="buy":avg=(avg*pos+p*a)/(pos+a);pos+=a
    else:
     assert a<=pos;base+=a*(p-avg);pos-=a
     if pos==0:avg=F(0)
    base-=fee
   o=orders[str(t)];assert F(o["filled"])==q-rem and F(o["leaves"])==rem and o["status"]==("FILLED" if not rem else "CANCELED");count+=len(f)
 end=base+funding+pos*(F(books[-1]["ref"]["mark"])-avg)
 assert abs(F(r["base_wallet"])-base)<F(".000001") and abs(F(r["native_wallet"])-base)<F(".000001") and abs(F(r["funding"])-funding)<F(".000001") and F(r["ending_position"])==pos and abs(F(r["ending_sample_equity"])-end)<F(".000001")
 return dict(events_checked=count,full_funding_check=len(rs),remaining=pos!=0,ending_sample_equity=end)
def main():
 smoke="--smoke" in sys.argv;caps=[D(1000)] if smoke else list(map(D,[1000,10000,100000,1000000]));rows=[];err=[];comp=[]
 for cap in caps:
  try:
   a=run("trend",cap/D(2));b=run("reversion",cap/D(2));c=run("union",cap)
   av,bv,cv=map(audit,(a,b,c))
   assert F(a["fixed_qty"])==F(b["fixed_qty"])==F(c["fixed_qty"])
   assert all(F(x["target_qty"])+F(y["target_qty"])==F(z["target_qty"]) for x,y,z in zip(a["decisions"],b["decisions"],c["decisions"]))
   assert len(a["decisions"])==len(b["decisions"])==len(c["decisions"])==168
   # Compare notional and fees of actual native fills, without treating separate virtual books as simultaneous market capacity.
   def fee(r):return sum((F(x["fee"]) for x in r["fills"]),F(0))
   def turn(r):return sum((F(x["qty"])*F(x["price"]) for x in r["fills"]),F(0))
   comp.append(dict(capital=str(cap),gross_orders=len(a["orders"])+len(b["orders"]),net_orders=len(c["orders"]),gross_fills=len(a["fills"])+len(b["fills"]),net_fills=len(c["fills"]),gross_fee_to_cap=float((fee(a)+fee(b))/F(cap)),net_fee_to_cap=float(fee(c)/F(cap)),gross_turnover_to_cap=float((turn(a)+turn(b))/F(cap)),net_turnover_to_cap=float(turn(c)/F(cap)),gross_terminal_return_proxy=float((av["ending_sample_equity"]+bv["ending_sample_equity"])/F(cap)-1),net_terminal_return_proxy=float(cv["ending_sample_equity"]/F(cap)-1),target_identity_checks=168,actual_path_positions_differ=sum(F(x["position_before"])+F(y["position_before"])!=F(z["position_before"]) for x,y,z in zip(a["decisions"],b["decisions"],c["decisions"])),remaining_positions=sum(F(z["ending_position"])!=0 for z in (a,b,c))))
   rows.extend([a,b,c])
  except Exception as ex:
   import traceback;err.append(dict(cap=str(cap),error=type(ex).__name__,details=str(ex)[:200],line=traceback.extract_tb(ex.__traceback__)[-1].lineno))
 name="smoke" if smoke else "full";(P/f"native-week-netting-{name}-private.json").write_text(json.dumps(dict(rows=rows,errors=err),sort_keys=True))
 print(json.dumps(dict(status="L1_NATIVE_NET_EXECUTION_COMPARISON" if not err else "NETTING_DIFFERENTIAL_HOLD",cases_planned=len(caps),cases_compared=len(comp),native_runs=len(rows),results=comp,error_count=len(err),raw_rows_public=0,real_orders=0,scope="Fixed complementary trend/reversion research intents with identical total target and total capital; separate half-capital pools versus one shared net position; same candidate desired quantity at every hour, actual native fill paths may differ. Separate gross book runs are counterfactual, not simultaneous liquidity. No internal attribution/transfer, historical fee truth, strategy qualification or real trades."),sort_keys=True,indent=2))
 if err:sys.exit(2)
if __name__=="__main__":main()
