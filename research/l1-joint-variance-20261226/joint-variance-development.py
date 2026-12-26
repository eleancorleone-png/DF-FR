"""Coherent two-asset covariance proxy forecast, original development interval only.
No portfolio allocation, trade signal, or strategy eligibility."""
import json,sqlite3,math,datetime as dt
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;CUT=1780272000000
db=sqlite3.connect((P/"year-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
series={}
for symbol in ("BTCUSDT","ETHUSDT"):
    rows=db.execute("select ts_ms,open,close from bar where symbol=? and ts_ms<? order by ts_ms",(symbol,CUT)).fetchall()
    t=np.array([x[0] for x in rows]);p=np.array([[float(x[1]),float(x[2])] for x in rows]);assert len(t)==4368 and (np.diff(t)==3600000).all() and (p>0).all()
    series[symbol]=(t,np.log(p[:,1]/p[:,0]))
db.close()
assert np.array_equal(series["BTCUSDT"][0],series["ETHUSDT"][0])
ts=series["BTCUSDT"][0].reshape(-1,24)[:,0]
r=np.stack([series[s][1] for s in ("BTCUSDT","ETHUSDT")],axis=1).reshape(-1,24,2)
cov=np.einsum("dhi,dhj->dij",r,r)
E=np.eye(2)*1e-12
def loss(y,h):
    # Same fixed ridge to ensure positive definite; common terms cancel in comparison.
    mat=h+E;obs=y+E
    assert np.linalg.eigvalsh(mat).min()>0
    return float(np.linalg.slogdet(mat)[1]+np.trace(np.linalg.solve(mat,obs)))
def features(a,i):
    history=a[:i-1];week=a[i-8:i-1]
    return [history.mean(axis=0),week.mean(axis=0)]
for i in (8,50,100,180):
    modified=cov.copy();modified[i-1:]*=3
    assert all(np.array_equal(a,b) for a,b in zip(features(cov,i),features(modified,i)))
folds=[]
for m in (3,4,5):
    first=int(dt.datetime(2026,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
    last=int(dt.datetime(2026,m+1,1,tzinfo=dt.timezone.utc).timestamp())*1000
    rows=[]
    for i in np.flatnonzero((ts>=first)&(ts<last)):
        base,week=features(cov,i);diag=np.diag(np.diag(week))
        for x in (base,week,diag):assert np.allclose(x,x.T) and np.linalg.eigvalsh(x+E).min()>0
        y=cov[i]
        rows.append([loss(y,base),loss(y,week),loss(y,diag),np.sum((y-base)**2),np.sum((y-week)**2),np.sum((y-diag)**2)])
    v=np.array(rows);folds.append(dict(month=m,N=len(v),week_vs_prior_matrix_loss=float(np.mean(v[:,1]-v[:,0])),week_vs_diag_matrix_loss=float(np.mean(v[:,1]-v[:,2])),week_vs_prior_frobenius=float(np.mean(v[:,4]-v[:,3])),week_vs_diag_frobenius=float(np.mean(v[:,4]-v[:,5]))))
(P/"joint-variance-development-private.json").write_text(json.dumps(folds,indent=2,sort_keys=True))
out={k:dict(better_months=sum(x[k]<0 for x in folds),mean_fold_delta=round(float(np.mean([x[k] for x in folds])),12)) for k in ("week_vs_prior_matrix_loss","week_vs_diag_matrix_loss","week_vs_prior_frobenius","week_vs_diag_frobenius")}
print(json.dumps(dict(status="L1_JOINT_COVARIANCE_DEVELOPMENT",months=len(folds),paired_days=sum(x["N"] for x in folds),future_mutations=4,comparison=out,real_orders=0,raw_rows_public=0,scope="Two-asset daily covariance proxy from actual hourly open-close return products with one-day availability gap, positive-definite regularization fixed; same market/time, correlated observations and development only, not a portfolio or trading recommendation. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))
