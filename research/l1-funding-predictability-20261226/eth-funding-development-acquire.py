"""Bounded ETH USD-M development funding history plus independent official monthly archives."""
import urllib.request,urllib.parse,urllib.error,hashlib,json,csv,zipfile,io,datetime as dt
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
LO=1764547200000;HI=1780272000000-1
api="https://fapi.binance.com/fapi/v1/fundingRate?"+urllib.parse.urlencode(dict(symbol="ETHUSDT",startTime=LO,endTime=HI,limit=1000))
def get(url,path,cap):
    if path.exists():return path.read_bytes()
    with urllib.request.urlopen(url,timeout=20) as r:
        assert r.status==200 and r.geturl()==url
        raw=r.read(cap+1);assert len(raw)<=cap
    with path.open("xb") as f:f.write(raw)
    return raw
out=[];rates={};arch={}
try:
    raw=get(api,P/"eth-funding-development-api.json",400000);rows=json.loads(raw);assert isinstance(rows,list) and 0<len(rows)<1000
    for x in rows:
        t=int(x["fundingTime"]);r=D(x["fundingRate"]);assert x["symbol"]=="ETHUSDT" and LO<=t<=HI and t not in rates and r.is_finite() and D(x["markPrice"])>0 and x.get("rateType","Regular")=="Regular"
        rates[t]=r
    out.append(dict(kind="api",source=api,sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows),status="VERIFIED"))
    for month in ("2025-12","2026-01","2026-02","2026-03","2026-04","2026-05"):
        n=f"ETHUSDT-fundingRate-{month}.zip";url="https://data.binance.vision/data/futures/um/monthly/fundingRate/ETHUSDT/"+n
        b=get(url,P/n,300000);ck=get(url+".CHECKSUM",P/(n+".CHECKSUM"),2048);h=hashlib.sha256(b).hexdigest();assert h==ck.decode().split()[0]
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert z.testzip() is None;rs=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        for x in rs:
            t=int(x["calc_time"]);v=D(x["last_funding_rate"]);assert LO<=t<=HI and t not in arch and v.is_finite()
            arch[t]=v
        out.append(dict(kind="archive",month=month,source=url,sha256=h,rows=len(rs),status="VERIFIED"))
except Exception as e:
    out.append(dict(status="HOLD",reason=f"HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else type(e).__name__))
common=set(rates)&set(arch);matches=sum(rates[t]==arch[t] for t in common)
(Path(P)/"eth-funding-development-manifest.json").write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_ETH_FUNDING_DEVELOPMENT_SOURCE",api_events=len(rates),archive_events=len(arch),exact_rate_time_matches=matches,all_exact=bool(rates) and rates==arch,source_files=out,real_orders=0,raw_rows_public=0,scope="Public historical ETH USD-M development data, no user account or strategy activation."),sort_keys=True,indent=2))
