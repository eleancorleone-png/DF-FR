"""Development-only funding-rate point forecast, with conservative two-event lag.
No estimate of future live price, no portfolio/trading recommendation.
"""
import json,sqlite3,datetime as dt
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
P=Path(__file__).resolve().parent
db=sqlite3.connect((P/"btc-year-funding-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
# Restrict to the original development interval; do not read strategy validation/test dates.
cut=1780272000000
r=db.execute("select distinct ts_ms,rate from settlement where ts_ms<? order by ts_ms",(cut,)).fetchall();db.close()
assert len(r)==546 and all(abs(b[0]-a[0]-8*3600000)<1000 for a,b in zip(r,r[1:]))
times=np.array([x[0] for x in r]);rates=np.array([float(x[1]) for x in r]);assert np.isfinite(rates).all()
def feature(z,i):return np.array([z[i-2],np.mean(z[i-6:i-1]),np.std(z[i-6:i-1]),z[i-2]-z[i-3]])
X=np.array([feature(rates,i) for i in range(6,len(r))]);y=rates[6:];T=times[6:]
for i in (6,100,200,300,400,545):
    alt=rates.copy();alt[i-1:]+=123;assert np.array_equal(feature(rates,i),feature(alt,i))
def ts(y,m):return int(dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
fold=[]
for m in (3,4,5):
    lo,hi=ts(2026,m),ts(2026,m+1)
    tr=T<lo;te=(T>=lo)&(T<hi)
    assert tr.any() and te.any() and T[tr].max()<T[te].min()
    model=make_pipeline(StandardScaler(),Ridge(alpha=1.0)).fit(X[tr],y[tr])
    q={"prior_mean":np.full(sum(te),y[tr].mean()),"lag_two_persistence":X[te,0],"ridge":model.predict(X[te])}
    scores={}
    for k,v in q.items():
        e=v-y[te];scores[k]=dict(mae=float(np.mean(abs(e))),rmse=float(np.sqrt(np.mean(e**2))),same_sign=float(np.mean(np.sign(v)==np.sign(y[te]))))
    fold.append(dict(month=m,observations=int(sum(te)),scores=scores))
(P/"funding-predictability-development-private.json").write_text(json.dumps(fold,indent=2,sort_keys=True))
out={}
for k in ("lag_two_persistence","ridge"):
    out[k]=dict(mae_better_months=sum(x["scores"][k]["mae"]<x["scores"]["prior_mean"]["mae"] for x in fold),rmse_better_months=sum(x["scores"][k]["rmse"]<x["scores"]["prior_mean"]["rmse"] for x in fold),sign_accuracy_better_months=sum(x["scores"][k]["same_sign"]>x["scores"]["prior_mean"]["same_sign"] for x in fold),relative_mean_fold_mae_to_prior=round(float(np.mean([x["scores"][k]["mae"]/x["scores"]["prior_mean"]["mae"] for x in fold])),6))
print(json.dumps(dict(status="L1_FUNDING_RATE_DEVELOPMENT_FORECAST",source_events=len(r),test_within_development_events=sum(x["observations"] for x in fold),month_folds=len(fold),future_feature_mutation_controls=6,summary=out,real_orders=0,raw_rows_public=0,validation_or_strategy_test_accessed=False,scope="Conservative t-2 settlement availability proxy, retrospective development only, not actual funding quote, contract execution or independent forecast. Ridge is a simple benchmark not DAR replication.",references=["https://doi.org/10.2139/ssrn.5576424","https://arxiv.org/abs/2310.11771"]),sort_keys=True,indent=2))
