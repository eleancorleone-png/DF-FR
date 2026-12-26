"""Retrospective probability baseline; no orders, signals for live markets, or asset recommendations."""
import csv,io,zipfile,json,hashlib
from pathlib import Path
import numpy as np
import sklearn
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss,log_loss
P=Path(__file__).resolve().parent
MONTHS=("2026-01","2026-04","2026-07","2026-10","2026-11")
ASSETS=("BTC","ETH")
def read(m,a):
    if m=="2026-11": f=P.parent/"df-fr-binance-official-private"/f"spot-{a}-1h-Nov.zip"; ck=f.with_suffix(".CHECKSUM")
    else: f=P/f"{a}USDT-1h-{m}.zip";ck=Path(str(f)+".CHECKSUM")
    raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==ck.read_text().split()[0]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert len(z.namelist())==1 and z.testzip() is None
        rows=list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
    t=np.array([int(r[0]) for r in rows],dtype="int64");assert (np.diff(t)==3600*10**6).all()
    p=np.array([[float(r[1]),float(r[4])] for r in rows]);assert np.isfinite(p).all() and (p>0).all()
    return t,p
def feat(p,t):
    # At decision t, only closes at t-2 or older. Excludes even the immediately preceding close.
    e=t-2;c=np.log(p[:,1])
    return [c[e]-c[e-h] for h in (1,6,24,48)]+[np.std(np.diff(c[e-24:e+1]))]
def rows(m,a):
    ts,p=read(m,a);ix=range(50,len(p));X=np.array([feat(p,t) for t in ix])
    y=(p[50:,1]>p[50:,0]).astype(int)
    for j in (50,len(p)//2,len(p)-1):
        altered=p.copy();altered[j-1:]*=2
        assert np.array_equal(feat(p,j),feat(altered,j))
    return X,y,ts[50:]
def fit(X,y):
    return make_pipeline(StandardScaler(),LogisticRegression(C=1.0,solver="lbfgs",max_iter=500,random_state=17)).fit(X,y)
def main():
    data={(m,a):rows(m,a) for m in MONTHS for a in ASSETS};folds=[]
    for j,m in enumerate(MONTHS[1:],1):
        train=[data[k,a] for k in MONTHS[:j] for a in ASSETS]
        test=[data[m,a] for a in ASSETS]
        assert max(t.max() for _,_,t in train)<min(t.min() for _,_,t in test)
        X=np.concatenate([x for x,_,_ in train]);y=np.concatenate([y for _,y,_ in train]);XT=np.concatenate([x for x,_,_ in test]);YT=np.concatenate([y for _,y,_ in test])
        model=fit(X,y)
        shuffled=fit(X,np.random.default_rng(6100+j).permutation(y))
        probs={"constant_half":np.full(len(YT),.5),"prior_frequency":np.full(len(YT),y.mean()),"logistic":model.predict_proba(XT)[:,1],"label_permuted":shuffled.predict_proba(XT)[:,1]}
        scores={}
        for name,pr in probs.items():
            b=float(brier_score_loss(YT,pr));ll=float(log_loss(YT,pr))
            assert abs(b-np.mean((np.array(pr)-YT)**2))<1e-14
            scores[name]=dict(brier=b,logloss=ll)
        folds.append(dict(month=m,train_rows=len(y),test_rows=len(YT),scores=scores))
    (P/"direction-forecast-private.json").write_text(json.dumps(folds,indent=2,sort_keys=True))
    summary={}
    for name in ("constant_half","logistic","label_permuted"):
        summary[name]={metric+"_better_folds":sum(f["scores"][name][metric]<f["scores"]["prior_frequency"][metric] for f in folds) for metric in ("brier","logloss")}
        summary[name].update({metric+"_mean_fold_delta":round(float(np.mean([f["scores"][name][metric]-f["scores"]["prior_frequency"][metric] for f in folds])),8) for metric in ("brier","logloss")})
    print(json.dumps(dict(status="L1_HISTORICAL_PROBABILITY_DIAGNOSTIC",numpy=np.__version__,sklearn=sklearn.__version__,test_periods=len(folds),test_rows=sum(f["test_rows"] for f in folds),suffix_mutation_controls=30,summary=summary,real_orders=0,limitations="Previously explored windows, four correlated month blocks, hourly direction label, fixed features and one model configuration; no independent confirmation, reliable continuous prediction, execution or economic significance. Brier and log loss compare probability forecasts, not separate calibration quality.",references=["https://scikit-learn.org/1.8/modules/model_evaluation.html","https://scikit-learn.org/stable/modules/cross_validation.html"]),sort_keys=True,indent=2))
if __name__=="__main__":main()

