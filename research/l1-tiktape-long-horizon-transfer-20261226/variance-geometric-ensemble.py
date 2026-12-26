"""QLIKE convex in log forecast; test equal geometric blend on 692 previously fixed valid asset-days."""
import math,json,hashlib,datetime as dt,collections
from pathlib import Path
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent;f=P/"ohlcv_1h.parquet";assert hashlib.sha256(f.read_bytes()).hexdigest()=="f5507a1ceb8bc00305d41e8294488c29bfa06566a9f0f2149399a7fedbed040c"
old=json.loads((P/"variance-rule-transfer-private.json").read_text());assert len(old)==692;prior={(r["coin"],r["target"]):r for r in old}
rows=pq.read_table(f,columns=["coin","open_time_ms","open","close","volume"]).to_pylist();DAY=86400000;out=[];convex=0
for coin in ("BTC","ETH"):
 g=collections.defaultdict(list)
 for r in rows:
  if r["coin"]==coin:g[r["open_time_ms"]//DAY].append(r)
 daily={}
 for d,rs in sorted(g.items()):
  val=math.fsum(math.log(x["close"]/x["open"])**2 for x in rs)
  daily[d]=None if val<=0 or any(x["volume"]==0 for x in rs) else val
 first=min(daily)
 for (c,t),z in prior.items():
  if c!=coin:continue
  avail=[daily[d] for d in range(first,t-1) if daily[d] is not None];week=[daily[d] for d in range(t-8,t-1)];assert len(avail)>=14 and all(x is not None for x in week)
  a=math.fsum(avail)/len(avail);b=math.fsum(week)/len(week);y=daily[t];assert y>0
  h=math.sqrt(a*b)
  def loss(v):
   r=y/v;return (r-math.log(r)-1,abs(y-v),(y-v)**2)
  la,lb,lc=loss(a),loss(b),loss(h)
  assert all(abs(x-y)<1e-12 for x,y in zip(la,z["baseline"])) and all(abs(x-y)<1e-12 for x,y in zip(lb,z["candidate"]))
  assert lc[0]<=(la[0]+lb[0])/2+1e-12;convex+=1
  out.append(dict(coin=coin,period=z["period"],target=t,base=la,recent=lb,blend=lc))
assert len(out)==692
summ=[]
for c in ("BTC","ETH"):
 for period in ("earlier","later","all"):
  g=[x for x in out if x["coin"]==c and (period=="all" or x["period"]==period)]
  def mean(model,k):return math.fsum(x[model][k] for x in g)/len(g)
  summ.append(dict(coin=c,period=period,n=len(g),base_qlike=mean("base",0),recent_qlike=mean("recent",0),blend_qlike=mean("blend",0),base_mae=mean("base",1),recent_mae=mean("recent",1),blend_mae=mean("blend",1),base_mse=mean("base",2),recent_mse=mean("recent",2),blend_mse=mean("blend",2),blend_qlike_better_than_both_days=sum(x["blend"][0]<min(x["base"][0],x["recent"][0]) for x in g),blend_worse_than_better_model_days=sum(x["blend"][0]>min(x["base"][0],x["recent"][0]) for x in g)))
print(json.dumps(dict(status="L1_FIXED_GEOMETRIC_RISK_PROXY_ENSEMBLE",actual_valid_asset_day_count=len(out),pointwise_convex_qlike_checks=convex,period_results=summ,raw_rows_public=0,real_orders=0,qualified_strategies=0,scope="Convexity theorem checked on same 692 fixed historical observations; equal geometric blend is not guaranteed to beat either constituent. Source already examined, no independent OOS and no change to frozen prospective forecast. Risk proxy only.",attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz), CC BY 4.0."),sort_keys=True,indent=2))
