"""Exploratory time-split liquidity covariate test on source mark-price variance, no trading.
CryptoHFTData CC BY-NC 4.0, pinned week. UTC hours; prior mark/book observations and next-hour mark RV target. Source already explored, not independent formal holdout.
"""
from pathlib import Path
from decimal import Decimal as D
import numpy as np,hashlib,json,datetime as dt
P=Path(__file__).resolve().parent
raw=(P/"week-account-bridge-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="df2198bf3ac3a1e43714855dc7decb2bc55f6ffac92440da887ab44b6efb1c81"
sched=json.loads(raw)["schedule"];M=60*10**9;H=60*M
assert len(sched)==10080
marks={r["decision_ns"]:float(r["mark"]["mark"]) for r in sched if r["mark"] is not None}
liq={}
for r in sched:
    if not r["book_available"]:continue
    b=r["book"];t=r["decision_ns"];assert b["received_ns"]<t and b["event_ns"]<t
    asks=[(D(p),D(q)) for p,q in b["asks"]];bids=[(D(p),D(q)) for p,q in b["bids"]]
    mid=(asks[0][0]+bids[0][0])/2;spread=(asks[0][0]-bids[0][0])/mid
    depth=sum(p*q for p,q in asks+bids)
    if spread>0 and depth>0:liq[t]=(float(spread),float(depth))
def rv(t): # previous 60 minute mark returns; require all 61 values
    x=[marks.get(z) for z in range(t-H,t+1,M)]
    if any(z is None for z in x):return None
    v=np.diff(np.log(x));return float(v@v)
eps=1e-12
obs=[];missing=0
for t in range(sched[0]["decision_ns"]//H*H+2*H,sched[-1]["decision_ns"],H):
    a,b=rv(t),rv(t+H);L=[liq.get(z) for z in range(t-H+M,t+1,M)]
    if a is None or b is None or any(z is None for z in L):missing+=1;continue
    obs.append((t,a,b,float(np.median([x[0] for x in L])),float(np.median([x[1] for x in L]))))
# Fixed first four UTC days vs final three; labels ending beyond boundary excluded from training.
boundary=int(dt.datetime(2026,12,7,tzinfo=dt.timezone.utc).timestamp()*1e9)
train=[x for x in obs if x[0]+H<=boundary];test=[x for x in obs if x[0]>=boundary]
assert train and test and max(x[0]+H for x in train)<=min(x[0] for x in test)
def design(rows,book):
    return np.array([[np.log(x[1]+eps),*([np.log(x[3]),np.log(x[4])] if book else [])] for x in rows])
def fit(book):
    X=design(train,book);Y=np.log(np.array([x[2] for x in train])+eps);mu=X.mean(axis=0);sd=X.std(axis=0);assert np.all(sd>0)
    Z=(X-mu)/sd;b=np.linalg.solve(Z.T@Z+np.eye(Z.shape[1])*10,Z.T@(Y-Y.mean()))
    Xtest=(design(test,book)-mu)/sd
    return np.exp(Y.mean()+Xtest@b)
y=np.array([max(x[2],eps) for x in test]);pred={"lagged_mark_variance":np.array([max(x[1],eps) for x in test]),"ridge_lag_only":fit(False),"ridge_lag_plus_book":fit(True)}
def score(q,mask):
    a=y[mask];b=np.maximum(q[mask],eps);r=a/b
    return dict(n=len(a),qlike=float(np.mean(r-np.log(r)-1)),mae=float(np.mean(np.abs(a-b))))
dates=[dt.datetime.fromtimestamp(x[0]/1e9,dt.timezone.utc).date().isoformat() for x in test]
result=[]
for name,q in pred.items():
    result.append(dict(model=name,overall=score(q,np.ones(len(test),dtype=bool)),daily=[dict(day=d,**score(q,np.array([x==d for x in dates]))) for d in sorted(set(dates))]))
print(json.dumps(dict(status="L1_EXPLORATORY_MARK_VARIANCE_BOOK_COVARIATE_TRANSFER",training_hours=len(train),later_hours=len(test),missing_hour_pairs=missing,results=result,raw_rows_public=0,real_orders=0,scope="Fixed 4/3 UTC day split, ridge alpha=10, same source and previously explored week, mark proxy variance not tradable return, no independent holdout or evidence of profit. Feature uses strictly prior received book and mark; missing hours rejected, no model tuning on later partition."),sort_keys=True,indent=2))
