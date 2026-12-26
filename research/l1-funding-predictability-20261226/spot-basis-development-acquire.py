"""Bounded same-venue BTC spot development-month archives; no market orders."""
import urllib.request,urllib.error,calendar,datetime as dt,hashlib,json,csv,zipfile,io
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
windows=P.parent/"df-fr-binance-windows-private"
out=[];stop=False
for month in ("2025-12","2026-01","2026-02","2026-03","2026-04","2026-05"):
    name=f"BTCUSDT-1h-{month}.zip";url=f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/{name}"
    if stop:break
    try:
        if month in ("2026-01","2026-04"):
            f=windows/name;raw=f.read_bytes();ck=Path(str(f)+".CHECKSUM").read_bytes();acq="EXISTING"
        else:
            f=P/("spot-"+name)
            with urllib.request.urlopen(url,timeout=15) as r:
                assert r.status==200 and r.geturl()==url;raw=r.read(300001);assert len(raw)<=300000
            with urllib.request.urlopen(url+".CHECKSUM",timeout=15) as r:
                assert r.status==200 and r.geturl()==url+".CHECKSUM";ck=r.read(2048)
            with f.open("xb") as h:h.write(raw)
            with Path(str(f)+".CHECKSUM").open("xb") as h:h.write(ck)
            acq="HTTP_200"
        pin=hashlib.sha256(raw).hexdigest();assert pin==ck.decode().split()[0]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert z.testzip() is None and len(z.namelist())==1
            rows=list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        y,mo=map(int,month.split("-"));n=calendar.monthrange(y,mo)[1]*24;t0=int(dt.datetime(y,mo,1,tzinfo=dt.timezone.utc).timestamp())*10**6
        assert len(rows)==n and [int(x[0]) for x in rows]==[t0+i*3600*10**6 for i in range(n)]
        for x in rows:
            assert len(x)==12 and int(x[6])==int(x[0])+3600*10**6-1
            o,hi,lo,c=map(D,x[1:5]);assert 0<lo<=min(o,c)<=max(o,c)<=hi
        out.append(dict(month=month,status="VERIFIED",source=url,sha256=pin,rows=n,access=acq,bytes=len(raw)))
    except urllib.error.HTTPError as e:
        out.append(dict(month=month,status="HOLD",reason=f"HTTP_{e.code}"))
        if e.code in (401,403,418,429,451):stop=True
    except Exception as e:out.append(dict(month=month,status="HOLD",reason=type(e).__name__))
(P/"spot-basis-development-manifest.json").write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_SAME_VENUE_SPOT_BASIS_DEVELOPMENT",archives=out,raw_rows_public=0,real_orders=0,scope="Hourly spot data only for original development domain; synchronous reference not executable basis. Binance Vision CC BY-NC-SA 4.0."),indent=2,sort_keys=True))
