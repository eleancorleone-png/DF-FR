"""Frozen MRL-01D retrospective benchmark. No network, orders, or raw output."""
import argparse, hashlib, json, math, random, statistics
from pathlib import Path
PIN="e36666022c57a80680acee708e83902b8c6cd3a3cc7184d836ddcfa1482ae812"
def quantile(x,p):
    x=sorted(x); h=(len(x)-1)*p; k=int(h); return x[k]+(h-k)*(x[min(k+1,len(x)-1)]-x[k])
def run(path):
    raw=Path(path).read_bytes(); assert hashlib.sha256(raw).hexdigest()==PIN
    rows=json.loads(raw)["result"]["XXBTZUSD"][:-1]; assert len(rows)==720
    assert all(b[0]-a[0]==3600 for a,b in zip(rows,rows[1:]))
    closes=[float(x[4]) for x in rows]; assert all(math.isfinite(x) and x>0 for x in closes)
    y=[None]+[abs(math.log(closes[i]/closes[i-1])) for i in range(1,len(closes))]
    errors_a=[];errors_b=[]
    for t in range(240,720):
        available=y[1:t-1]
        assert len(available)==t-2 and len(available)>=20
        a=statistics.median(available); b=statistics.median(available[-20:])
        errors_a.append(abs(y[t]-a));errors_b.append(abs(y[t]-b))
    d=[a-b for a,b in zip(errors_a,errors_b)]
    n=len(d);rng=random.Random(20261226);boot=[]
    for _ in range(2000):
        draw=[]
        for _ in range(math.ceil(n/24)):
            start=rng.randrange(n)
            draw.extend(d[(start+j)%n] for j in range(24))
        boot.append(statistics.fmean(draw[:n]))
    lo,hi=quantile(boot,.025),quantile(boot,.975)
    return {"id":"MRL-01D-KRAKEN-HOURLY","input_sha256":PIN,"observations":n,
        "baseline_mae":statistics.fmean(errors_a),"candidate_mae":statistics.fmean(errors_b),
        "improvement":statistics.fmean(d),"bootstrap_ci":[lo,hi],
        "decision":"IMPROVEMENT_SCOPED" if lo>0 else "DEGRADATION_SCOPED" if hi<0 else "UNRESOLVED",
        "scope":"retrospective spot OHLC price forecast, not strategy or live efficacy",
        "raw_rows_returned":0,"orders_real":0}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source");a=p.parse_args()
    print(json.dumps(run(a.source),indent=2,sort_keys=True))
