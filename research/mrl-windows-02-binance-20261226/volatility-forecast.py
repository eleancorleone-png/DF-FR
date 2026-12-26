"""Daily variance-proxy forecast diagnostic, HAR-inspired short horizons, no trade decisions."""
import importlib.util,json
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import GammaRegressor
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("directions",P/"direction-forecast.py")
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
def features(rv,t):
    # Exclude immediately prior full day as a conservative availability gap.
    old=rv[t-8:t-1]
    assert len(old)==7
    return np.log([old[-1],old.mean()])
def load(m,a):
    ts,p=d.read(m,a)
    assert len(p)%24==0 and (ts[::24]%(86400*10**6)==0).all()
    rv=np.square(np.log(p[:,1]/p[:,0])).reshape(-1,24).sum(axis=1)
    assert (rv>0).all()
    X=np.array([features(rv,t) for t in range(8,len(rv))])
    for t in (8,len(rv)//2,len(rv)-1):
        altered=rv.copy();altered[t-1:]*=10
        assert np.array_equal(features(rv,t),features(altered,t))
    return X,rv[8:],ts[::24][8:]
def qlike(y,p):
    z=y/p
    a=z-np.log(z)-1
    assert np.isfinite(a).all() and (a>=-1e-12).all()
    return float(a.mean())
def main():
    data={(m,a):load(m,a) for m in d.MONTHS for a in d.ASSETS}
    folds=[]
    for j,m in enumerate(d.MONTHS[1:],1):
        train=[data[k,a] for k in d.MONTHS[:j] for a in d.ASSETS]
        test=[data[m,a] for a in d.ASSETS]
        assert max(t.max() for _,_,t in train)<min(t.min() for _,_,t in test)
        X=np.concatenate([x for x,_,_ in train]);y=np.concatenate([y for _,y,_ in train]);XT=np.concatenate([x for x,_,_ in test]);YT=np.concatenate([y for _,y,_ in test])
        # Per-asset prior-period mean excludes test month; same information cap for all methods.
        prior=np.concatenate([np.full(len(data[m,a][1]),np.concatenate([data[k,a][1] for k in d.MONTHS[:j]]).mean()) for a in d.ASSETS])
        model=make_pipeline(StandardScaler(),GammaRegressor(alpha=1.0,max_iter=500,tol=1e-9)).fit(X,y)
        probs={"prior_mean":prior,"lag_daily":np.exp(XT[:,0]),"lag_week":np.exp(XT[:,1]),"gamma":model.predict(XT)}
        assert qlike(YT,YT)<1e-12
        scores={n:dict(qlike=qlike(YT,p),rmse=float(np.sqrt(np.mean((YT-p)**2)))) for n,p in probs.items()}
        folds.append(dict(month=m,training_days=len(y),test_days=len(YT),scores=scores))
    (P/"volatility-forecast-private.json").write_text(json.dumps(folds,indent=2,sort_keys=True))
    summary={}
    for name in ("lag_daily","lag_week","gamma"):
        summary[name]={metric+"_better_folds":sum(f["scores"][name][metric]<f["scores"]["prior_mean"][metric] for f in folds) for metric in ("qlike","rmse")}
        summary[name].update({metric+"_mean_fold_delta":round(float(np.mean([f["scores"][name][metric]-f["scores"]["prior_mean"][metric] for f in folds])),10) for metric in ("qlike","rmse")})
    print(json.dumps(dict(status="L1_HISTORICAL_VARIANCE_PROXY_DIAGNOSTIC",periods=len(folds),asset_day_observations=sum(f["test_days"] for f in folds),suffix_mutation_controls=30,summary=summary,real_orders=0,limitations="Daily sum of squared hourly open-to-close log moves excludes gaps and is only a variance proxy. Four previously explored month blocks, correlated assets, conservative one-day gap; short-horizon inspiration rather than exact HAR-RV, no independent validation or claim of risk control.",references=["https://doi.org/10.1093/jjfinec/nbp001","https://public.econ.duke.edu/~ap172/Patton_vol_proxies_JoE_2011.pdf"]),indent=2,sort_keys=True))
if __name__=="__main__":main()

