"""Exact arithmetic reference for one fixed effective minute-workload candidate, both fee arms."""
import hashlib,zipfile,io,csv,json,sqlite3,datetime as dt,math
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent;H=3600000;M=60000
LO=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp())*1000
HI=int(dt.datetime(2026,4,1,tzinfo=dt.timezone.utc).timestamp())*1000
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
def main():
    manifest=json.loads((P/"minute-panel-private-manifest.json").read_text());data={"klines":{},"markPriceKlines":{}}
    for x in manifest:
        raw=(P/(x["kind"]+f'-BTCUSDT-1m-{x["month"]}.zip')).read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                t=int(r["open_time"]);assert t not in data[x["kind"]];data[x["kind"]][t]=D(r["open"])
    times=sorted(data["klines"]);assert times==list(range(LO,HI,M)) and set(times)==set(data["markPriceKlines"])
    db=ro("year-private.sqlite");hours={t:D(c) for t,c in db.execute("select ts_ms,close from bar where symbol='BTCUSDT' and ts_ms<?",(HI,))};db.close()
    db=ro("btc-year-funding-private.sqlite");fund={t:(D(r),D(p)) for t,r,p in db.execute("select distinct ts_ms,rate,associated_mark from settlement where ts_ms>=? and ts_ms<?",(LO,HI))};db.close()
    schedule=sorted([(t,1) for t in times]+[(t,0) for t in fund]);end=times[-1]
    reference=json.loads((P/"minute-fast-load-private-results.json").read_text());idx=0;f,l,k=reference["candidate_parameters"][idx];assert f=="trend"
    counts=0;maxret=D(0);maxdd=D(0);active=0
    with localcontext() as ctx:
        ctx.prec=55
        for arm,cost in enumerate((D(".0005"),D(".0025"))):
            cash=peak=D(1000);pos=dd=D(0);cf=F(1000);pf=F(0);orders=0
            for t,kind in schedule:
                if kind==0:
                    r,m=fund[t];flow=-pos*m*r;cash+=flow;cf+=-pf*F(m)*F(r)
                else:
                    m=data["markPriceKlines"][t]
                    if (t%H==0 and (t//H)%8!=0) or t==end:
                        px=data["klines"][t];signal=False if t==end else hours[t-2*H]/hours[t-(2+l)*H]-1>D(str(k))
                        target=(D(100)*int(signal)/px).quantize(D(".000001"),rounding=ROUND_DOWN)
                        q=target-pos;v=q*px;fee=abs(v)*cost
                        cash-=v+fee;pos+=q;orders+=int(q!=0);cf-=F(v)+F(fee);pf+=F(q)
                e=cash+pos*m;peak=max(peak,e);dd=max(dd,(peak-e)/peak)
                assert abs(F(e)-(cf+pf*F(m)))<F("1e-30");counts+=1
            assert pos==0
            er=abs(cash/1000-1-D(str(reference["returns"][arm][idx])));ed=abs(dd-D(str(reference["drawdowns"][arm][idx])))
            assert er<D("1e-8") and ed<D("1e-8") and orders==reference["virtual_order_counts"][arm][idx]
            maxret=max(maxret,er);maxdd=max(maxdd,ed);active+=orders
    assert active>0
    print(json.dumps(dict(status="L1_MINUTE_FAST_EXACT_OVERLAP",fixed_effective_candidates=1,fee_arms=2,events_per_arm=len(schedule),independent_event_checks=counts,virtual_quantity_changes=active,max_return_abs_error=str(maxret),max_drawdown_abs_error=str(maxdd),real_orders=0,raw_rows_public=0,scope="Exact Decimal/Fraction recomputation of one predetermined effective candidate, both stress fees, same actual minute price and funding proxies; does not validate all points, actual fills or formal M7/M8."),sort_keys=True,indent=2))
if __name__=="__main__":main()
