"""Development-only delayed-label online adaptation, fixed forgetting factors.
No target quote/order; the already frozen prospective forecast remains unchanged."""
import json,sqlite3,hashlib,datetime as dt
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
db=sqlite3.connect((P/"btc-year-funding-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
btc=db.execute("select distinct ts_ms,rate from settlement where ts_ms<1780272000000 order by ts_ms").fetchall();db.close()
raw=(P/"eth-funding-development-api.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="862e7b8b649e71e8f3ce39e8ae458f5dc0dee58c3d72a66830c2ac72d0235f27"
eth=[(int(x["fundingTime"]),x["fundingRate"]) for x in json.loads(raw)]
CUT=int(dt.datetime(2026,3,1,tzinfo=dt.timezone.utc).timestamp())*1000
def run(rows):
    t=np.array([x[0] for x in rows],dtype=np.int64);y=np.array([float(x[1])*1e4 for x in rows])
    assert len(y)==546 and all(abs(b-a-8*3600000)<1000 for a,b in zip(t,t[1:]))
    def f(i):
        past=y[i-6:i-1]
        return np.array([1.,y[i-2],past.mean(),past.std(),y[i-2]-y[i-3]])
    X=np.array([f(i) for i in range(6,len(y))]);Y=y[6:];T=t[6:]
    cut=int(np.searchsorted(T,CUT));end_train=cut-1 # labels through decision index cut-2 inclusive
    A=X[:end_train];z=Y[:end_train]
    P0=np.linalg.inv(A.T@A+np.diag([1e-6,1.,1.,1.,1.]))
    w0=P0@(A.T@z)
    states={1.0:(P0.copy(),w0.copy()),.99:(P0.copy(),w0.copy())}
    predictions=[];last_updated=end_train-1
    for i in range(cut,len(Y)):
        # Both feature availability and update labels use exactly two-event lag.
        allowed=i-2
        while last_updated<allowed:
            last_updated+=1
            a=X[last_updated];b=Y[last_updated]
            for lam,(cov,w) in states.items():
                u=cov@a;denom=lam+a@u;assert denom>0
                k=u/denom;w=w+k*(b-a@w)
                cov=(cov-np.outer(k,a@cov))/lam
                cov=(cov+cov.T)/2
                assert np.isfinite(w).all() and np.isfinite(cov).all()
                states[lam]=(cov,w)
        assert last_updated<=i-2
        preds={"static":float(X[i]@w0),"persistence":float(X[i][1]),"rls_no_forgetting":float(X[i]@states[1.0][1]),"rls_099":float(X[i]@states[.99][1])}
        predictions.append(dict(t=int(T[i]),y=float(Y[i]),p=preds))
    return predictions
out=[]
for symbol,rows in (("BTCUSDT",btc),("ETHUSDT",eth)):
    pr=run(rows)
    for m in (3,4,5):
        r=[v for v in pr if dt.datetime.fromtimestamp(v["t"]/1000,dt.timezone.utc).month==m]
        stats={}
        for k in ("static","persistence","rls_no_forgetting","rls_099"):
            e=np.array([v["p"][k]-v["y"] for v in r]);stats[k]=dict(mae=float(np.mean(abs(e))),rmse=float(np.sqrt(np.mean(e**2))))
        out.append(dict(asset=symbol,month=m,events=len(r),stats=stats))
(P/"funding-online-adaptation-private.json").write_text(json.dumps(out,sort_keys=True,indent=2))
summary={}
for k in ("persistence","rls_no_forgetting","rls_099"):
    summary[k]=dict(mae_better_asset_months=sum(x["stats"][k]["mae"]<x["stats"]["static"]["mae"] for x in out),rmse_better_asset_months=sum(x["stats"][k]["rmse"]<x["stats"]["static"]["rmse"] for x in out),mean_relative_mae_to_static=round(float(np.mean([x["stats"][k]["mae"]/x["stats"]["static"]["mae"] for x in out])),6))
print(json.dumps(dict(status="L1_DELAYED_LABEL_ONLINE_FUNDING_DEVELOPMENT",asset_months=len(out),actual_observations=sum(x["events"] for x in out),comparison=summary,real_orders=0,raw_rows_public=0,scope="Retrospective same-venue two-instrument development data, two-event settlement delay enforced for both features and label updates; fixed RLS forgetting factors; not independent future performance or prior prospective forecast revision."),sort_keys=True,indent=2))
