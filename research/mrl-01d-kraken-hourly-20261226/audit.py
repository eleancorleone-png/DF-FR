"""Validate one private Kraken XBTUSD public 60-minute OHLC response.
No downloads, trading or raw row output. Standard library.
"""
import json, hashlib, argparse, datetime as dt, stat
from decimal import Decimal
from pathlib import Path

PIN="e36666022c57a80680acee708e83902b8c6cd3a3cc7184d836ddcfa1482ae812"
def utc(t): return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat()
def audit(file, acquisition):
    p=Path(file); data=p.read_bytes(); a=json.loads(Path(acquisition).read_text())
    sha=hashlib.sha256(data).hexdigest()
    assert sha==PIN==a["sha256"] and a["http_status"]==200
    assert stat.S_IMODE(p.stat().st_mode)==0o600
    obj=json.loads(data); assert obj["error"]==[]
    result=obj["result"]; assert set(result)=={"XXBTZUSD","last"}
    rows=result["XXBTZUSD"]; assert 2<=len(rows)<=721
    assert all(len(r)==8 and type(r[0]) is int for r in rows)
    times=[r[0] for r in rows]
    assert all(t%3600==0 for t in times)
    assert all(b>a for a,b in zip(times,times[1:]))
    completed=rows[:-1]; now=int(dt.datetime.fromisoformat(a["received_utc"]).timestamp())
    assert completed[-1][0]+3600<=now<rows[-1][0]+3600
    assert result["last"]==completed[-1][0]
    # A discontinuity is not silently repaired. Valid zero-trade candles retained.
    gaps=sum((b-a)//3600-1 for a,b in zip(times,times[1:]))
    zero_volume=0
    for row in completed:
        t,o,h,l,c,vwap,volume,count=row
        o,h,l,c,vwap,volume=map(Decimal,(o,h,l,c,vwap,volume))
        assert all(x.is_finite() for x in [o,h,l,c,vwap,volume])
        assert min(o,h,l,c)>0 and l<=min(o,c)<=max(o,c)<=h
        assert volume>=0 and type(count) is int and count>=0
        if count==0:
            assert volume==0 and vwap==0 and o==h==l==c
            zero_volume+=1
        else:
            assert volume>0 and l<=vwap<=h
    return {"scope":"one venue-specific historical spot OHLCVT snapshot, retrospective research only",
            "source":a["source"],"sha256":sha,"bytes":len(data),"http_status":a["http_status"],
            "received_utc":a["received_utc"],"rows_received":len(rows),
            "completed_rows":len(completed),"open_rows_discarded":1,"unique_timestamps":len(set(times)),
            "gaps_hours":gaps,"zero_trade_completed":zero_volume,"bounds_valid":True,
            "completed_first_utc":utc(times[0]),"completed_last_utc":utc(completed[-1][0]),
            "raw_rows_public":0,"orders_real":0,"formal_execution_qualification":False,
            "historical_publication_time":"NOT_MEASURED","status":"PASS_SCOPED" if gaps==0 else "HOLD_GAPS"}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("file");ap.add_argument("acquisition");a=ap.parse_args()
    print(json.dumps(audit(a.file,a.acquisition),indent=2,sort_keys=True))
