"""Bounded actual read-only Hyperliquid public market observation. No account methods."""
import datetime as dt, hashlib, json, time, urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent
endpoint="https://api.hyperliquid.xyz/info"
H=3600000
now=lambda:dt.datetime.now(dt.timezone.utc).isoformat()
cut=int(time.time()*1000)//H*H
def get(name,body):
    started=now()
    r=urllib.request.Request(endpoint,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(r,timeout=20) as x:
        assert x.status==200;raw=x.read(6*1024*1024)
    received=now();json.loads(raw)
    (P/name).write_bytes(raw)
    return {"started_utc":started,"received_utc":received,"sha256":hashlib.sha256(raw).hexdigest(),"file":name}
records={}
for a in ("BTC","ETH"):
    records[f"{a}_candles"]=get(f"joint-{a}-candles-private.json",{"type":"candleSnapshot","req":{"coin":a,"interval":"1h","startTime":cut-200*H,"endTime":cut-1}})
for a in ("BTC","ETH"):
    records[f"{a}_book"]=get(f"joint-{a}-book-private.json",{"type":"l2Book","coin":a})
records["context"]=get("joint-context-private.json",{"type":"metaAndAssetCtxs"})
(P/"joint-acquisition-private.json").write_text(json.dumps({"cutoff_ms":cut,"records":records},sort_keys=True,indent=2))
print("actual public snapshot records",len(records),"cutoff",cut)
