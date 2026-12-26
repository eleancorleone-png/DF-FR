"""Bounded public ETH estimate sample and payment reference; no accounts or order endpoints."""
import json,hashlib,urllib.request,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent
meta=json.loads((P/"source-metadata.json").read_text());assert meta["license"]=="cc-by-nc-4.0"
revision=meta["revision"]
url=f"https://huggingface.co/datasets/{meta['repo']}/resolve/{revision}/week/mark_price/ETH.parquet"
with urllib.request.urlopen(url,timeout=45) as r:
    assert r.status==200;raw=r.read(5_000_001)
assert len(raw)<5_000_001 and raw[:4]==raw[-4:]==b"PAR1"
with (P/"week-ETH-mark_price.parquet").open("xb") as f:f.write(raw)
a=dict(kind="week_mark",source=url,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),license=meta["license"],revision=revision)
req={"type":"fundingHistory","coin":"ETH","startTime":1796256000000,"endTime":1796860799999}
u="https://api.hyperliquid.xyz/info"
with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(req).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
    assert r.status==200;raw=r.read(1_000_001)
assert len(raw)<1_000_001 and len(json.loads(raw))==168
with (P/"official-funding-ETH-week.json").open("xb") as f:f.write(raw)
b=dict(kind="funding",source=u,request=req,rows=168,sha256=hashlib.sha256(raw).hexdigest())
(P/"week-ETH-funding-acquisition.json").write_text(json.dumps([a,b],sort_keys=True,indent=2))
print("Bounded ETH public mark sample and 168 official payment references saved privately.")
