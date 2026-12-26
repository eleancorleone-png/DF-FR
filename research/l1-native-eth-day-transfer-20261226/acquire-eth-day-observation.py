"""Bounded ETH clean day public market data from same pinned CC BY-NC 4.0 sample and official funding."""
from pathlib import Path
import urllib.request,hashlib,json
P=Path(__file__).resolve().parent;rev="7f633ae3359405da4215c6a9099dc8da8671a53b";out=[]
for typ,cap in [("orderbook",100_000_000),("mark_price",2_000_000)]:
 url=f"https://huggingface.co/datasets/cryptohftdata/hyperliquid-perps-top10/resolve/{rev}/day/{typ}/ETH.parquet";tmp=P/f"ETH-{typ}.part";p=P/f"ETH-{typ}.parquet";h=hashlib.sha256();n=0
 with urllib.request.urlopen(url,timeout=90) as r,tmp.open("xb") as w:
  assert r.status==200
  while True:
   b=r.read(1024*1024)
   if not b:break
   n+=len(b);assert n<=cap;h.update(b);w.write(b)
 with tmp.open("rb") as f:
  assert f.read(4)==b"PAR1";f.seek(-4,2);assert f.read()==b"PAR1"
 assert not p.exists();tmp.rename(p);out.append(dict(kind=typ,source=url,sha256=h.hexdigest(),bytes=n,license="CC BY-NC 4.0"))
q={"type":"fundingHistory","coin":"ETH","startTime":1796342400000,"endTime":1796428799999};u="https://api.hyperliquid.xyz/info"
with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
 assert r.status==200;raw=r.read(100001)
assert len(raw)<=100000 and len(json.loads(raw))==24
with (P/"official-funding-ETH-day.json").open("xb") as f:f.write(raw)
out.append(dict(kind="funding",source=u,request=q,rows=24,sha256=hashlib.sha256(raw).hexdigest()))
print(json.dumps(dict(status="L1_ETH_DAY_PUBLIC_REFERENCE",sources=out,raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
