"""Two documented public read-only endpoints, no account or order access."""
import urllib.request,urllib.error,hashlib,json,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent
inputs=[("kline","https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1h&limit=200"),("book","https://fapi.binance.com/fapi/v1/depth?symbol=BTCUSDT&limit=20")]
out=[]
for name,url in inputs:
    b=dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        with urllib.request.urlopen(url,timeout=15) as r:
            assert r.status==200 and r.geturl()==url
            raw=r.read(300001);assert len(raw)<300001
        j=json.loads(raw)
        assert (isinstance(j,list) and len(j)==200) if name=="kline" else (isinstance(j,dict) and len(j.get("bids",[]))>0 and len(j.get("asks",[]))>0)
        f=P/f"current-btc-{name}-20261226-followup.json"
        with f.open("xb") as h:h.write(raw)
        out.append(dict(kind=name,status="RECEIVED_PRIVATE",source=url,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),started_utc=b,received_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
    except Exception as e:
        out.append(dict(kind=name,status="HOLD",reason=f"HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else type(e).__name__))
        break
(P/"current-btc-followup-receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(out,sort_keys=True,indent=2))
