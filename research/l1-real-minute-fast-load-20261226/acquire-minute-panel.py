"""Three predefined development months of actual BTC USD-M 1m trade and mark archives."""
import urllib.request,urllib.error,hashlib,zipfile,csv,io,datetime as dt,calendar,json
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent;BASE="https://data.binance.vision/data/futures/um/monthly"
out=[];stop=False
for month in ("2026-01","2026-02","2026-03"):
    for kind in ("klines","markPriceKlines"):
        if stop:break
        name=f"BTCUSDT-1m-{month}.zip";url=f"{BASE}/{kind}/BTCUSDT/1m/{name}";f=P/(kind+"-"+name)
        try:
            def get(url,path,cap):
                if path.exists():return path.read_bytes()
                with urllib.request.urlopen(url,timeout=30) as r:
                    assert r.status==200 and r.geturl()==url
                    raw=r.read(cap+1);assert len(raw)<=cap
                with path.open("xb") as h:h.write(raw)
                return raw
            raw=get(url,f,12_000_000);ck=get(url+".CHECKSUM",Path(str(f)+".CHECKSUM"),2048)
            sha=hashlib.sha256(raw).hexdigest();assert sha==ck.decode().split()[0]
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                assert z.testzip() is None and len(z.namelist())==1
                rows=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
            y,m=map(int,month.split("-"));t0=int(dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
            expected=set(range(t0,t0+calendar.monthrange(y,m)[1]*86400000,60000))
            observed=[]
            for x in rows:
                t=int(x["open_time"]);assert t in expected and int(x["close_time"])==t+59999
                o,h,l,c=map(D,(x["open"],x["high"],x["low"],x["close"]));assert 0<l<=min(o,c)<=max(o,c)<=h
                observed.append(t)
            assert observed==sorted(set(observed))
            out.append(dict(kind=kind,month=month,status="VERIFIED",source=url,sha256=sha,bytes=len(raw),rows=len(rows),missing_minutes=len(expected-set(observed)),received_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        except urllib.error.HTTPError as e:
            out.append(dict(kind=kind,month=month,status="HOLD",reason=f"HTTP_{e.code}"))
            if e.code in (401,403,418,429,451):stop=True
        except Exception as e:out.append(dict(kind=kind,month=month,status="HOLD",reason=type(e).__name__))
(P/"minute-panel-private-manifest.json").write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_REAL_MINUTE_PANEL_COVERAGE",archives=out,source_rows=sum(x.get("rows",0) for x in out),access_stopped=stop,real_orders=0,raw_rows_public=0,scope="Three predetermined development months, public historical BTC USD-M trade/mark candles, no minute fills or independent validation. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))
