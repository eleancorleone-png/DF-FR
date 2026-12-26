"""Validate private Binance Vision daily spot 1m kline zip against published SHA.
No raw observations emitted or real order execution.
"""
import argparse,csv,datetime as dt,hashlib,io,json,zipfile
from decimal import Decimal
from pathlib import Path
PIN="272e8a94ed31485f561a5f17e2b449def29e9902ed2d1eaa7f04b9d6d14740da"
def run(path, checksum):
    p=Path(path); raw=p.read_bytes(); sha=hashlib.sha256(raw).hexdigest()
    assert sha==PIN==Path(checksum).read_text().split()[0]
    start=int(dt.datetime(2026,12,20,tzinfo=dt.timezone.utc).timestamp())*10**6
    expected=[start+i*60*10**6 for i in range(1440)]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();assert names==["BTCUSDT-1m-2026-12-20.csv"] and z.testzip() is None
        assert z.getinfo(names[0]).file_size<4*1024*1024
        with z.open(names[0]) as f: rows=list(csv.reader(io.TextIOWrapper(f,encoding="utf-8")))
    assert len(rows)==1440 and all(len(r)==12 for r in rows)
    times=[];bad=zero=0
    for r in rows:
        t=int(r[0]);times.append(t);assert int(r[6])==t+60*10**6-1
        o,h,l,c,v,q,buybase,buyquote=map(Decimal,[r[i] for i in [1,2,3,4,5,7,9,10]])
        trades=int(r[8])
        assert all(x.is_finite() for x in (o,h,l,c,v,q,buybase,buyquote))
        assert 0<l<=min(o,c)<=max(o,c)<=h
        assert 0<=buybase<=v and 0<=buyquote<=q and trades>=0
        if v==0: zero+=1
    assert times==expected
    return {"source":"Binance Vision official spot daily klines","asset":"BTCUSDT","day":"2026-12-20","interval_minutes":1,"timestamp_unit":"microseconds","sha256":sha,"zip_bytes":len(raw),"rows":len(rows),"unique":len(set(times)),"gaps":0,"zero_volume_rows":zero,"official_checksum_match":True,"zip_crc_valid":True,"raw_rows_public":0,"real_orders":0,"status":"PASS_SCOPED"}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("zip");a.add_argument("checksum");p=a.parse_args()
    print(json.dumps(run(p.zip,p.checksum),indent=2,sort_keys=True))
