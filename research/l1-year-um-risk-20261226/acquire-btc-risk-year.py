"""BTC USD-M historical price-reference and funding archive research, no trading."""
import hashlib,json,urllib.request,urllib.error,datetime as dt,csv,zipfile,io,calendar,threading
from pathlib import Path
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent
BASE="https://data.binance.vision/data/futures/um/monthly"
MONTHS=["2025-12"]+[f"2026-{m:02}" for m in range(1,12)]
stop=threading.Event()
def get(url,f):
    if stop.is_set():raise RuntimeError("STOPPED")
    if f.exists():return f.read_bytes()
    try:
        with urllib.request.urlopen(url,timeout=15) as r:
            if r.status!=200 or r.geturl()!=url:raise ValueError("HTTP_OR_REDIRECT")
            b=r.read(300001)
            if len(b)>300000:raise ValueError("RESPONSE_LIMIT")
    except urllib.error.HTTPError as e:
        if e.code in (401,403,418,429,451):stop.set()
        raise
    with f.open("xb") as out:out.write(b)
    return b
def run(task):
    kind,month=task
    name=f"BTCUSDT-1h-{month}.zip" if kind=="markPriceKlines" else f"BTCUSDT-fundingRate-{month}.zip"
    tail=f"{kind}/BTCUSDT/1h/{name}" if kind=="markPriceKlines" else f"{kind}/BTCUSDT/{name}"
    url=BASE+"/"+tail
    # November was independently obtained earlier; use the original bytes and checksum.
    if month=="2026-11":
        orig=P.parent/"df-fr-binance-official-private"/("um-BTC-mark-1h-Nov.zip" if kind=="markPriceKlines" else "um-BTC-funding-Nov.zip")
        blob,ck=orig.read_bytes(),orig.with_suffix(".CHECKSUM").read_bytes()
    else:
        local=P/(kind+"-"+name)
        try:blob=get(url,local);ck=get(url+".CHECKSUM",Path(str(local)+".CHECKSUM"))
        except Exception as e:return dict(kind=kind,month=month,status="HOLD",reason=f"HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else type(e).__name__)
    try:
        h=hashlib.sha256(blob).hexdigest();assert h==ck.decode().split()[0]
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            assert len(z.namelist())==1 and z.testzip() is None
            rows=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        yy,mm=map(int,month.split("-"));t0=int(dt.datetime(yy,mm,1,tzinfo=dt.timezone.utc).timestamp())*1000
        expected=calendar.monthrange(yy,mm)[1]*24;t1=t0+expected*3600000
        if kind=="markPriceKlines":
            t=[int(x["open_time"]) for x in rows]
            assert all(t0<=v<t1 and (v-t0)%3600000==0 for v in t)
            for x in rows:
                o,hi,lo,c=[D(x[k]) for k in ("open","high","low","close")]
                assert 0<lo<=min(o,c)<=max(o,c)<=hi and int(x["close_time"])==int(x["open_time"])+3599999
            gap=expected-len(t)
        else:
            t=[int(x["calc_time"]) for x in rows]
            assert all(t0<=v<t1 for v in t)
            for x in rows:assert D(x["last_funding_rate"]).is_finite() and int(x["funding_interval_hours"])>0
            gap=None
        assert t==sorted(t) and len(t)==len(set(t))
        return dict(kind=kind,month=month,status="VERIFIED_GAPPED" if gap else "VERIFIED",sha256=h,source=url,bytes=len(blob),rows=len(rows),missing_hourly_mark_rows=gap,checked_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    except Exception as e:return dict(kind=kind,month=month,status="HOLD",reason=type(e).__name__)
def main():
    with ThreadPoolExecutor(max_workers=2) as ex:r=list(ex.map(run,[(k,m) for k in ("markPriceKlines","fundingRate") for m in MONTHS]))
    (P/"btc-risk-year-private-manifest.json").write_text(json.dumps(r,sort_keys=True,indent=2))
    out={}
    for k in ("markPriceKlines","fundingRate"):
        q=[x for x in r if x["kind"]==k];out[k]=dict(verified_archives=sum(x["status"].startswith("VERIFIED") for x in q),hold_archives=sum(x["status"]=="HOLD" for x in q),rows=sum(x.get("rows",0) for x in q),gapped_archives=sum(x["status"]=="VERIFIED_GAPPED" for x in q))
    print(json.dumps(dict(status="L1_BTC_RISK_REFERENCE_COVERAGE",types=out,raw_rows_public=0,real_orders=0,scope="Hourly mark prices and archived funding event rates; no actual settlement mark inferred, no historical margin tiers or trading. Binance Vision CC BY-NC-SA 4.0.",access_stop=stop.is_set()),sort_keys=True,indent=2))
if __name__=="__main__":main()
