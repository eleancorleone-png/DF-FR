"""Fixed L1 two-asset relative-value proxy research. No order interfaces or credentials."""
import hashlib, json, math, statistics
from pathlib import Path
from decimal import Decimal as D, getcontext
import pandas as pd
getcontext().prec=38
P=Path(__file__).resolve().parent
H=3600000
ASSETS=("BTC","ETH")
N=8760
PERIODS={"earlier":(30*24,180*24),"later":(180*24,365*24)}
COSTS=("0","0.00045","0.001")
POLICIES=("cash","relative_reversion","opposite_same_timing","static_spread","static_two_long")
SOURCE={"funding_1h.parquet":"ab785aca3b60b565f8c4ed3d63c9e205d7a0b9dcab38695928105cfb3dc0f0ff","ohlcv_1h.parquet":"f5507a1ceb8bc00305d41e8294488c29bfa06566a9f0f2149399a7fedbed040c"}
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dec(x): return D(str(x))
def load():
    for k,v in SOURCE.items():assert h(P/k)==v
    c=pd.read_parquet(P/"ohlcv_1h.parquet");f=pd.read_parquet(P/"funding_1h.parquet")
    ds=[];offset=0
    start=int(pd.Timestamp("2025-11-01T00:00:00Z").timestamp()*1000)
    expected=list(range(start,start+N*H,H))
    for a in ASSETS:
        cc=c[c.coin==a].sort_values("open_time_ms");ff=f[f.coin==a].sort_values("time_ms")
        assert len(cc)==len(ff)==N and cc.open_time_ms.tolist()==expected and (ff.time_ms//H*H).tolist()==expected
        offset=max(offset,int((ff.time_ms%H).max()))
        assert not cc[["open","high","low","close","volume"]].isna().any().any()
        assert not ff.funding_rate.isna().any()
        rows=[]
        for x,y in zip(cc.itertuples(),ff.itertuples()):
            op,hi,lo,cl,v,fr=map(dec,[x.open,x.high,x.low,x.close,x.volume,y.funding_rate])
            assert D(0)<lo<=min(op,cl)<=max(op,cl)<=hi and v>=0 and fr.is_finite()
            rows.append((op,cl,v,fr))
        ds.append(rows)
    return ds,offset
def signals(ds):
    lograt=[];valid=[]
    for day in range(365):
        a,b=ds;idx=(day+1)*24-1
        lograt.append(math.log(float(b[idx][1]/a[idx][1])))
        valid.append(all(a[i][2]>0 and b[i][2]>0 for i in range(day*24,(day+1)*24)))
    z={}
    for day in range(30,365):
        hist=lograt[day-30:day]
        if all(valid[day-30:day]):
            sd=statistics.pstdev(hist)
            if sd>0:z[day]=(hist[-1]-statistics.mean(hist))/sd
    return z,valid
def schedule(z,start,end):
    """Decision uses completed prior days only. Both relative-value arms share this event schedule."""
    state=0;entry=None;entry_sign=None;out={}
    for day in range(start//24,end//24):
        s=z.get(day)
        if state:
            if s is None or abs(s)<=.5 or s*entry_sign<=0 or day-entry>=7:
                out[day*24]=("exit",0);state=0;entry=None;entry_sign=None
        elif s is not None and abs(s)>=2:
            state=(-1 if s>0 else 1);entry=day;entry_sign=1 if s>0 else -1
            out[day*24]=("enter",state)
    return out
def run(ds,start,end,policy,cost,z,valid,detail=False):
    initial=D(10000);cash=initial;qty=[D(0),D(0)]
    prev=[ds[a][start-1][1] for a in range(2)]
    gross=fees=funding=turnover=D(0)
    peak=initial;dd=D(0);minimum=initial;active=0;entries=exits=legs=checks=0;events=[];navs=[];max_gross_entry=D(0)
    plan=schedule(z,start,end)
    def trade(new,prices,at,kind):
        nonlocal cash,fees,turnover,qty,legs
        for a in range(2):
            delta=new[a]-qty[a]
            if delta:
                notional=abs(delta)*prices[a];fee=notional*cost
                cash-=delta*prices[a]+fee;fees+=fee;turnover+=notional;legs+=1
                events.append((at,kind,a,str(delta),str(prices[a]),str(fee)))
        qty=list(new)
    for i in range(start,end):
        op=[ds[a][i][0] for a in range(2)]
        cl=[ds[a][i][1] for a in range(2)]
        # Opening gap P&L and funding, priority explicitly modeled prior to any same-hour change.
        gross+=sum(qty[a]*(op[a]-prev[a]) for a in range(2))
        paid=-sum(qty[a]*prev[a]*ds[a][i][3] for a in range(2))
        cash+=paid;funding+=paid
        if policy in ("relative_reversion","opposite_same_timing") and i in plan:
            opkind,s=plan[i]
            if opkind=="exit":
                assert any(qty);trade([D(0),D(0)],op,i,"exit");exits+=1
            else:
                assert not any(qty)
                if policy=="opposite_same_timing":s=-s
                equity=cash
                assert equity>0
                # At entry each leg is 25% of pre-fee equity; no leverage expansion.
                notional=equity/D(4);new=[-D(s)*notional/op[0],D(s)*notional/op[1]]
                assert abs(sum(new[a]*op[a] for a in range(2)))<D("1e-29")
                max_gross_entry=max(max_gross_entry,sum(abs(new[a])*op[a] for a in range(2))/equity)
                trade(new,op,i,"entry");entries+=1
        elif i==start and policy in ("static_spread","static_two_long"):
            n=initial/D(4)
            new=[(-n if policy=="static_spread" else n)/op[0],n/op[1]]
            max_gross_entry=max(max_gross_entry,sum(abs(new[a])*op[a] for a in range(2))/initial)
            trade(new,op,i,"entry");entries+=1
        if any(qty):active+=1
        gross+=sum(qty[a]*(cl[a]-op[a]) for a in range(2))
        if i==end-1 and any(qty):
            trade([D(0),D(0)],cl,i,"terminal_close");exits+=1
        nav=cash+sum(qty[a]*cl[a] for a in range(2))
        implied=initial+gross+funding-fees
        assert abs(nav-implied)<D("1e-25")
        assert nav>0
        checks+=1;peak=max(peak,nav);dd=max(dd,(peak-nav)/peak);minimum=min(minimum,nav)
        navs.append(str(nav))
        prev=cl
    assert not any(qty) and entries==exits
    assert abs(cash-(initial+gross+funding-fees))<D("1e-25")
    return {"net_return":float((cash-initial)/initial),"gross_return":float(gross/initial),"funding_return":float(funding/initial),"fees_over_initial":float(fees/initial),"turnover_over_initial":float(turnover/initial),"sampled_hourly_drawdown":float(dd),"minimum_nav":float(minimum),"entries":entries,"exits":exits,"leg_changes":legs,"active_hours":active,"max_entry_gross_ratio":float(max_gross_entry),"account_checks":checks,"economic_path_sha256":hashlib.sha256(json.dumps([events,navs],separators=(",",":")).encode()).hexdigest()}
def main():
    ds,offset=load();z,valid=signals(ds)
    out=[]
    for period,(start,end) in PERIODS.items():
        for cost in COSTS:
            for policy in POLICIES:
                a=run(ds,start,end,policy,D(cost),z,valid)
                b=run(ds,start,end,policy,D(cost),z,valid)
                assert a==b
                out.append({"period":period,"fee_per_leg":cost,"policy":policy,**a})
    # No causal or formal eligibility claim: source reused in distinct retrospective exploratory hypothesis.
    s={"status":"L1_ACTUAL_RELATIVE_VALUE_PROXY","source_sha256":SOURCE,"source_hour_count":N*2,"funding_hour_count":N*2,"funding_nominal_hour_max_offset_ms":offset,"invalid_signal_days":sum(not x for x in valid),"available_daily_signals":len(z),"cases":len(out),"exact_repeats":len(out),"total_account_checks_first_pass":sum(x["account_checks"] for x in out),"results":out,"qualified_strategies":0,"real_orders":0,"raw_rows_public":0,"attribution":"Hyperliquid OHLCV sample by TikTape (tiktape.xyz); source market data Hyperliquid. CC BY 4.0.","scope":"Historical hourly close mark and open-price proxy only; funding at nominal hour with prior close proxy and fixed priority, fixed fee scenarios. Not native execution, true oracle settlement, historic fee, liquidity, margin or continuous risk. Source already used for other explorations; later segment retrospective, not held-out confirmatory."}
    (P/"pair-proxy-summary.json").write_text(json.dumps(s,sort_keys=True,indent=2))
    print(s["status"],s["cases"],s["total_account_checks_first_pass"],s["invalid_signal_days"],s["available_daily_signals"])
    for x in out:
        if x["fee_per_leg"]=="0.00045":print(x["period"],x["policy"],round(x["net_return"],5),round(x["sampled_hourly_drawdown"],5),x["entries"],round(x["turnover_over_initial"],3))
if __name__=="__main__":main()
