"""Scoped official PF_XBTUSD absolute funding adapter and dated fee evidence.
No venue order endpoint, no account data, no claim historically exact fills or fee qualification."""
import datetime as dt, hashlib,json,sqlite3,statistics,math
from decimal import Decimal as D,getcontext,ROUND_FLOOR
from fractions import Fraction as F
from pathlib import Path
getcontext().prec=44
P=Path(__file__).resolve().parent
H=3600000
START=int(dt.datetime(2026,12,19,tzinfo=dt.timezone.utc).timestamp()*1000)
END=START+168*H
PINS={"funding":"7414ce444770df74ee84a6084f129142fa0853ece4a4ac5774da3a2ff9600495","trade":"5ae333e81d5a109aa75870e16003e77842441917826e06c5804711ac9f00547f","mark":"d84997eb84a1bee58139e64f994c58e367eeeb2489bd70dbc89b10efe36e0153","spot":"2686ff2f8e11a54ef05b5bef603d52e14c5c2cd13b8f5e8e4428c327b95e7581"}
FEE_DATE=dt.date(2026,7,9)
MARKET="KRAKEN_LINEAR_PF_XBTUSD"
def utc_date(ms):return dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc).date()
def load():
    ds={}
    for k,h in PINS.items():
        name="kraken-pf-xbt-funding-private.json" if k=="funding" else f"kraken-pf-xbt-{k}-week-private.json"
        raw=(P/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        ds[k]=json.loads(raw,parse_float=D)
    assert ds["funding"]["result"]=="success"
    f={int(dt.datetime.fromisoformat(x["timestamp"].replace("Z","+00:00")).timestamp()*1000):x for x in ds["funding"]["rates"]}
    assert len(f)==len(ds["funding"]["rates"])
    t=list(range(START,END,H));assert all(i in f for i in t)
    c={}
    for k in ("trade","mark","spot"):
        assert ds[k]["more_candles"] is False
        a=ds[k]["candles"];assert [x["time"] for x in a]==t
        for x in a:
            o,h,l,cl=map(D,(x["open"],x["high"],x["low"],x["close"]))
            assert 0<l<=min(o,cl)<=max(o,cl)<=h
        c[k]={x["time"]:x for x in a}
    return f,c,t
def published_fee(market,ms,declared_aop,rolling_futures,rolling_spot,has_special=False):
    # This is explicitly the documented post-July-9 Tier 1 schedule for a narrow
    # declared virtual account, not an inferred actual historic account tier.
    if market!=MARKET or utc_date(ms)<=FEE_DATE or declared_aop>=D(20000) or rolling_futures>=D(5000000) or rolling_spot>=D(2500) or declared_aop<0 or min(rolling_futures,rolling_spot)<0 or has_special:
        raise ValueError("FEE_SCOPE_UNKNOWN")
    return D("0.0005")
def absolute_funding(market,source,rate,signed_qty,minutes):
    if market!=MARKET or source!="OFFICIAL_ABSOLUTE_RATE" or not rate.is_finite() or not signed_qty.is_finite() or not isinstance(minutes,int) or not 0<=minutes<=60:
        raise ValueError("FUNDING_SCOPE_UNKNOWN")
    return -signed_qty*rate*D(minutes)/D(60)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def post(db,case,i,k,payload):
    b=canonical(payload);old=db.execute("select payload from events where caseid=? and idx=? and kind=?",(case,i,k)).fetchone()
    if old:
        if old[0]!=b:raise ValueError("IMMUTABLE_EVENT_CONFLICT")
        return False
    db.execute("insert into events values(?,?,?,?)",(case,i,k,b));return True
def run(f,c,t,db):
    results=[];new=dup=checks=0
    for cap in (D(1000),D(10000)):
      for policy in ("fixed_long_flat","static_long","cash"):
        case=f"{cap}-{policy}";cash=cap;qty=D(0);gross=total_fee=total_funding=turnover=D(0)
        # Per-period target fixed independent of price direction/rates.
        initial_q=(cap*D(".1")/D(c["trade"][t[0]]["open"])/D(".0001")).to_integral_value(rounding=ROUND_FLOOR)*D(".0001")
        assert initial_q>0
        prior=D(c["trade"][t[0]]["open"]);peak=cap;dd=D(0);mins={D(".005"):cap,D(".01"):cap};norders=0
        fc=positive=negative=0
        f_cash=F(cap);f_qty=F(0);f_gross=F(0);f_fee=F(0);f_funding=F(0);f_prior=F(prior)
        for k,i in enumerate(t):
            op=D(c["trade"][i]["open"]);mark=D(c["mark"][i]["close"]);low=D(c["mark"][i]["low"])
            gross+=qty*(op-prior);f_gross+=f_qty*(F(op)-f_prior)
            target=initial_q if policy=="static_long" or (policy=="fixed_long_flat" and k%12<6) else D(0)
            if k==len(t)-1:target=D(0) # terminal flat at final hourly open, no future-known price
            delta=target-qty
            if delta:
                fee=published_fee(MARKET,i,cash+qty*op,turnover,D(0))*abs(delta)*op
                fdelta=F(target)-f_qty;ff=F(".0005")*abs(fdelta)*F(op)
                assert abs(fee-D(ff.numerator)/D(ff.denominator))<D("1e-30")
                cash-=delta*op+fee;total_fee+=fee;turnover+=abs(delta)*op
                f_cash-=fdelta*F(op)+ff;f_fee+=ff;f_qty=F(target)
                qty=target;norders+=1
                if post(db,case,i,"TRADE_PROXY",{"qty":str(delta),"price":str(op),"fee":str(fee),"policy":policy}):new+=1
                else:dup+=1
                checks+=1
            gross+=qty*(mark-op);f_gross+=f_qty*(F(mark)-F(op))
            rate=D(f[i]["fundingRate"])
            # Published absolute rate, not relative rate times a guessed mark.
            value=absolute_funding(MARKET,"OFFICIAL_ABSOLUTE_RATE",rate,qty,60)
            fv=-f_qty*F(rate)
            assert abs(value-D(fv.numerator)/D(fv.denominator))<D("1e-30");checks+=1
            cash+=value;total_funding+=value;f_cash+=fv;f_funding+=fv
            if qty:
                fc+=1;positive+=value>0;negative+=value<0
            if post(db,case,i,"FUNDING_PERIOD",{"rate":str(rate),"qty":str(qty),"minutes":60,"amount":str(value),"source":"ABSOLUTE_FIELD"}):new+=1
            else:dup+=1
            # Observed adverse hourly mark with full-period funding posted at hour close:
            # diagnostic envelope only, not causal intrahour liquidation sequence.
            equity=cash+qty*mark
            independent=F(cap)+f_gross-f_fee+f_funding
            assert abs(F(equity)-independent)<F("1e-25") and abs(F(equity)-(f_cash+f_qty*F(mark)))<F("1e-25")
            checks+=2
            assert equity>0 and qty*mark<=equity
            for mm in mins:
                mins[mm]=min(mins[mm],cash+qty*low-mm*qty*low)
            peak=max(peak,equity);dd=max(dd,(peak-equity)/peak)
            prior=mark;f_prior=F(mark)
        assert qty==0 and abs(cash-(cap+gross-total_fee+total_funding))<D("1e-25")
        results.append({"capital":str(cap),"policy":policy,"virtual_trade_proxies":norders,"active_funding_periods":fc,"positive_cash_funding_periods":positive,"negative_cash_funding_periods":negative,"gross_return":float(gross/cap),"fee_return":float(total_fee/cap),"funding_return":float(total_funding/cap),"net_return":float((cash-cap)/cap),"sampled_mark_drawdown":float(dd),"minimum_adverse_current_mm_surplus_fraction":float(mins[D(".005")]/cap),"minimum_adverse_older_mm_stress_surplus_fraction":float(mins[D(".01")]/cap)})
    return results,new,dup,checks
def main():
    f,c,t=load();p=P/"kraken-week-ledger-private.sqlite";assert not p.exists()
    db=sqlite3.connect(p);db.execute("create table events(caseid text,idx integer,kind text,payload text,primary key(caseid,idx,kind))")
    with db:a,n,d,checks=run(f,c,t,db)
    with db:b,n2,d2,checks2=run(f,c,t,db)
    assert a==b and n2==0 and d2==n and d==0
    controls=0
    for v in [(MARKET,START-H*24*190,D(1000),D(0),D(0),False),("OTHER",START,D(1000),D(0),D(0),False),(MARKET,START,D(20000),D(0),D(0),False),(MARKET,START,D(1000),D(5000000),D(0),False),(MARKET,START,D(1000),D(0),D(2500),False),(MARKET,START,D(1000),D(0),D(0),True)]:
        try:published_fee(*v)
        except ValueError:controls+=1
        else:raise AssertionError("fee unknown accepted")
    r=D(f[t[0]]["fundingRate"]);assert r.is_finite()
    partial=0
    for rate in [r,-r,D(0)]:
        for qty in [D(".01"),D("-.01"),D(0)]:
            for minutes in [0,15,30,60]:
                actual=absolute_funding(MARKET,"OFFICIAL_ABSOLUTE_RATE",rate,qty,minutes)
                expect=-F(qty)*F(rate)*F(minutes,60)
                assert abs(F(actual)-expect)<F("1e-29");partial+=1
    for source,minutes in [("RELATIVE_MARK_GUESS",60),("OFFICIAL_ABSOLUTE_RATE",61)]:
        try:absolute_funding(MARKET,source,r,D(".01"),minutes)
        except ValueError:controls+=1
        else:raise AssertionError("wrong funding source/time accepted")
    first=db.execute("select caseid,idx,kind,payload from events order by caseid,idx,kind limit 1").fetchone()
    try:
        with db:post(db,first[0],first[1],first[2],{"conflict":True})
    except ValueError:controls+=1
    else:raise AssertionError("conflict accepted")
    assert db.execute("select count(*) from events").fetchone()==(n,)
    db.close()
    ts=sorted(f);gaps=[(b-a)//H-1 for a,b in zip(ts,ts[1:]) if b-a!=H]
    errors=[abs(D(f[i]["fundingRate"])/D(f[i]["relativeFundingRate"])/D(c["spot"][i]["open"])-1)*10000 for i in t if D(f[i]["relativeFundingRate"])!=0]
    j={"status":"L1_ACTUAL_OFFICIAL_ABSOLUTE_FUNDING_AND_DATED_FEE_PROXY","actual_source_pins":PINS,"historical_funding_rows":len(f),"nonhour_intervals":len(gaps),"missing_hours_from_observed_span":sum(gaps),"trade_mark_spot_week_hours":len(t),"funding_week_hours":len(t),"implied_reference_vs_spot_open_median_bps":float(statistics.median(errors)),"max_bps":float(max(errors)),"virtual_cases":len(a),"actual_unique_ledger_events":n,"reopen_new":n2,"reopen_duplicates":d2,"independent_fraction_checks":checks,"partial_signed_cases":partial,"rejected_controls":controls,"results":a,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Official absolute funding field and dated published Tier1 fee schedule in declared no-other-qualification virtual scope. Actual hourly trade open and mark/spot samples; historical funding applicability timestamp and actual publication availability not independently established, current/older maintenance stress only, no actual fill, market impact, account fee or true historical liquidation. M3/M4 scoped evidence, M5 full HOLD."}
    (P/"kraken-funding-fee-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2));print(j["status"],j["actual_unique_ledger_events"],j["independent_fraction_checks"],j["reopen_duplicates"],j["rejected_controls"],j["missing_hours_from_observed_span"])
if __name__=="__main__":main()
