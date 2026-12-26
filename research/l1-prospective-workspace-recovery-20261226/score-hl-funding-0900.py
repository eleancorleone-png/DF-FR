"""Score fixed, hash-bound BTC/ETH public funding snapshot once after nominal boundary."""
from pathlib import Path
from decimal import Decimal as D
import datetime as dt,hashlib,json,urllib.request
P=Path(__file__).resolve().parent;U=dt.timezone.utc
private=(P/"hl-funding-20261226-0900-private.json").read_bytes()
assert hashlib.sha256(private).hexdigest()=="059fe7d81fdba5957467e81dcd5973df9a0d8625f65d183c6b34902b6d41e05b"
f=json.loads(private);t=dt.datetime.fromisoformat(f["target_utc"]);received=dt.datetime.fromisoformat(f["received_utc"])
assert received<t<dt.datetime.now(U)
ms=int(t.timestamp()*1000)
out=[];errors=[]
for coin in ["BTC","ETH"]:
    q=dict(type="fundingHistory",coin=coin,startTime=ms,endTime=ms+999)
    with urllib.request.urlopen(urllib.request.Request(f["source"],data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=20) as r:
        assert r.status==200;raw=r.read(100_001)
    assert len(raw)<100_001
    with (P/f"hl-funding-20261226-0900-{coin}-actual-private.json").open("xb") as file:file.write(raw)
    rows=[x for x in json.loads(raw) if x["coin"]==coin and ms<=int(x["time"])<=ms+999]
    if len(rows)!=1:
        out.append(dict(symbol=coin,status="MISSING_OR_AMBIGUOUS_TARGET",source_sha256=hashlib.sha256(raw).hexdigest()));continue
    e=abs(D(rows[0]["fundingRate"])-D(f["recorded_current_funding"][coin]));errors.append(e)
    out.append(dict(symbol=coin,status="MATCHED_NOMINAL_TARGET",source_sha256=hashlib.sha256(raw).hexdigest()))
result=dict(status="ACTUAL_TARGET_SCORED" if len(errors)==2 else "PARTIAL_OR_MISSING",target_utc=f["target_utc"],forecast_sha256=hashlib.sha256(private).hexdigest(),observed_symbols=out,n=len(errors),mean_absolute_error=float(sum(errors)/len(errors)) if errors else None,scope="Two correlated same-hour official estimates, current funding used as hypothesis about next paid rate, no explicit forecast timestamp, no profit/strategy inference.",raw_rows_public=0,real_orders=0)
print(json.dumps(result,sort_keys=True,indent=2))

