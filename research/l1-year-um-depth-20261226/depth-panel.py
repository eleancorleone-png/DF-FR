"""Fixed two-date, two-instrument reported-depth panel; no executable liquidity claims."""
import urllib.request,urllib.error,hashlib,csv,io,zipfile,json,datetime as dt
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
P=Path(__file__).resolve().parent
DATES=("2026-03-15","2026-09-15");ASSETS=("BTCUSDT","ETHUSDT")
BANDS={D(x) for x in ("-5","-4","-3","-2","-1","-.2",".2","1","2","3","4","5")}
SCALES=(1000,10000,100000,1000000)
def get(url,p,cap):
    if p.exists():return p.read_bytes()
    with urllib.request.urlopen(url,timeout=20) as r:
        assert r.status==200 and r.geturl()==url
        b=r.read(cap+1);assert len(b)<=cap
    with p.open("xb") as f:f.write(b)
    return b
def run():
    samples=[];stop=False
    for date in DATES:
        for a in ASSETS:
            if stop:continue
            name=f"{a}-bookDepth-{date}.zip";url=f"https://data.binance.vision/data/futures/um/daily/bookDepth/{a}/{name}"
            try:
                raw=get(url,P/name,5_000_000);ck=get(url+".CHECKSUM",P/(name+".CHECKSUM"),2048)
                assert hashlib.sha256(raw).hexdigest()==ck.decode().split()[0]
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    assert z.testzip() is None and len(z.namelist())==1
                    rows=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig")))
                by=defaultdict(dict)
                for r in rows:
                    ts=dt.datetime.fromisoformat(r["timestamp"])
                    p,d,n=map(D,(r["percentage"],r["depth"],r["notional"]))
                    assert str(ts.date())==date and p in BANDS and d.is_finite() and n.is_finite() and min(d,n)>=0 and p not in by[ts]
                    by[ts][p]=(d,n)
                complete={t:r for t,r in by.items() if set(r)==BANDS}
                nonmono=0;coverage={}
                for r in complete.values():
                    for sign in (-1,1):
                        seq=[r[sign*x] for x in map(D,(".2","1","2","3","4","5"))]
                        nonmono+=int(any(b[0]<a[0] or b[1]<a[1] for a,b in zip(seq,seq[1:])))
                # Compare reported fields, not executable depth. No raw values in public.
                for sign in (-1,1):
                    for b in (D(".2"),D("1"),D("5")):
                        coverage[str(sign*b)]={str(s):sum(r[sign*b][1]>=s for r in complete.values()) for s in SCALES}
                samples.append(dict(date=date,symbol=a,status="VERIFIED_REPORTED_DEPTH",source=url,sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows),snapshots=len(by),complete_snapshots=len(complete),nonmonotone_side_observations=nonmono,reported_notional_ge_hypothetical_size=coverage))
            except urllib.error.HTTPError as e:
                samples.append(dict(date=date,symbol=a,status="HOLD",reason=f"HTTP_{e.code}"))
                if e.code in (401,403,418,429,451):stop=True
            except Exception as e:samples.append(dict(date=date,symbol=a,status="HOLD",reason=type(e).__name__))
    (P/"depth-panel-private.json").write_text(json.dumps(samples,sort_keys=True,indent=2))
    good=[x for x in samples if x["status"]=="VERIFIED_REPORTED_DEPTH"]
    # Public only validation counts, no price or depth amounts.
    print(json.dumps(dict(status="L1_REPORTED_DEPTH_PANEL",planned=4,verified=len(good),holds=sum(x["status"]=="HOLD" for x in samples),access_stopped=stop,rows=sum(x["rows"] for x in good),snapshots=sum(x["snapshots"] for x in good),complete_snapshots=sum(x["complete_snapshots"] for x in good),nonmonotone_side_observations=sum(x["nonmonotone_side_observations"] for x in good),scope="Two dates selected by calendar before data acquisition; reported percent-band depth fields, not actual order book, historical queue, fill capacity, size advice, liquidity classification or full M6. Binance Vision CC BY-NC-SA 4.0.",raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
if __name__=="__main__":run()
