"""CC BY 4.0 sample by TikTape (tiktape.xyz), source market Hyperliquid.
Bounded public sample only; no API key, account or paid trial.
"""
import urllib.request,json,hashlib,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent;m=json.loads((P/"source-metadata.json").read_text());assert m["license"]=="cc-by-4.0" and not m["gated"] and m["revision"]=="02ce82193e5afe0951a3194631010b9f4fd3926f"
out=[]
for name in ("ohlcv_1h.parquet","funding_1h.parquet"):
 u=f"https://huggingface.co/datasets/{m['repo']}/resolve/{m['revision']}/{name}"
 with urllib.request.urlopen(u,timeout=60) as r:
  assert r.status==200;raw=r.read(20_000_001)
 assert len(raw)<=20_000_000 and raw[:4]==raw[-4:]==b"PAR1"
 with (P/name).open("xb") as f:f.write(raw)
 out.append(dict(name=name,source=u,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),license="CC BY 4.0"))
url="https://api.hyperliquid.xyz/info";t=int(dt.datetime(2026,10,15,tzinfo=dt.timezone.utc).timestamp()*1000)
for coin in ("BTC","ETH"):
 for kind in ("candle","funding"):
  req=dict(type="fundingHistory",coin=coin,startTime=t,endTime=t+86400000-1) if kind=="funding" else dict(type="candleSnapshot",req=dict(coin=coin,interval="1h",startTime=t,endTime=t+86400000-1))
  with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(req).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
   assert r.status==200;raw=r.read(300001)
  assert len(raw)<=300000 and isinstance(json.loads(raw),list)
  name=f"official-{coin}-{kind}-20261015.json"
  with (P/name).open("xb") as f:f.write(raw)
  out.append(dict(name=name,request=req,source=url,sha256=hashlib.sha256(raw).hexdigest(),rows=len(json.loads(raw))))
(P/"acquisition.json").write_text(json.dumps(out,sort_keys=True,indent=2));print(json.dumps(dict(status="L1_PINNED_CC_BY_HISTORICAL_SAMPLE",source_revision=m["revision"],attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz). Source market data Hyperliquid.",sources=out,raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
