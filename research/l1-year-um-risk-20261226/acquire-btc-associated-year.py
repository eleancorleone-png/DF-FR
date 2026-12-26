"""Two non-overlapping read-only Binance USD-M history ranges, no account."""
import json,urllib.request,urllib.parse,urllib.error,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
bounds=[dt.datetime(2025,12,1,tzinfo=dt.timezone.utc),dt.datetime(2026,6,1,tzinfo=dt.timezone.utc),dt.datetime(2026,12,1,tzinfo=dt.timezone.utc)]
out=[];alltimes=[]
for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
    lo=int(a.timestamp())*1000;hi=int(b.timestamp())*1000-1
    url="https://fapi.binance.com/fapi/v1/fundingRate?"+urllib.parse.urlencode(dict(symbol="BTCUSDT",startTime=lo,endTime=hi,limit=1000))
    p=P/f"btc-associated-half-{i}.json"
    try:
        if p.exists():raw=p.read_bytes();src="EXISTING"
        else:
            with urllib.request.urlopen(url,timeout=15) as r:
                if r.status!=200 or r.geturl()!=url:raise ValueError("HTTP_OR_REDIRECT")
                raw=r.read(400001)
                if len(raw)>400000:raise ValueError("RESPONSE_LIMIT")
            with p.open("xb") as f:f.write(raw)
            src="HTTP_200"
        rows=json.loads(raw);assert isinstance(rows,list) and 0<len(rows)<1000
        times=[]
        for x in rows:
            t=int(x["fundingTime"])
            assert x["symbol"]=="BTCUSDT" and lo<=t<=hi and D(x["markPrice"]).is_finite() and D(x["markPrice"])>0 and D(x["fundingRate"]).is_finite()
            assert x.get("rateType","Regular")=="Regular"
            times.append(t)
        assert times==sorted(times) and len(times)==len(set(times))
        alltimes+=times
        out.append(dict(half=i,status="VERIFIED_RESPONSE",source=url,sha256=hashlib.sha256(raw).hexdigest(),records=len(rows),bytes=len(raw),access=src,received_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
    except Exception as e:
        out.append(dict(half=i,status="HOLD",reason=f"HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else type(e).__name__))
        break
assert alltimes==sorted(alltimes) and len(alltimes)==len(set(alltimes))
(P/"btc-associated-year-private-manifest.json").write_text(json.dumps(out,indent=2,sort_keys=True))
print(json.dumps(dict(status="L1_ASSOCIATED_MARK_REFERENCE",ranges=out,records=len(alltimes),real_orders=0,raw_rows_public=0,scope="Official historical funding rate response with associated mark, no account endpoint or inference on actual positions; archive reconciliation pending."),indent=2,sort_keys=True))
