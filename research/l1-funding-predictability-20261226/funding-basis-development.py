"""Matched same-venue reference-basis covariate test for funding-rate forecasts.
Original development domain only, no executable basis or strategy recommendation.
"""
import json,zipfile,io,csv,hashlib,sqlite3,datetime as dt,math
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
P=Path(__file__).resolve().parent;H=3600000;cut=1780272000000
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
def load():
    m=json.loads((P/"spot-basis-development-manifest.json").read_text());assert len(m)==6 and all(x["status"]=="VERIFIED" for x in m)
    spot={}
    for x in m:
        name=f'BTCUSDT-1h-{x["month"]}.zip'
        f=(P.parent/"df-fr-binance-windows-private"/name) if x["access"]=="EXISTING" else P/("spot-"+name)
        raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                t=int(r[0])//1000;assert t not in spot;spot[t]=float(r[4])
    db=ro("year-private.sqlite");perp={t:float(c) for t,c in db.execute("select ts_ms,close from bar where symbol='BTCUSDT' and ts_ms<?",(cut,))};db.close()
    assert set(spot)==set(perp)
    basis={t:math.log(perp[t]/spot[t]) for t in spot}
    db=ro("btc-year-funding-private.sqlite");fund=db.execute("select distinct ts_ms,rate from settlement where ts_ms<? order by ts_ms",(cut,)).fetchall();db.close()
    return basis,fund
def main():
    basis,fund=load();rates=np.array([float(x[1]) for x in fund]);times=np.array([x[0] for x in fund])
    X=[];Z=[];Y=[];T=[]
    for i in range(6,len(rates)):
        # Same conservative information horizon as funding t-2; spot/perp bars closed 1h before that bucket.
        t=(times[i-2]//H)*H-2*H
        if not all(t-j*H in basis for j in range(6)):continue
        base=[rates[i-2],np.mean(rates[i-6:i-1]),np.std(rates[i-6:i-1]),rates[i-2]-rates[i-3]]
        aug=base+[basis[t],np.mean([basis[t-j*H] for j in range(6)])]
        X.append(base);Z.append(aug);Y.append(rates[i]);T.append(times[i])
    X,Z,Y,T=map(np.array,(X,Z,Y,T))
    def ts(m):return int(dt.datetime(2026,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
    out=[]
    for m in (3,4,5):
        tr=T<ts(m);te=(T>=ts(m))&(T<ts(m+1))
        stats={}
        for name,A in (("funding_only",X),("funding_plus_basis",Z)):
            model=make_pipeline(StandardScaler(),Ridge(alpha=1.0)).fit(A[tr],Y[tr]);p=model.predict(A[te]);e=p-Y[te]
            stats[name]=dict(mae=float(np.mean(abs(e))),rmse=float(np.sqrt(np.mean(e**2))))
        out.append(dict(month=m,observations=int(sum(te)),scores=stats))
    (P/"funding-basis-development-private.json").write_text(json.dumps(out,sort_keys=True,indent=2))
    print(json.dumps(dict(status="L1_FUNDING_BASIS_COVARIATE_DEVELOPMENT",aligned_hours=len(basis),month_folds=len(out),test_within_development_events=sum(r["observations"] for r in out),augmented_mae_better_months=sum(r["scores"]["funding_plus_basis"]["mae"]<r["scores"]["funding_only"]["mae"] for r in out),augmented_rmse_better_months=sum(r["scores"]["funding_plus_basis"]["rmse"]<r["scores"]["funding_only"]["rmse"] for r in out),relative_mean_fold_mae_to_funding_only=round(float(np.mean([r["scores"]["funding_plus_basis"]["mae"]/r["scores"]["funding_only"]["mae"] for r in out])),6),real_orders=0,raw_rows_public=0,scope="Hourly trade-close reference basis, not executable spread; conservative t-2 funding horizon, within original development data, one fixed Ridge benchmark. No outside confirmation, trading or strategy admission.",reference="https://arxiv.org/abs/2310.11771"),sort_keys=True,indent=2))
if __name__=="__main__":main()
