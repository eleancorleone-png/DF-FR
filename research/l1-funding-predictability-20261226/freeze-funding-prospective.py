"""Pre-target point forecast of one official funding-rate observation, not an order or price signal."""
import json,hashlib,datetime as dt,sqlite3,os
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
P=Path(__file__).resolve().parent
target=dt.datetime(2026,12,26,16,tzinfo=dt.timezone.utc)
now=dt.datetime.now(dt.timezone.utc);assert now<target-dt.timedelta(hours=8)
meta=json.loads((P/"funding-prospective-acquisition.json").read_bytes());raw=(P/"funding-prospective-input-20261226.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
j=json.loads(raw);bucket=lambda t:int(t)//(8*3600000);target_bucket=bucket(int(target.timestamp())*1000)
hist={bucket(x["fundingTime"]):float(x["fundingRate"]) for x in j if x["symbol"]=="BTCUSDT"}
assert len(hist)==len(j) and max(hist)==target_bucket-2
latest=np.array([hist[i] for i in range(target_bucket-6,target_bucket-1)])
assert len(latest)==5 and np.isfinite(latest).all()
db=sqlite3.connect((P/"btc-year-funding-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
train=np.array([float(x[0]) for x in db.execute("select distinct ts_ms,rate from settlement where ts_ms<? order by ts_ms",(1780272000000,)).fetchall() for x in [(x[1],)]])
db.close()
assert len(train)==546 and np.isfinite(train).all()
def features(rates,i):
    return [rates[i-2],np.mean(rates[i-6:i-1]),np.std(rates[i-6:i-1]),rates[i-2]-rates[i-3]]
X=np.array([features(train,i) for i in range(6,len(train))]);y=train[6:]
model=make_pipeline(StandardScaler(),Ridge(alpha=1.0)).fit(X,y)
feat=[latest[-1],latest.mean(),latest.std(),latest[-1]-latest[-2]]
pred=dict(prior_mean=float(y.mean()),lag_two_persistence=float(latest[-1]),ridge=float(model.predict([feat])[0]))
assert all(np.isfinite(v) for v in pred.values())
private=dict(schema="DF_FR_FUNDING_PROSPECTIVE_V1",target_bucket_start_utc=target.isoformat(),frozen_at_utc=now.isoformat(),latest_known_bucket=dt.datetime.fromtimestamp((target_bucket-2)*8*3600,dt.timezone.utc).isoformat(),source_sha256=meta["sha256"],train_events=len(train),predictions=pred,score="absolute error and squared error of official regular funding rate at target settlement bucket",real_orders=0)
payload=json.dumps(private,sort_keys=True,separators=(",",":")).encode()
p=P/"funding-20261226-1600-private-forecast.json"
with p.open("xb") as h:h.write(payload);h.flush();os.fsync(h.fileno())
print(json.dumps(dict(status="FROZEN_BEFORE_TARGET",target_bucket_start_utc=private["target_bucket_start_utc"],frozen_at_utc=private["frozen_at_utc"],latest_known_bucket=private["latest_known_bucket"],training_events=len(train),source_sha256=meta["sha256"],private_forecast_sha256=hashlib.sha256(payload).hexdigest(),code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),raw_rows_public=0,real_orders=0,scope="Single future regular funding observation; no actual prediction values, trade, profit or independent efficacy claim."),sort_keys=True,indent=2))
