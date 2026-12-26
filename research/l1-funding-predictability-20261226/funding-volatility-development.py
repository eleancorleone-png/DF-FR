"""Development-only test of lagged funding covariates for a daily variance proxy.
Fixed feature families and time splits, no trading strategy or live prediction.
"""
import sqlite3,datetime as dt,json,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import GammaRegressor
P=Path(__file__).resolve().parent;CUT=1780272000000
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
db=ro("year-private.sqlite");g=defaultdict(list)
for t,o,c in db.execute("select ts_ms,open,close from bar where symbol='BTCUSDT' and ts_ms<? order by ts_ms",(CUT,)):
    g[t//86400000].append((t,float(o),float(c)))
db.close()
rv={}
for day,r in g.items():
    assert len(r)==24 and [t for t,_,_ in r]==[day*86400000+j*3600000 for j in range(24)]
    rv[day]=math.fsum(math.log(c/o)**2 for _,o,c in r)
db=ro("btc-year-funding-private.sqlite");fund=defaultdict(list)
for t,r in db.execute("select distinct ts_ms,rate from settlement where ts_ms<? order by ts_ms",(CUT,)):fund[t//86400000].append(float(r))
db.close()
assert set(rv)==set(fund) and all(len(x)==3 for x in fund.values()) and all(x>0 for x in rv.values())
def feats(day,R,F):
    days=range(day-8,day-1)
    base=[math.log(R[day-2]),math.log(math.fsum(R[t] for t in days)/7)]
    past=[r for t in days for r in F[t]]
    # Fixed signed and absolute rates, same past-week time window.
    return base,base+[math.fsum(past)/len(past),math.fsum(abs(r) for r in past)/len(past)]
days=sorted(rv);ds=days[8:];x=[];z=[];y=[]
for d in ds:
    a,b=feats(d,rv,fund);x.append(a);z.append(b);y.append(rv[d])
x=np.array(x);z=np.array(z);y=np.array(y);T=np.array(ds)
for d in (ds[0],ds[len(ds)//2],ds[-1]):
    r2={k:v if k<=d-2 else v*111 for k,v in rv.items()}
    f2={k:v if k<=d-2 else [10]*len(v) for k,v in fund.items()}
    assert feats(d,rv,fund)==feats(d,r2,f2)
def epoch(y,m):return int(dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp())//86400
def qlike(y,h):
    v=y/h;return np.mean(v-np.log(v)-1)
folds=[]
for m in (3,4,5):
    tr=T<epoch(2026,m);te=(T>=epoch(2026,m))&(T<epoch(2026,m+1))
    assert tr.any() and te.any()
    scores={}
    for label,d in (("variance_only",x),("variance_plus_funding",z)):
        model=make_pipeline(StandardScaler(),GammaRegressor(alpha=1.0,max_iter=500,tol=1e-9)).fit(d[tr],y[tr]);p=model.predict(d[te])
        assert (p>0).all()
        scores[label]={"qlike":float(qlike(y[te],p)),"rmse":float(np.sqrt(np.mean((y[te]-p)**2)))}
    h=np.exp(x[te,1]);scores["lag_week"]={"qlike":float(qlike(y[te],h)),"rmse":float(np.sqrt(np.mean((y[te]-h)**2)))}
    folds.append(dict(month=m,days=int(sum(te)),scores=scores))
(P/"funding-volatility-development-private.json").write_text(json.dumps(folds,sort_keys=True,indent=2))
comparison={}
for base in ("variance_only","lag_week"):
    comparison[base]={k+"_better_months":sum(f["scores"]["variance_plus_funding"][k]<f["scores"][base][k] for f in folds) for k in ("qlike","rmse")}
    comparison[base].update({k+"_mean_fold_delta":round(float(np.mean([f["scores"]["variance_plus_funding"][k]-f["scores"][base][k] for f in folds])),10) for k in ("qlike","rmse")})
print(json.dumps(dict(status="L1_FUNDING_COVARIATE_VARIANCE_DEVELOPMENT",months=len(folds),days=sum(f["days"] for f in folds),future_mutation_controls=3,comparison=comparison,real_orders=0,raw_rows_public=0,scope="Previously exposed development interval only, BTC daily sum of squared hourly open-close moves, funding features exclude immediately previous day, one fixed GammaRegressor configuration. Not a HAR replication, actual risk control, or independent forecast.",reference="https://www.sciencedirect.com/science/article/pii/S0927539826000939"),sort_keys=True,indent=2))
