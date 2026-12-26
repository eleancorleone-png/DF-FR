"""Exploratory real observed hourly book strategy paths, native local virtual execution.
Frozen four research policy arms; none is eligible for deployment. Native rate updates carry no settlement boundary;
the venue-specific prior-index proxy ledger alone posts funding. No user account, exchange order or price forecast claim.
"""
import json,hashlib,sys,collections,time,resource,gzip
STARTUP=time.perf_counter()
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
from nautilus_trader.persistence import ParquetDataCatalog
root=P/"native-catalog-120804-private";mr=(P/"native-catalog-private-manifest.json").read_bytes()
assert hashlib.sha256(mr).hexdigest()=="b38b69a78cdfbc7a727945006930c7b4ff670072a803a2d17a7cee122fc8f45b"
cm=json.loads(mr);assert cm["canonical_sha256"]=="311b086b2d97a50c9fe98c7c0a6cea51cf09c0c2c2b1eca06b17d82a1377507a"
for x in cm["files"]:
 p=root/x["relative_path"];assert p.stat().st_size==x["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest()==x["sha256"]
summary=json.loads((P/"native-week-5s-feed-summary.json").read_text());DENSE_COUNT=120804;CHUNK=20000
def stream_batches(book,make_rate):
    c=ParquetDataCatalog(str(root));fr=c.query_funding_rate_updates(identifiers=["BTC-OBS.HLSIM"]);assert len(fr)==len(rates)==168
    for a,b in zip(fr,rates):assert int(a.ts_init)==b["time_ns"] and D(a.rate)==D(b["rate"]) and a.next_funding_ns is None and a.interval is None
    ri=0;count=hourmatches=0
    for lo,hi,n in cm["chunks"]:
        z=c.query_order_book_depths(identifiers=["BTC-OBS.HLSIM"],start=lo,end=hi);assert len(z)==n
        batch=[]
        for x in z:
            t=int(x.ts_init);count+=1;assert int(x.sequence)==count
            while ri<len(fr) and int(fr[ri].ts_init)<t:batch.append(fr[ri]);ri+=1
            batch.append(x)
            while ri<len(fr) and int(fr[ri].ts_init)==t:batch.append(fr[ri]);ri+=1
            if t in bookmap:
                b=bookmap[t];assert [(D(y.price.as_decimal()),D(y.size.as_decimal())) for y in x.bids]==[(D(p),D(q)) for p,q in b["bids"]] and [(D(y.price.as_decimal()),D(y.size.as_decimal())) for y in x.asks]==[(D(p),D(q)) for p,q in b["asks"]];hourmatches+=1
        yield batch
    if ri<len(fr):yield fr[ri:]
    assert count==DENSE_COUNT and hourmatches==168
old=(P/"native-week-strategy-first-private.json").read_bytes();assert hashlib.sha256(old).hexdigest()=="a2a9ebf09d1ddb1a99e62b0b2de26f753c7ab6c49c6840ffeb484ef6e0f0d8fd"
baseline={(r["policy"],r["cap"]):r for r in json.loads(old)["rows"]}
STEP=D(".00001");FEE=D(".00045")
def quant(q):return max(D(0),q).quantize(STEP,rounding=ROUND_DOWN)
def run(policy,cap):
 v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC")
 ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,1,5,Price.from_str("1.0"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
 class Policy(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.mids=[];self.pos=D(0);self.avg=D(0);self.base=cap;self.funding=D(0);self.fee=D(0);self.fills=[];self.rates=[];self.decisions=[];self.orders=[];self.labels={};self.denied=[];self.rejected=[];self.cancels=[];self.book_count=0;self.dense_book_count=0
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
   t=int(b.ts_event);self.dense_book_count+=1
   if t not in bookmap:return
   x=bookmap[t];assert x["received_ns"]<t and x["event_ns"]<t and x["ref"]["received_ns"]<t
   self.stable();self.book_count+=1
   last=self.book_count==len(books);signal=False
   if not last:
    if policy=="hold":signal=True
    elif policy=="trend":signal=len(self.mids)>=2 and self.mids[-1]>self.mids[-2]
    elif policy=="reversion":signal=len(self.mids)>=2 and self.mids[-1]<self.mids[-2]
   mid=(D(x["asks"][0][0])+D(x["bids"][0][0]))/2;mark=D(x["ref"]["mark"])
   wallet=self.base+self.funding;equity=wallet+self.pos*(mark-self.avg);native=D(self.cache.account_for_venue(v).balance_total(c).as_decimal())
   # Only admission from flat, with half of the smaller native and venue-proxy equity wallet.
   qty=D(0);side=None
   if signal and self.pos==0:
    worst=max(D(p) for p,q in x["asks"]);qty=quant(max(D(0),min(equity,native))*D(".50")/(worst*(1+FEE)));side="buy" if qty else None
   elif not signal and self.pos>0:qty=self.pos;side="sell"
   label=str(t);self.decisions.append(dict(time_ns=t,signal=signal,prior_mids_count=len(self.mids),position_before=str(self.pos),admission_wallet=str(wallet),marked_equity=str(equity),native_wallet=str(native),quantity=str(qty),side=side))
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
  e.add_instrument(ins);st=Policy();e.add_strategy(st)
  for batch in stream_batches(book,lambda r:FundingRateUpdate(iid,D(r["rate"]),r["time_ns"],r["time_ns"])):
   e.add_data(batch);e.run(streaming=True);e.clear_data()
  e.end();st.stable()
  os=[]
  for oid in st.orders:
   o=e.cache.order(oid);os.append(dict(label=st.labels[str(oid)],status=str(o.status),filled=str(o.filled_qty.as_decimal()),leaves=str(o.leaves_qty.as_decimal())))
  native=D(e.cache.account_for_venue(v).balance_total(c).as_decimal());final_mark=D(books[-1]["ref"]["mark"]);eq=st.base+st.funding+st.pos*(final_mark-st.avg)
  return dict(policy=policy,cap=str(cap),book_count=st.book_count,dense_book_count=st.dense_book_count,rates=st.rates,decisions=st.decisions,orders=os,fills=st.fills,denied=st.denied,rejected=st.rejected,cancels=st.cancels,ending_position=str(st.pos),base_wallet=str(st.base),native_wallet=str(native),funding=str(st.funding),ending_sample_equity=str(eq))
 finally:e.dispose()
def audit(r):
 cap=F(r["cap"]);base=cap;funding=pos=avg=F(0);prev=[];count=0;orders={o["label"]:o for o in r["orders"]};ds={x["time_ns"]:x for x in r["decisions"]};fs=collections.defaultdict(list)
 for f in r["fills"]:fs[f["label"]].append(f)
 rs={x["time_ns"]:x for x in r["rates"]}
 assert r["dense_book_count"]==DENSE_COUNT and len(ds)==len(rs)==168 and r["book_count"]==168 and not r["denied"] and not r["rejected"]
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
   signal=not last and (r["policy"]=="hold" or (r["policy"]=="trend" and len(prev)>=2 and prev[-1]>prev[-2]) or (r["policy"]=="reversion" and len(prev)>=2 and prev[-1]<prev[-2]));assert signal==d["signal"] and d["prior_mids_count"]==len(prev)
   prev.append((F(source["asks"][0][0])+F(source["bids"][0][0]))/2)
   q=F(d["quantity"]);side=d["side"];rem=q;f=fs[str(t)]
   if not q:assert not f and str(t) not in orders;continue
   assert side in ("buy","sell");assert side=="sell" and q==pos or side=="buy" and signal and pos==0
   if side=="buy":
    worst=max(F(p) for p,z in source["asks"]);bound=min(base+funding,F(d["native_wallet"]))*F(".50")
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
 start=STARTUP;path_match=0;smoke="--smoke" in sys.argv;caps=[D(1000)] if smoke else [D(1000),D(10000)];rows=[];err=[];checked=0;remaining=0;stats=collections.defaultdict(list)
 for policy,cap in [("trend",D(1000))] if smoke else [("trend",D(1000)),("reversion",D(10000))]:
  for cap in [cap]:
   try:
    r=run(policy,cap);a=audit(r);clean={k:v for k,v in r.items() if k!="dense_book_count"};path_match+=int(clean==baseline[(policy,str(cap))]);rows.append(r);checked+=a["events_checked"];remaining+=int(a["remaining"]);stats[policy].append(dict(orders=len(r["orders"]),fills=len(r["fills"]),return_proxy=float(a["ending_sample_equity"]/F(cap)-1)))
   except Exception as ex:
    import traceback;err.append(dict(policy=policy,cap=str(cap),error=type(ex).__name__,details=str(ex)[:200],line=traceback.extract_tb(ex.__traceback__)[-1].lineno))
 name="smoke" if smoke else "full";(P/f"native-week-5s-catalog-{name}-private.json").write_text(json.dumps(dict(rows=rows,errors=err),sort_keys=True))
 print(json.dumps(dict(status="L1_NATIVE_100K_CATALOG_STREAMING_PRECISION_PROBE" if not err else "NATIVE_DENSE_WEEK_REPLAY_HOLD",cases_planned=len(caps),cases_matched=len(rows),exact_sparse_path_matches=path_match,actual_native_book_callbacks=sum(r["dense_book_count"] for r in rows),skipped_invalid_feed_inputs=summary["invalid_skipped"],book_events_per_job=DENSE_COUNT,elapsed_seconds=time.perf_counter()-start,chunk_size_target=CHUNK,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,error_count=len(err),checked_funding_and_fills=checked,remaining_positions=remaining,aggregate_policy_results=[dict(policy=k,scenarios=len(v),orders=sum(x["orders"] for x in v),fills=sum(x["fills"] for x in v),mean_observed_terminal_return_proxy=sum(x["return_proxy"] for x in v)/len(v)) for k,v in stats.items()],raw_rows_public=0,real_orders=0,scope="Entire supplied week with >100k genuine sampled observed book updates per job, 168 fixed hourly decisions unchanged and 168 paid funding events; four frozen long/flat exploratory controls, no qualified strategy/OOS or profit inference. Native virtual fills with no boundary funding updates; external single ledger posts prior-index funding proxy and gates later entry based on lesser native/adjusted equity. No continuous liquidation or exact settlement truth."),sort_keys=True,indent=2))
 if err:sys.exit(2)
if __name__=="__main__":main()
