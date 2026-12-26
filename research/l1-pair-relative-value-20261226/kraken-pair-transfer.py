"""Price-only spot source transfer of frozen relative-value research; no borrowing or orders."""
import hashlib, json, math, statistics, datetime as dt
from decimal import Decimal as D, getcontext
from pathlib import Path
getcontext().prec=38
P=Path(__file__).resolve().parent
HASH={"XBTUSD":"1513cb107a9f1dd20ff2fec75824d7b6f9ac7273b95e085775e42748d934b062","ETHUSD":"02b2046c12d009519b5540bd81bd71d67b4ca35b670c3db69ec40c9ed48b8304"}
PERIODS={"earlier_disjoint":("2025-02-15","2025-11-01"),"overlap_venue_only":("2025-11-01","2026-11-01"),"later_disjoint":("2026-11-01","2026-12-26")}
POLICIES=("cash","relative_reversion","opposite_same_timing","static_spread","static_two_long")
COSTS=("0","0.00045","0.001")
def date(s):return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).date()
def unpack():
    dates=None;series=[]
    for pair,h in HASH.items():
        raw=(P/f"kraken-{pair}-private.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==h
        j=json.loads(raw);assert not j["error"]
        k=[x for x in j["result"] if x!="last"];assert len(k)==1
        rows=j["result"][k[0]]
        assert len(rows)==721 and dt.datetime.fromtimestamp(rows[-1][0],dt.timezone.utc).date()==date("2026-12-26")
        rr=[];days=[]
        for r in rows[:-1]:
            ts,o,hi,lo,c,vwap,v,n=r
            d=dt.datetime.fromtimestamp(ts,dt.timezone.utc).date()
            assert ts%86400==0
            o,hi,lo,c,vwap,v=map(D,(o,hi,lo,c,vwap,v))
            assert D(0)<lo<=min(o,c)<=max(o,c)<=hi and v>=0 and n>=0
            rr.append((o,c,v,n));days.append(d)
        assert all((b-a).days==1 for a,b in zip(days,days[1:]))
        if dates is not None:assert dates==days
        dates=days;series.append(rr)
    return dates,series
def schedule(series,start,end):
    z={}
    for i in range(start,end):
        if i<30:raise ValueError("Warmup not available")
        if all(series[a][j][2]>0 and series[a][j][3]>0 for a in (0,1) for j in range(i-30,i)):
            hist=[math.log(float(series[1][j][1]/series[0][j][1])) for j in range(i-30,i)]
            sd=statistics.pstdev(hist)
            if sd>0:z[i]=(hist[-1]-statistics.mean(hist))/sd
    plan={};entry=None;sign=None
    for i in range(start,end):
        s=z.get(i)
        if entry is not None:
            if s is None or abs(s)<=.5 or s*sign<=0 or i-entry>=7:
                plan[i]=("exit",0);entry=None;sign=None
        elif s is not None and abs(s)>=2:
            sign=1 if s>0 else -1;entry=i;plan[i]=("entry",-sign)
    return plan,z
def run(series,start,end,p,cost):
    plan,z=schedule(series,start,end);initial=D(10000);cash=initial;q=[D(0),D(0)];gross=fees=turnover=D(0);prev=[s[start-1][1] for s in series];peak=initial;dd=D(0);active=0;entries=exits=checks=0;episode_eq=None;episode_nets=[];changes=[]
    def txn(target,price,i,kind):
        nonlocal cash,q,fees,turnover
        for a in (0,1):
            delta=target[a]-q[a];notional=abs(delta)*price[a];f=notional*cost
            cash-=delta*price[a]+f;fees+=f;turnover+=notional
            if delta:changes.append([i,kind,a,str(delta),str(price[a]),str(f)])
        q=target[:]
    for i in range(start,end):
        op=[s[i][0] for s in series];cl=[s[i][1] for s in series]
        gross+=sum(q[a]*(op[a]-prev[a]) for a in (0,1))
        if p in ("relative_reversion","opposite_same_timing") and i in plan:
            kind,side=plan[i]
            if kind=="exit":
                assert any(q);txn([D(0),D(0)],op,i,kind);exits+=1;episode_nets.append(cash-episode_eq)
            else:
                assert not any(q);episode_eq=cash
                if p=="opposite_same_timing":side=-side
                n=cash/D(4);txn([-side*n/op[0],side*n/op[1]],op,i,kind);entries+=1
        elif i==start and p.startswith("static"):
            episode_eq=cash;n=cash/D(4);txn([(-n if p=="static_spread" else n)/op[0],n/op[1]],op,i,"entry");entries+=1
        if any(q):active+=1
        gross+=sum(q[a]*(cl[a]-op[a]) for a in (0,1))
        if i==end-1 and any(q):
            txn([D(0),D(0)],cl,i,"terminal_close");exits+=1;episode_nets.append(cash-episode_eq)
        nav=cash+sum(q[a]*cl[a] for a in (0,1))
        assert abs(nav-(initial+gross-fees))<D("1e-25")
        checks+=1;assert nav>0;peak=max(peak,nav);dd=max(dd,(peak-nav)/peak);prev=cl
    assert not any(q) and entries==exits==len(episode_nets)
    assert abs(sum(episode_nets,D(0))-(cash-initial))<D("1e-25")
    assert abs(cash-initial-gross+fees)<D("1e-25")
    return {"net_return":float((cash-initial)/initial),"gross_return":float(gross/initial),"fees_over_initial":float(fees/initial),"turnover_over_initial":float(turnover/initial),"sampled_daily_drawdown":float(dd),"entries":entries,"active_days":active,"positive_episodes":sum(x>0 for x in episode_nets),"negative_episodes":sum(x<0 for x in episode_nets),"break_even_bp":float(gross/turnover*10000) if turnover else None,"without_best_episode_additive_net":float((sum(episode_nets,D(0))-max(episode_nets,default=D(0)))/initial),"daily_identity_checks":checks,"valid_signal_days":len(z),"path_sha256":hashlib.sha256(json.dumps(changes,separators=(",",":")).encode()).hexdigest()}
def main():
    dates,series=unpack();rows=[]
    for period,(first,last) in PERIODS.items():
        start=dates.index(date(first));end=dates.index(date(last)) if date(last) in dates else len(dates)
        assert dates[end-1]==date(last)-dt.timedelta(days=1)
        for p in POLICIES:
            for f in COSTS:
                a=run(series,start,end,p,D(f));b=run(series,start,end,p,D(f));assert a==b
                rows.append({"period":period,"calendar_days":end-start,"policy":p,"fee_per_leg":f,**a})
    j={"status":"L1_ACTUAL_KRAKEN_PRICE_ONLY_RELATIVE_VALUE_TRANSFER","source_hashes":HASH,"completed_days_per_asset":len(dates),"excluded_current_incomplete_days_per_asset":1,"cases":len(rows),"exact_repeats":len(rows),"total_daily_identity_checks":sum(x["daily_identity_checks"] for x in rows),"rows":rows,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Official public spot OHLC, no short feasibility, borrowing cost or funding, fictitious friction, daily marks not actual execution. Earlier and later retrospective times nonoverlap prior sample, overlap venue arm shares broad market movement. No independent prospective qualification."}
    (P/"kraken-pair-transfer-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2))
    print(j["status"],j["cases"],j["total_daily_identity_checks"])
    for r in rows:
        if r["fee_per_leg"]=="0.00045" and r["policy"] in ("relative_reversion","opposite_same_timing"):print(r["period"],r["policy"],r["entries"],round(r["net_return"],5),round(r["break_even_bp"],2),round(r["without_best_episode_additive_net"],5))
if __name__=="__main__":main()
