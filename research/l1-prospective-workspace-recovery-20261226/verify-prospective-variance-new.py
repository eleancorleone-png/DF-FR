"""Evaluate only a completed precommitted target, retain actual values privately."""
import argparse,datetime as dt,hashlib,json,math
from pathlib import Path
PRE="a6077d9238a217d1a3bc6f5a402282a2266ce29ea20056a1b21de49cc7a15e3a"
P=Path(__file__).resolve().parent
def score(forecast,response,now):
    start=int(dt.datetime.fromisoformat(forecast["target_start_utc"]).timestamp())
    end=int(dt.datetime.fromisoformat(forecast["target_end_utc"]).timestamp())
    assert end-start==86400
    assert dt.datetime.fromisoformat(forecast["frozen_at_utc"]).timestamp()<start
    if now<end:raise ValueError("TARGET_NOT_COMPLETE")
    if response.get("error")!=[]:raise ValueError("SOURCE_ERROR")
    rows=response["result"]["XXBTZUSD"][:-1] # API last row is still open
    if any(b[0]-a[0]!=3600 for a,b in zip(rows,rows[1:])):raise ValueError("SOURCE_GAP_OR_DUPLICATE")
    g=[x for x in rows if start<=x[0]<end]
    if [x[0] for x in g]!=list(range(start,end,3600)):raise ValueError("TARGET_NOT_COMPLETE")
    p=[(float(x[1]),float(x[4])) for x in g]
    if not all(math.isfinite(v) and v>0 for row in p for v in row):raise ValueError("INVALID_PRICE")
    y=math.fsum(math.log(c/o)**2 for o,c in p)
    if y<=0:raise ValueError("QLIKE_ZERO_PROXY")
    def loss(h):
        if not math.isfinite(h) or h<=0:raise ValueError("INVALID_FORECAST")
        r=y/h;return (r-math.log(r)-1,(y-h)**2)
    a=loss(forecast["baseline_available_mean"]);b=loss(forecast["candidate_week_mean"])
    return dict(actual_proxy=y,baseline_loss=a,candidate_loss=b,rows=len(g),candidate_qlike_better=b[0]<a[0],candidate_squared_error_better=b[1]<a[1])
def main(path):
    fr=(P/"prospective-variance-20261227-private.json").read_bytes()
    assert hashlib.sha256(fr).hexdigest()==PRE
    f=json.loads(fr);raw=Path(path).read_bytes()
    result=score(f,json.loads(raw),dt.datetime.now(dt.timezone.utc).timestamp())
    private=dict(result,source_sha256=hashlib.sha256(raw).hexdigest(),forecast_sha256=PRE)
    out=P/"prospective-variance-20261227-outcome-private.json"
    with out.open("x") as h:json.dump(private,h,sort_keys=True)
    print(json.dumps(dict(status="ONE_PROSPECTIVE_OBSERVATION_SCORED",target_start_utc=f["target_start_utc"],target_end_utc=f["target_end_utc"],forecast_sha256=PRE,source_sha256=private["source_sha256"],rows=result["rows"],candidate_qlike_better=result["candidate_qlike_better"],candidate_squared_error_better=result["candidate_squared_error_better"],real_orders=0,raw_rows_public=0,scope="Single precommitted volatility proxy observation; no statistical or live trading efficacy claim."),indent=2,sort_keys=True))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");main(a.parse_args().source)

