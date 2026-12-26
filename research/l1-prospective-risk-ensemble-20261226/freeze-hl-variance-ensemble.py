"""New pre-target actual public variance proxy research, fixed geometric blend, no trading."""
import json,hashlib,datetime as dt,math,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent;U=dt.timezone.utc;target=dt.datetime(2026,12,27,tzinfo=U);assert dt.datetime.now(U)<target
start=int((target-dt.timedelta(days=31)).timestamp()*1000);end=int((target-dt.timedelta(days=1)).timestamp()*1000);H=3600000;DAY=24*H;url="https://api.hyperliquid.xyz/info"
results={};sources=[]
for coin in ("BTC","ETH"):
 q={"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start,"endTime":end-1}}
 with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=30) as r:
  assert r.status==200;raw=r.read(1_000_001)
 assert len(raw)<1_000_001;rows=sorted(json.loads(raw),key=lambda x:x["t"]);assert [x["t"] for x in rows]==list(range(start,end,H)) and all(x["s"]==coin and x["i"]=="1h" for x in rows)
 with (P/f"prior-{coin}-candles-private.json").open("xb") as f:f.write(raw)
 day=[]
 for i in range(0,len(rows),24):
  rs=rows[i:i+24];v=math.fsum(math.log(float(x["c"])/float(x["o"]))**2 for x in rs);day.append(v if v>0 and all(float(x["v"])>0 for x in rs) else None)
 valid=[x for x in day if x is not None];assert len(valid)>=14 and all(x is not None for x in day[-7:])
 a=math.fsum(valid)/len(valid);b=math.fsum(day[-7:])/7;results[coin]=dict(prior=a,recent=b,geometric=math.sqrt(a*b))
 sources.append(dict(coin=coin,sha256=hashlib.sha256(raw).hexdigest(),completed_hours=len(rows),valid_days=len(valid),excluded_days=len(day)-len(valid)))
freeze=dt.datetime.now(U);assert freeze<target
private=dict(target_start_utc=target.isoformat(),target_end_utc=(target+dt.timedelta(days=1)).isoformat(),frozen_at_utc=freeze.isoformat(),last_source_allowed_utc=(target-dt.timedelta(days=1)).isoformat(),predictions=results,sources=sources,rule="Daily sum hourly log(close/open)^2; prior available mean and last 7 valid contiguous days, exclude immediately prior UTC day; equal geometric blend.",real_orders=0)
raw=json.dumps(private,sort_keys=True,separators=(",",":")).encode()
with (P/"hl-variance-20261227-private.json").open("xb") as f:f.write(raw)
print(json.dumps(dict(status="FROZEN_BEFORE_TARGET",target_start_utc=private["target_start_utc"],target_end_utc=private["target_end_utc"],frozen_at_utc=private["frozen_at_utc"],forecast_sha256=hashlib.sha256(raw).hexdigest(),sources=sources,rule_ref="9eff3eea0c6a69d237656784d8a9b30a6f8d87a6",scope="Two correlated actual prospective risk proxy predictions, frozen ahead; no price direction, actual return, market execution or strategy qualification claim.",raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
