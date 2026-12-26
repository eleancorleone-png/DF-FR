"""Bounded Binance Vision monthly USD-M 1h archive acquisition; private L1 research only."""
import calendar,datetime as dt,csv,hashlib,io,json,urllib.request,urllib.error,zipfile,time
from pathlib import Path
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent
MONTHS=["2025-12"]+[f"2026-{m:02}" for m in range(1,12)]
ASSETS=["BTCUSDT","ETHUSDT"];BASE="https://data.binance.vision/data/futures/um/monthly/klines"
def get(url,name):
    f=P/name
    if f.exists():return f.read_bytes(),"EXISTING"
    with urllib.request.urlopen(url,timeout=15) as r:
        if r.status!=200:raise ValueError(f"HTTP_{r.status}")
        if r.geturl()!=url:raise ValueError("UNEXPECTED_REDIRECT")
        b=r.read(300001)
        if len(b)>300000:raise ValueError("RESPONSE_LIMIT")
    with f.open("xb") as out:out.write(b)
    return b,"HTTP_200"
def run(pair):
    asset,month=pair;name=f"{asset}-1h-{month}.zip";url=f"{BASE}/{asset}/1h/{name}"
    start=dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        blob,acq=get(url,name);ck,cs=get(url+".CHECKSUM",name+".CHECKSUM")
        h=hashlib.sha256(blob).hexdigest()
        assert h==ck.decode().split()[0]
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            assert len(z.namelist())==1 and z.testzip() is None
            rd=list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        if rd[0][0]=="open_time":rd=rd[1:]
        y,m=map(int,month.split("-"));t0=int(dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp())*1000
        count=calendar.monthrange(y,m)[1]*24;expected=set(t0+i*3600000 for i in range(count))
        times=[]
        for row in rd:
            assert len(row)==12
            ts,te=int(row[0]),int(row[6]);assert te==ts+3599999
            o,hi,lo,c,v=map(D,row[1:6]);assert 0<lo<=min(o,c)<=max(o,c)<=hi and v>=0
            assert ts in expected
            times.append(ts)
        assert len(times)==len(set(times)) and times==sorted(times)
        missing=sorted(expected-set(times))
        return dict(asset=asset,month=month,status="VERIFIED_COMPLETE" if not missing else "VERIFIED_GAPPED",source=url,sha256=h,bytes=len(blob),actual=len(times),expected=count,missing_hours=len(missing),missing_utc=[dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).isoformat() for t in missing],started=start,received=dt.datetime.now(dt.timezone.utc).isoformat(),zip_access=acq,checksum_access=cs)
    except Exception as e:
        return dict(asset=asset,month=month,status="HOLD",reason=type(e).__name__+(f":HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else ""),started=start)
def main():
    # Fixed 24 archive pairs, no account endpoints, no retry loop.
    with ThreadPoolExecutor(max_workers=2) as ex:
        results=list(ex.map(run,[(a,m) for a in ASSETS for m in MONTHS]))
    (P/"manifest-private.json").write_text(json.dumps(results,indent=2,sort_keys=True))
    counts={}
    for a in ASSETS:
        r=[x for x in results if x["asset"]==a];counts[a]=dict(archives_verified=sum(x["status"].startswith("VERIFIED") for x in r),gapped_archives=sum(x["status"]=="VERIFIED_GAPPED" for x in r),hold_archives=sum(x["status"]=="HOLD" for x in r),actual_hours=sum(x.get("actual",0) for x in r),expected_hours=sum(calendar.monthrange(*map(int,x["month"].split("-")))[1]*24 for x in r),missing_hours_in_verified=sum(x.get("missing_hours",0) for x in r))
    print(json.dumps(dict(status="L1_HISTORICAL_COVERAGE",instruments=counts,planned_archive_pairs=len(results),raw_rows_public=0,real_orders=0,attribution="Binance Vision, CC BY-NC-SA 4.0, personal non-commercial research",scope="Hourly USD-M perpetual price candles, not mark/funding/fee/liquidity qualification, missing data never fabricated. No M6 acceptance."),indent=2,sort_keys=True))
if __name__=="__main__":main()
