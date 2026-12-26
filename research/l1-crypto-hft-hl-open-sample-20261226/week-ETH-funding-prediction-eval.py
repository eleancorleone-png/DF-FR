"""Historical evaluation of provider-recorded next-hour estimates, strictly before nominal hour.
CryptoHFTData, Hyperliquid Perpetuals sample, CC BY-NC 4.0:
https://huggingface.co/datasets/cryptohftdata/hyperliquid-perps-top10
Official hourly payment mechanics:
https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding
No explicit next_funding_time: target mapping inferred from hourly convention, not a verified field.
"""
import json,hashlib,datetime as dt,bisect
from pathlib import Path
from decimal import Decimal as D
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
def load_verified(path,kind,manifest):
    pins={x["kind"]:x for x in json.loads((P/manifest).read_bytes())}
    raw=(P/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[kind]["sha256"];return raw
load_verified("week-ETH-mark_price.parquet","week_mark","week-ETH-funding-acquisition.json")
raw=load_verified("official-funding-ETH-week.json","funding","week-ETH-funding-acquisition.json")
m=pq.read_table(P/"week-ETH-mark_price.parquet",columns=["received_time","event_time","funding_rate","next_funding_time","symbol"]).to_pydict()
T=m["received_time"];assert T==sorted(T) and set(m["symbol"])=={"ETH"}
assert all(x is None for x in m["next_funding_time"])
fund=sorted(json.loads(raw),key=lambda x:int(x["time"]));assert len(fund)==168
H=3600*10**9; M=60*10**9
assert all(int(x["time"])*10**6%H<10**9 for x in fund)
assert all((int(b["time"])//3600000-int(a["time"])//3600000)==1 for a,b in zip(fund,fund[1:]))
private=[];summ=[]
for lead in [1,5,15,30]:
    rows=[];missing=0
    for k in range(1,len(fund)):
        f,prev=fund[k],fund[k-1];target=int(f["time"])*10**6//H*H;cut=target-lead*M
        j=bisect.bisect_left(T,cut)-1
        if j<0 or T[j]<target-H or cut-T[j]>2*M or m["funding_rate"][j] is None:
            missing+=1;continue
        event=int(m["event_time"][j])*10**6
        if not(target-H<=event<cut and cut-event<=2*M and int(prev["time"])*10**6<cut):
            missing+=1;continue
        y=D(f["fundingRate"]);p=D(m["funding_rate"][j]);b=D(prev["fundingRate"])
        rows.append(dict(day=dt.datetime.fromtimestamp(target/1e9,dt.timezone.utc).date().isoformat(),target=target,recv=T[j],actual=str(y),estimate=str(p),last=str(b),ep=abs(p-y),eb=abs(b-y),e0=abs(y-D("0.0000125"))))
    def agg(group):
        n=len(group);return dict(n=n,estimate_mae=float(sum(x["ep"] for x in group)/n),lag_payment_mae=float(sum(x["eb"] for x in group)/n),fixed_interest_mae=float(sum(x["e0"] for x in group)/n),estimate_beats_lag=sum(x["ep"]<x["eb"] for x in group),estimate_beats_fixed=sum(x["ep"]<x["e0"] for x in group))
    days=sorted({r["day"] for r in rows})
    summ.append(dict(lead_minutes=lead,missing=missing,**agg(rows),daily=[dict(day=d,**agg([r for r in rows if r["day"]==d])) for d in days]))
    private.extend(dict(lead=lead,**{k:str(v) if isinstance(v,D) else v for k,v in row.items()}) for row in rows)
(P/"week-ETH-funding-prediction-private.json").write_text(json.dumps(private,sort_keys=True))
print(json.dumps(dict(status="L1_HISTORICAL_PROVIDER_FUNDING_ESTIMATE_ALIGNMENT",provider_snapshot_rows=len(T),official_payments=len(fund),lead_results=summ,explicit_target_timestamp_present=False,scope="Single available nonrepresentative historical week; provider describes field as next hourly payment estimate; inferred alignment, collector receipt and event time strictly before nominal boundary; no actual prospective prediction, strategy, trading or account data. Baseline lag payment assumes historical publication availability; not verified. CC BY-NC 4.0.",raw_rows_public=0,real_orders=0),indent=2,sort_keys=True))
