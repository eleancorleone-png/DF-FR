"""Observed public depth, experimental two-intent virtual IOC same-pool reservation.
NautilusTrader 2.0.0rc11, native local backtest only; synthetic intent and current hypothetical fees.
No active strategy, no account API, no exchange orders. Raw source: CryptoHFTData CC BY-NC 4.0.
"""
from decimal import Decimal as D,ROUND_DOWN
from fractions import Fraction as F
from pathlib import Path
import json,hashlib,sys
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent
raw=(P/"native-observation-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="2977a66e3252566da38b0c4bc68217515e49240b7be82cba1169922086b83003";obs=json.loads(raw)
STEP=D(".00001");COST=D(".00045");EPS=D(".00000001")
def quant(q):return max(D(0),q).quantize(STEP,rounding=ROUND_DOWN)
def case(x,s,cap):
    v=Venue("HLSIM");iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=Currency.from_str("USDC");side=OrderSide.BUY if s>0 else OrderSide.SELL
    ins=CryptoPerpetual(iid,Symbol("BTC-OBS"),Currency.from_str("BTC"),c,c,False,0,5,Price.from_str("1"),Quantity.from_str("0.00001"),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str("0.00001"),margin_init=D("1"),margin_maint=D(".01"))
    levels=x["asks" if s>0 else "bids"];worst=D(levels[-1][0]);conservative=max(D(p) for p,q in levels);mid=(D(x["bids"][0][0])+D(x["asks"][0][0]))/2
    # Both research intents deliberately request 60% of the same account; pool budget 90%.
    desired=quant(cap*D(".60")/mid);budget=cap*D(".90")
    def alloc(spent):return min(desired,quant((budget-spent-EPS*40)/(conservative*(1+COST))))
    class Two(Strategy):
        def __init__(self):super().__init__(StrategyConfig());self.fills=[];self.orders=[];self.cancels=[];self.rejects=[];self.denied=[];self.calls=0;self.amounts=[];self.spent=D(0);self.second_issued=False;self.first_terminal=False;self.order_labels={}
        def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
        def issue(self,label):
            q=alloc(self.spent);self.amounts.append(str(q))
            if not q:return
            o=self.order_factory.limit(iid,side,Quantity.from_str(f"{q:.5f}"),Price.from_str(str(worst.quantize(D(1)))),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
            self.orders.append(o.client_order_id);self.order_labels[str(o.client_order_id)]=label;self.submit_order(o)
        def second(self):
            if len(self.orders)==1 and not self.second_issued:
                first=self.cache.order(self.orders[0]);seen=sum((D(f["qty"]) for f in self.fills if f["order"]=="A"),D(0))
                if str(first.status) in ("FILLED","CANCELED") and seen==D(first.filled_qty.as_decimal()):
                    self.first_terminal=True;self.second_issued=True;self.issue("B")
        def on_book_depth(self,b):
            self.calls+=1
            if self.calls==1:self.issue("A")
        def on_order_filled(self,f):
            q,p,fee=D(f.last_qty.as_decimal()),D(f.last_px.as_decimal()),D(f.commission.as_decimal()) if f.commission else D(0)
            self.fills.append(dict(order=self.order_labels[str(f.client_order_id)],qty=str(q),price=str(p),fee=str(fee),liquidity=str(f.liquidity_side)))
            self.spent+=q*p+fee;self.second()
        def on_order_canceled(self,f):self.cancels.append(self.order_labels[str(f.client_order_id)]);self.second()
        def on_order_rejected(self,f):self.rejects.append(str(f.client_order_id))
        def on_order_denied(self,f):self.denied.append(str(f.reason))
    def bo(p,q,side,i):return BookOrder(side,Price.from_str(str(D(p).quantize(D(1)))),Quantity.from_str(f"{D(q):.5f}"),i)
    e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
    try:
        e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(cap,c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=COST),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
        e.add_instrument(ins)
        b=[bo(p,q,OrderSide.BUY,i+1) for i,(p,q) in enumerate(x["bids"])];a=[bo(p,q,OrderSide.SELL,i+21) for i,(p,q) in enumerate(x["asks"])]
        # Re-expose the actual earlier received snapshot as a virtual observation at a fixed minute.
        # Original receive/exchange times remain in the bound private source; not claiming new book at decision time.
        t=x["decision_ns"];assert x["event_ns"]<t and x["received_ns"]<t
        depth=OrderBookDepth(iid,b,a,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,1,t,t)
        e.add_data([depth]);st=Two();e.add_strategy(st);e.run()
        orders=[]
        for oid in st.orders:
            o=e.cache.order(oid);orders.append(dict(label=st.order_labels[str(oid)],status=str(o.status),filled=str(o.filled_qty.as_decimal()),leaves=str(o.leaves_qty.as_decimal())))
        position=str(sum((p.signed_qty for p in e.cache.positions_open()),D(0)))
        wallet=str(e.cache.account_for_venue(v).balance_total(c).as_decimal())
        return dict(side=s,cap=str(cap),decision_ns=t,desired_qty=str(desired),pool_budget=str(budget),amounts=st.amounts,orders=orders,fills=st.fills,cancels=st.cancels,rejects=st.rejects,denied=st.denied,position=position,wallet=wallet,first_terminal_before_second=st.first_terminal,callbacks=st.calls)
    finally:e.dispose()
def check(x,r):
    # Independent Fraction depletion by raw displayed price and size, not using native book calculator.
    s=r["side"];cap=F(r["cap"]);levels=[(F(p),F(q)) for p,q in x["asks" if s>0 else "bids"]];inv={p:q for p,q in levels};pmax=max(inv);mid=(F(x["bids"][0][0])+F(x["asks"][0][0]))/2
    def qfloor(v):return F(max(0,(v*100000).__floor__()),100000)
    desired=qfloor(cap*F(".60")/mid);assert desired==F(r["desired_qty"])
    spent=fees=filled=F(0);actual_orders=r["orders"];fills=r["fills"]
    if r["rejects"] or r["denied"]:raise AssertionError("native denied/rejected")
    assert r["callbacks"]==1 and r["first_terminal_before_second"] and len(r["amounts"])==2
    idx=0
    for label,amt in zip(("A","B"),r["amounts"]):
        q=F(amt);expected=min(desired,qfloor((cap*F(".90")-spent-F(".0000004"))/(pmax*(1+F(".00045")))));assert q==expected
        if not q:continue
        assert idx<len(actual_orders) and actual_orders[idx]["label"]==label;o=actual_orders[idx];idx+=1
        rem=q;exp=[]
        for p,_ in levels:
            z=min(rem,inv[p])
            if z:
                exp.append((z,p));inv[p]-=z;rem-=z
            if not rem:break
        act=[f for f in fills if f["order"]==label]
        assert [(F(f["qty"]),F(f["price"])) for f in act]==exp
        for f,(a,b) in zip(act,exp):
            cf=F(f["fee"]);assert f["liquidity"]=="TAKER" and abs(cf-a*b*F(".00045"))<=F(".00000001")
            fees+=cf;spent+=a*b+cf;filled+=a
        assert F(o["filled"])==q-rem and F(o["leaves"])==rem and o["status"]==("CANCELED" if rem else "FILLED")
    assert idx==len(actual_orders) and spent<=cap*F(".90") and F(r["position"])==s*filled and abs(F(r["wallet"])-(cap-fees))<=F(".00000001")
    return dict(order_count=len(actual_orders),fill_count=len(fills),partial_count=sum(o["status"]=="CANCELED" and F(o["filled"])>0 for o in actual_orders),zero_fill_count=sum(o["status"]=="CANCELED" and F(o["filled"])==0 for o in actual_orders),second_budget_reduction=int(F(r["amounts"][1])<desired),consumed_depth=sum(F(f["qty"]) for f in fills))
def main():
    smoke="--smoke" in sys.argv;rows=[];errors=[];counts={};jobs=obs[:1] if smoke else obs;caps=[D(1000),D(1000000)] if smoke else list(map(D,[1000,10000,100000,1000000]))
    for x in jobs:
        for s in (1,-1):
            for cap in caps:
                try:
                    r=case(x,s,cap);z=check(x,r);rows.append(r)
                    for k,v in z.items():
                        if type(v)==int:counts[k]=counts.get(k,0)+v
                except Exception as ex:
                    errors.append(dict(source_time=x["decision_ns"],side=s,cap=str(cap),error=type(ex).__name__,detail=str(ex)[:200],actual=r if "r" in locals() and r.get("decision_ns")==x["decision_ns"] and r.get("side")==s and r.get("cap")==str(cap) else None))
    name="smoke" if smoke else "full";(P/f"native-shared-ioc-{name}-private.json").write_text(json.dumps(dict(rows=rows,errors=errors),sort_keys=True))
    print(json.dumps(dict(status="L1_NATIVE_SHARED_IOC_OBSERVED_DEPTH" if not errors else "NATIVE_DIFFERENTIAL_HOLD",scope="Actual native virtual IOC with two synthetic same-side intents on each private observed book; one shared 90% gross budget, first terminal before second, explicit current hypothetical fee, native liquidity consumption; no true fills, persistent multi-time PnL, historical account or market response claim.",cases_planned=len(jobs)*2*len(caps),cases_matched=len(rows),errors=len(errors),**counts,raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
    if errors:sys.exit(2)
if __name__=="__main__":main()
