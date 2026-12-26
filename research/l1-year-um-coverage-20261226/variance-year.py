"""Frozen short-horizon variance proxy transfer to USD-M hourly price archive.
No position choice or order generation. Daily UTC proxy; gap-aware, one-day availability gap.
"""
import sqlite3,datetime as dt,json,math
from pathlib import Path
from collections import defaultdict
P=Path(__file__).resolve().parent
CUT=dt.date(2026,6,1)
END=dt.date(2026,12,1)
def calc(rv,t):
    prior=[v for day,v in rv.items() if day<=t-dt.timedelta(days=2)]
    lag=[t-dt.timedelta(days=i) for i in range(8,1,-1)]
    if any(day not in rv for day in lag) or not prior:return None
    return math.fsum(prior)/len(prior),math.fsum(rv[day] for day in lag)/7
def qlike(y,p):
    r=y/p;return r-math.log(r)-1
def main():
    db=sqlite3.connect((P/"year-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    allout=[];rejected=0;controls=0
    for symbol in ("BTCUSDT","ETHUSDT"):
        groups=defaultdict(list)
        for ts,o,c in db.execute("select ts_ms,open,close from bar where symbol=? order by ts_ms",(symbol,)):
            day=dt.datetime.fromtimestamp(ts/1000,dt.timezone.utc).date()
            groups[day].append((ts,float(o),float(c)))
        rv={}
        for day,rows in groups.items():
            t0=int(dt.datetime.combine(day,dt.time(),dt.timezone.utc).timestamp())*1000
            if [x[0] for x in rows]!=[t0+i*3600000 for i in range(24)]:continue
            x=math.fsum(math.log(c/o)**2 for _,o,c in rows)
            if x>0:rv[day]=x
        t=CUT
        while t<END:
            if t not in rv or (p:=calc(rv,t)) is None:rejected+=1;t+=dt.timedelta(days=1);continue
            assert all(x>0 for x in p)
            altered={k:(v if k<=t-dt.timedelta(days=2) else v*1000) for k,v in rv.items()}
            assert calc(altered,t)==p;controls+=1
            y=rv[t];a,b=p
            allout.append(dict(symbol=symbol,month=str(t)[:7],day=str(t),loss_prior=qlike(y,a),loss_week=qlike(y,b),sq_prior=(y-a)**2,sq_week=(y-b)**2))
            t+=dt.timedelta(days=1)
    db.close()
    (P/"variance-year-private.json").write_text(json.dumps(allout,sort_keys=True,indent=2))
    monthly=defaultdict(list)
    for x in allout:monthly[x["month"]].append(x)
    # Pool asset days within common month, do not treat as independent.
    delta=[];sdelta=[]
    for k,r in sorted(monthly.items()):
        delta.append(math.fsum(x["loss_week"]-x["loss_prior"] for x in r)/len(r))
        sdelta.append(math.sqrt(math.fsum(x["sq_week"] for x in r)/len(r))-math.sqrt(math.fsum(x["sq_prior"] for x in r)/len(r)))
    assert len(allout)==controls
    print(json.dumps(dict(status="L1_YEAR_TRANSFER_VARIANCE_PROXY",test_asset_days=len(allout),excluded_asset_days=rejected,month_blocks=len(monthly),week_better_qlike_months=sum(x<0 for x in delta),week_better_rmse_months=sum(x<0 for x in sdelta),mean_qlike_month_delta=round(math.fsum(delta)/len(delta),10) if delta else None,mean_rmse_month_delta=round(math.fsum(sdelta)/len(sdelta),10) if sdelta else None,future_mutation_controls=controls,real_orders=0,raw_rows_public=0,scope="USD-M trade price candle proxy, no mark/funding/book qualification; retrospective time split, some calendar/underlying assets shared with prior spot experiments; no independent prospective claim.",attribution="Binance Vision, CC BY-NC-SA 4.0"),sort_keys=True,indent=2))
if __name__=="__main__":main()
