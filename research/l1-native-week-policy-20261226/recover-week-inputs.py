"""Recover previously pinned public noncommercial sample after scratch reset, no paid data."""
from pathlib import Path
import urllib.request,hashlib,json
P=Path(__file__).resolve().parent;rev="7f633ae3359405da4215c6a9099dc8da8671a53b"
out=[]
for typ,sha,size in [("orderbook","27adcb4bf7f61ef955badd1f3b7516c3b600dc4b47a8e1e1aa80179d1dd58cf7",219876458),("mark_price","7463fbeb1fde550733d25487f4adb9922fab2641fccc761e87f0afd6fc5f9b7a",368871)]:
    url=f"https://huggingface.co/datasets/cryptohftdata/hyperliquid-perps-top10/resolve/{rev}/week/{typ}/BTC.parquet"
    p=P/f"week-BTC-{typ}.parquet";tmp=p.with_suffix(".part");h=hashlib.sha256();n=0
    with urllib.request.urlopen(url,timeout=120) as r,tmp.open("xb") as w:
        assert r.status==200
        while True:
            b=r.read(1024*1024)
            if not b:break
            n+=len(b);assert n<=size;h.update(b);w.write(b)
    assert n==size and h.hexdigest()==sha
    assert not p.exists();tmp.rename(p);out.append(dict(kind=typ,source=url,bytes=n,sha256=sha,license="CC BY-NC 4.0"))
q={"type":"fundingHistory","coin":"BTC","startTime":1796256000000,"endTime":1796860799999};u="https://api.hyperliquid.xyz/info"
with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=40) as r:
    assert r.status==200;raw=r.read(100001)
sha=hashlib.sha256(raw).hexdigest();assert sha=="7fc7654d6d00fd176cb64a7bcb86d9d66d05e65eb41bfca535667e5663c02366" and len(json.loads(raw))==168
with (P/"official-funding-BTC-week.json").open("xb") as f:f.write(raw)
out.append(dict(kind="funding",source=u,request=q,rows=168,sha256=sha))
print(json.dumps(dict(status="RECOVERED_FIXED_PUBLIC_WEEK_INPUTS",sources=out,raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
