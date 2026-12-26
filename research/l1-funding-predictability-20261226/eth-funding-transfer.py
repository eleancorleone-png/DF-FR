"""Same-venue cross-instrument funding forecast transfer; original development dates only."""
import json,hashlib,sqlite3,datetime as dt
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
P=Path(__file__).resolve().parent
meta=json.loads((P/"eth-funding-development-summary.json").read_text());assert meta["all_exact"] and meta["exact_rate_time_matches"]==meta["api_events"]
raw=(P/"eth-funding-development-api.json").read_bytes()
api=next(x for x in meta["source_files"] if x.get("kind")=="api");assert hashlib.sha256(raw).hexdigest()==api["sha256"]
eth=[(int(x["fundingTime"]),float(x["fundingRate"])) for x in json.loads(raw)]
db=sqlite3.connect((P/"btc-year-funding-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
btc=[(t,float(r)) for t,r in db.execute("select distinct ts_ms,rate from settlement where ts_ms<1780272000000 order by ts_ms")];db.close()
def make(r):
    assert all(abs(b[0]-a[0]-8*3600000)<1000 for a,b in zip(r,r[1:]))
    y=np.array([x[1] for x in r]);t=np.array([x[0] for x in r]);assert np.isfinite(y).all()
    def f(z,i):return np.array([z[i-2],np.mean(z[i-6:i-1]),np.std(z[i-6:i-1]),z[i-2]-z[i-3]])
    for i in (6,len(y)//2,len(y)-1):
        alt=y.copy();alt[i-1:]+=7;assert np.array_equal(f(y,i),f(alt,i))
    return np.array([f(y,i) for i in range(6,len(y))]),y[6:],t[6:]
def ts(m):return int(dt.datetime(2026,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
XB,YB,TB=make(btc);XE,YE,TE=make(eth);cut=ts(3)
def fit(X,Y,T):return make_pipeline(StandardScaler(),Ridge(alpha=1.0)).fit(X[T<cut],Y[T<cut])
mb=fit(XB,YB,TB);me=fit(XE,YE,TE);prior=float(YE[TE<cut].mean());fold=[]
for m in (3,4,5):
    q=(TE>=ts(m))&(TE<ts(m+1));y=YE[q]
    preds={"eth_prior_mean":np.full(sum(q),prior),"eth_lag_two":XE[q,0],"btc_fixed_transfer":mb.predict(XE[q]),"eth_fixed_local":me.predict(XE[q])}
    stats={k:dict(mae=float(np.mean(abs(v-y))),rmse=float(np.sqrt(np.mean((v-y)**2)))) for k,v in preds.items()}
    fold.append(dict(month=m,events=int(sum(q)),stats=stats))
(P/"eth-funding-transfer-private.json").write_text(json.dumps(fold,sort_keys=True,indent=2))
out={}
for k in ("btc_fixed_transfer","eth_fixed_local"):
    for base in ("eth_prior_mean","eth_lag_two"):
        out[k+"_vs_"+base]=dict(mae_better_months=sum(x["stats"][k]["mae"]<x["stats"][base]["mae"] for x in fold),rmse_better_months=sum(x["stats"][k]["rmse"]<x["stats"][base]["rmse"] for x in fold),relative_mean_fold_mae=round(float(np.mean([x["stats"][k]["mae"]/x["stats"][base]["mae"] for x in fold])),6))
print(json.dumps(dict(status="L1_FUNDING_CROSS_INSTRUMENT_DEVELOPMENT_TRANSFER",btc_events=len(btc),eth_events=len(eth),test_months=len(fold),eth_test_events=sum(x["events"] for x in fold),future_mutation_controls=6,summary=out,real_orders=0,raw_rows_public=0,scope="Fixed BTC-trained model applied to ETH and local fixed ETH baseline, same venue and overlapping dates; cross-asset dependence and development-only selection preclude independent scientific claim. No trading."),sort_keys=True,indent=2))
