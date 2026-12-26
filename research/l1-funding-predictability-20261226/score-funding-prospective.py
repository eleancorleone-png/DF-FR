"""Score single frozen regular funding event using actual official response only."""
import argparse,datetime as dt,json,hashlib,math
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
PIN="c520b0d979861761fcb34cfa2ba6d8de74f676898100dea40e56d388a27d0104"
def score(f,rows,now):
    target=int(dt.datetime.fromisoformat(f["target_bucket_start_utc"]).timestamp())*1000
    assert dt.datetime.fromisoformat(f["frozen_at_utc"]).timestamp()*1000<target
    if now<target+300000:raise ValueError("TARGET_NOT_PAST")
    candidates=[r for r in rows if r["symbol"]=="BTCUSDT" and target<=int(r["fundingTime"])<target+300000 and r.get("rateType","Regular")=="Regular"]
    if len(candidates)!=1:raise ValueError("TARGET_NOT_UNIQUE_OR_MISSING")
    y=D(candidates[0]["fundingRate"])
    assert y.is_finite()
    return dict(actual=str(y),abs_errors={k:str(abs(D(str(v))-y)) for k,v in f["predictions"].items()})
def main(source):
    raw=(P/"funding-20261226-1600-private-forecast.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    f=json.loads(raw);actual=Path(source).read_bytes();rows=json.loads(actual);assert isinstance(rows,list)
    r=score(f,rows,int(dt.datetime.now(dt.timezone.utc).timestamp()*1000));es={k:D(v) for k,v in r["abs_errors"].items()}
    r.update(source_sha256=hashlib.sha256(actual).hexdigest(),forecast_sha256=PIN)
    out=P/"funding-20261226-1600-private-outcome.json"
    with out.open("x") as h:json.dump(r,h,sort_keys=True)
    print(json.dumps(dict(status="ONE_PROSPECTIVE_FUNDING_OBSERVATION_SCORED",target=f["target_bucket_start_utc"],forecast_sha256=PIN,source_sha256=r["source_sha256"],ridge_absolute_error_below_prior=es["ridge"]<es["prior_mean"],ridge_absolute_error_below_persistence=es["ridge"]<es["lag_two_persistence"],persistence_absolute_error_below_prior=es["lag_two_persistence"]<es["prior_mean"],raw_rows_public=0,real_orders=0,scope="Single future observation scored with previously frozen point forecasts, no predictor efficacy or trading claim."),sort_keys=True,indent=2))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");main(a.parse_args().source)
