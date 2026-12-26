"""Bounded exact revision ETH week, same CC BY-NC source; mark and official rates pinned to earlier retrieval."""
import json,hashlib,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent;rev="7f633ae3359405da4215c6a9099dc8da8671a53b";out=[]
for typ,cap,pin in [("orderbook",350_000_000,None),("mark_price",345536,"50fe7da9eba801ef09cf3208cee9cd5902f695e88b9aebc086e63353ef7570fb")]:
 u=f"https://huggingface.co/datasets/cryptohftdata/hyperliquid-perps-top10/resolve/{rev}/week/{typ}/ETH.parquet"
 p=P/f"week-ETH-{typ}.parquet";tmp=p.with_suffix(".part");h=hashlib.sha256();n=0
 with urllib.request.urlopen(u,timeout=120) as r,tmp.open("xb") as w:
  assert r.status==200
  while True:
   b=r.read(1024*1024)
   if not b:break
   n+=len(b);assert n<=cap;h.update(b);w.write(b)
 if pin:assert h.hexdigest()==pin and n==cap
 with tmp.open("rb") as f:assert f.read(4)==b"PAR1";f.seek(-4,2);assert f.read()==b"PAR1"
 assert not p.exists();tmp.rename(p);out.append(dict(kind=typ,source=u,bytes=n,sha256=h.hexdigest(),license="CC BY-NC 4.0",prior_sha_matched=bool(pin)))
q={"type":"fundingHistory","coin":"ETH","startTime":1796256000000,"endTime":1796860799999};u="https://api.hyperliquid.xyz/info"
with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
 assert r.status==200;raw=r.read(100001)
sha=hashlib.sha256(raw).hexdigest();assert sha=="aa273971205f13818e9b8a0d3478b6436de2015644225c661bfd25234d734ee3" and len(json.loads(raw))==168
with (P/"official-funding-ETH-week.json").open("xb") as f:f.write(raw)
out.append(dict(kind="funding",source=u,request=q,rows=168,sha256=sha,prior_sha_matched=True))
print(json.dumps(dict(status="L1_ETH_WEEK_PUBLIC_OBSERVATION",sources=out,raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
