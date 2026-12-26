"""Actual official fresh source depth, native rc11 isolated synthetic IOC; no real order."""
import json,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D,ROUND_DOWN
from fractions import Fraction as F
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent
SPECS={"PF_XBTUSD":("BTC",D("1"),D(".0001"),0,4),"PF_ETHUSD":("ETH",D(".1"),D(".001"),1,3)}
NOMINALS=(1000,10000,100000,1000000)
FEE=D(".0005");EPS=F(".00000001")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def load():
    m=json.loads((P/"kraken-current-book-acquisition.json").read_bytes());cases={}
    for x in m:
        a=x["asset"];b=(P/x["file"]).read_bytes();assert hashlib.sha256(b).hexdigest()==x["sha256"]
        j=json.loads(b,parse_float=D)["orderBook"];_,tick,lot,_,_=SPECS[a]
        b=[(D(p),D(q)) for p,q in j["bids"]];s=[(D(p),D(q)) for p,q in j["asks"]]
        assert min(len(b),len(s))>=20 and len(set(p for p,q in b))==len(b) and len(set(p for p,q in s))==len(s)
        assert all(p>0 and q>0 and p%tick==0 and q%lot==0 for p,q in b+s)
        # Actual Kraken bid arrays were ascending; normalize by price semantics not original order.
        b.sort(reverse=True);s.sort();assert b[0][0]<s[0][0]
        assert 0<=x["server_time_age_ms"]<=5000
        recv=dt.datetime.fromisoformat(x["received_utc"]);decision_ns=(int(recv.timestamp())//60+1)*60*10**9
        assert decision_ns>int(recv.timestamp()*10**9)
        cases[a]={"bids":b,"asks":s,"decision_ns":decision_ns}
    return cases
def direct(levels,q):
    left=F(q);out=[]
    for px,qty in levels:
        fill=min(left,F(qty))
        if fill:out.append((fill,F(px)));left-=fill
        if not left:break
    return out,left
def case(a,b,s,nom):
    base,tick,lot,pp,qp=SPECS[a];v=Venue("KRSIM");iid=InstrumentId.from_str(base+"-OBS.KRSIM");c=Currency.from_str("USD");side=OrderSide.BUY if s>0 else OrderSide.SELL
    ins=CryptoPerpetual(iid,Symbol(base+"-OBS"),Currency.from_str(base),c,c,False,pp,qp,Price.from_str(str(tick)),Quantity.from_str(str(lot)),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str(str(lot)),margin_init=D("1"),margin_maint=D(".01"))
    top=b["asks"][:20] if s>0 else b["bids"][:20]
    full=b["asks"] if s>0 else b["bids"]
    mid=(b["bids"][0][0]+b["asks"][0][0])/2
    q=(D(nom)/mid).quantize(lot,rounding=ROUND_DOWN)
    cap=D(nom)*D("1.25")
    assert q>0 and q*max(p for p,z in top)*(1+FEE)<=cap
    worst=top[-1][0]
    def pf(x):return str(x.quantize(tick))
    def qf(x):return str(x.quantize(lot))
    class One(Strategy):
        def __init__(self):super().__init__(StrategyConfig());self.fills=[];self.rejected=[];self.denied=[];self.calls=0;self.oid=None;self.canceled=0
        def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
        def on_book_depth(self,data):
            self.calls+=1
            if self.calls==1:
                o=self.order_factory.limit(iid,side,Quantity.from_str(qf(q)),Price.from_str(pf(worst)),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
                self.oid=o.client_order_id;self.submit_order(o)
        def on_order_filled(self,f):
            self.fills.append((str(f.last_qty.as_decimal()),str(f.last_px.as_decimal()),str(f.commission.as_decimal()) if f.commission else "0",str(f.liquidity_side)))
        def on_order_canceled(self,f):self.canceled+=1
        def on_order_rejected(self,f):self.rejected.append(str(f.client_order_id))
        def on_order_denied(self,f):self.denied.append(str(f.reason))
    def bo(p,q,side,i):return BookOrder(side,Price.from_str(pf(p)),Quantity.from_str(qf(q)),i)
    e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
    try:
        e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(cap,c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=FEE),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
        e.add_instrument(ins)
        bids=[bo(p,q,OrderSide.BUY,i+1) for i,(p,q) in enumerate(b["bids"][:20])];asks=[bo(p,q,OrderSide.SELL,i+21) for i,(p,q) in enumerate(b["asks"][:20])]
        t=b["decision_ns"]
        depth=OrderBookDepth(iid,bids,asks,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,1,t,t)
        e.add_data([depth]);st=One();e.add_strategy(st);e.run()
        assert st.calls==1 and not st.rejected and not st.denied and st.oid is not None
        o=e.cache.order(st.oid);exp,rem=direct(top,q);expfull,remfull=direct(full,q)
        actual=[(F(q0),F(px)) for q0,px,fee,liq in st.fills]
        assert actual==exp and F(o.filled_qty.as_decimal())==F(q)-rem and F(o.leaves_qty.as_decimal())==rem
        assert str(o.status)==("CANCELED" if rem else "FILLED")
        fees=F(0);notional=F(0)
        for q0,px,fee,liq in st.fills:
            q0,px,fee=F(q0),F(px),F(fee)
            expected_fee=F(round(q0*px*F(FEE)*100),100)
            assert c.precision==2 and liq=="TAKER" and fee==expected_fee
            fees+=fee;notional+=q0*px
        position=sum((F(p.signed_qty) for p in e.cache.positions_open()),F(0))
        wallet=F(e.cache.account_for_venue(v).balance_total(c).as_decimal())
        assert position==s*(F(q)-rem) and abs(wallet-(F(cap)-fees))<=EPS
        def vwap(x):return sum((q*p for q,p in x),F(0))/sum((q for q,p in x),F(0)) if x else None
        mv=vwap(exp);mf=vwap(expfull)
        return {"asset":a,"side":s,"nominal_size_usd":nom,"requested_qty":str(q),"native_status":str(o.status),"native_fills":len(actual),"native_filled_fraction":float(1-rem/F(q)),"full_displayed_fill_fraction":float(1-remfull/F(q)),"native_cost_bps_mid":float(s*(mv/F(mid)-1)*10000) if mv is not None else None,"full_static_cost_bps_mid":float(s*(mf/F(mid)-1)*10000) if mf is not None else None,"native_fee_rate_scenario":str(FEE),"native_fee_currency_precision":2,"native_fee_cent_round_exact":True,"native_position_check":True,"native_wallet_check":True,"direct_level_path_exact":True}
    finally:e.dispose()
def main():
    books=load();rows=[];errors=[]
    for a,b in books.items():
        for s in (1,-1):
            for n in NOMINALS:
                try:rows.append(case(a,b,s,n))
                except Exception as e:errors.append({"asset":a,"side":s,"size":n,"type":type(e).__name__,"detail":str(e)[:200]})
    j={"status":"L1_ACTUAL_KRAKEN_NATIVE_CURRENT_BOOK_IOC" if not errors else "L1_NATIVE_DIFFERENTIAL_HOLD","planned_cases":16,"matched_cases":len(rows),"error_count":len(errors),"errors":errors,"cases":rows,"actual_native_orders":len(rows),"actual_native_fill_events":sum(x["native_fills"] for x in rows),"partial_cases":sum(0<x["native_filled_fraction"]<1 for x in rows),"no_fill_cases":sum(x["native_filled_fraction"]==0 for x in rows),"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Fresh official raw book snapshot sorted by price, top20 actual levels, single local virtual IOC from known prior received snapshot at virtual minute; full static visible-depth reference also computed. Actual native simulation not venue fill, native USD currency 2 decimal cent rounding independently exact, no claim Kraken historical account fee rounding, no historical queue/impact, no stress of hidden liquidity or historical fees."}
    (P/"native-kraken-current-book-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(j["status"],j["matched_cases"],j["error_count"],j["actual_native_fill_events"],j["partial_cases"],j["no_fill_cases"])
    if errors:print(errors)
    if errors:raise SystemExit(2)
if __name__=="__main__":main()
