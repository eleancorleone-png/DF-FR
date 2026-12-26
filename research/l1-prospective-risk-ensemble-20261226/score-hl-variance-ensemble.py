"""Evaluate frozen two-asset actual next-day risk proxy forecast; no market order or strategy."""
from pathlib import Path
import hashlib,json,datetime as dt,math,urllib.request
P=Path(__file__).resolve().parent;raw=(P/"hl-variance-20261227-private.json").read_bytes()
PIN="4d908e98e54d26da75e0bb04126c211e3e037dd6944e906a7b439cbca314ab97"
assert hashlib.sha256(raw).hexdigest()==PIN;f=json.loads(raw);U=dt.timezone.utc
start=dt.datetime.fromisoformat(f["target_start_utc"]);end=dt.datetime.fromisoformat(f["target_end_utc"])
assert dt.datetime.fromisoformat(f["frozen_at_utc"])<start and dt.datetime.now(U)>end
S=int(start.timestamp()*1000);E=int(end.timestamp()*1000);H=3600000;url="https://api.hyperliquid.xyz/info"
out=[];source=[]
for coin in ("BTC","ETH"):
 q={"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":S,"endTime":E-1}}
 with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
  assert r.status==200;v=r.read(200001)
 assert len(v)<=200000
 with (P/f"target-{coin}-candles-private.json").open("xb") as h:h.write(v)
 rows=sorted(json.loads(v),key=lambda x:x["t"]);source.append(dict(coin=coin,sha256=hashlib.sha256(v).hexdigest(),rows=len(rows)))
 if [x["t"] for x in rows]!=list(range(S,E,H)) or not all(x["s"]==coin and x["i"]=="1h" and float(x["v"])>0 for x in rows):
  out.append(dict(coin=coin,status="MISSING_OR_INVALID_TARGET"));continue
 y=math.fsum(math.log(float(x["c"])/float(x["o"]))**2 for x in rows)
 if not math.isfinite(y) or y<=0:out.append(dict(coin=coin,status="INVALID_ZERO_VARIANCE_PROXY"));continue
 scores={}
 for name,h in f["predictions"][coin].items():
  assert math.isfinite(h) and h>0;r=y/h;scores[name]=dict(qlike=r-math.log(r)-1,mae=abs(y-h),mse=(y-h)**2)
 out.append(dict(coin=coin,status="SCORED",actual_proxy=y,scores=scores))
(P/"hl-variance-20261227-outcome-private.json").write_text(json.dumps(dict(results=out,source=source),sort_keys=True))
scored=[x for x in out if x["status"]=="SCORED"];arms=[]
for n in ("prior","recent","geometric"):
 arms.append(dict(arm=n,mean_qlike=sum(x["scores"][n]["qlike"] for x in scored)/len(scored) if scored else None,mean_mae=sum(x["scores"][n]["mae"] for x in scored)/len(scored) if scored else None))
print(json.dumps(dict(status="SCORED_TWO_ACTUAL_ASSET_DAYS" if len(scored)==2 else "PARTIAL_OR_INVALID_TARGET",forecast_sha256=PIN,source=source,scored=len(scored),arms=arms,raw_rows_public=0,real_orders=0,scope="Two correlated actual future risk proxies, no profit, price direction, execution or independent estimator efficacy claim. Missing or zero proxy not replaced."),sort_keys=True,indent=2))
