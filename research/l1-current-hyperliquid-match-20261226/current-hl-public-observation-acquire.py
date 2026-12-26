"""One public BTC hourly candle and L2 snapshot observation, no account or order endpoint."""
import datetime as dt,urllib.request,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;U=dt.timezone.utc;url="https://api.hyperliquid.xyz/info"
def read(q,name,cap):
    start=dt.datetime.now(U)
    with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=25) as r:
        assert r.status==200;raw=r.read(cap+1)
    end=dt.datetime.now(U);assert len(raw)<=cap
    with (P/name).open("xb") as f:f.write(raw)
    return dict(request=q,started_utc=start.isoformat(),received_utc=end.isoformat(),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
now=dt.datetime.now(U);hour=int(now.timestamp())//3600*3600000
a=read({"type":"candleSnapshot","req":{"coin":"BTC","interval":"1h","startTime":hour-200*3600000,"endTime":hour-1}},"current-hl-candle-private.json",500000)
b=read({"type":"l2Book","coin":"BTC"},"current-hl-book-private.json",100000)
receipt=dict(source=url,candle=a,book=b,cutoff_ms=hour,raw_rows_public=0,real_orders=0)
(P/"current-hl-acquisition.json").write_text(json.dumps(receipt,sort_keys=True,indent=2))
print(json.dumps(receipt,sort_keys=True,indent=2))
