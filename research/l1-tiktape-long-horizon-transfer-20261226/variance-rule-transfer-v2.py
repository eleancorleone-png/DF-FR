"""Same prior-only seven-day risk proxy rule, observed longer earlier public time series.
TikTape CC BY 4.0; no trading or return direction prediction.
"""
from pathlib import Path
import pyarrow.parquet as pq
import hashlib,json,math,datetime as dt,collections
P=Path(__file__).resolve().parent;f=P/"ohlcv_1h.parquet";assert hashlib.sha256(f.read_bytes()).hexdigest()=="f5507a1ceb8bc00305d41e8294488c29bfa06566a9f0f2149399a7fedbed040c"
rows=pq.read_table(f,columns=["coin","open_time_ms","open","close","volume"]).to_pylist();DAY=86400000;H=3600000;U=dt.timezone.utc;boundary=int(dt.datetime(2026,5,1,tzinfo=U).timestamp()*1000)//DAY
out=[];missing=[];invalid_source_days=[];warmup=0
for coin in ("BTC","ETH"):
 g=collections.defaultdict(list)
 for r in rows:
  if r["coin"]!=coin:continue
  g[r["open_time_ms"]//DAY].append(r)
 daily={}
 for date,rs in sorted(g.items()):
  rs=sorted(rs,key=lambda x:x["open_time_ms"]);assert [x["open_time_ms"] for x in rs]==list(range(date*DAY,(date+1)*DAY,H))
  v=math.fsum(math.log(x["close"]/x["open"])**2 for x in rs)
  if v<=0 or any(x["volume"]==0 for x in rs):
   daily[date]=None;invalid_source_days.append(dict(coin=coin,day=dt.datetime.fromtimestamp(date*86400,U).date().isoformat(),zero_volume_hours=sum(x["volume"]==0 for x in rs),zero_variance_proxy=v==0))
  else:daily[date]=v
 assert len(daily)==365;first=min(daily)
 for date in sorted(daily):
  available=[daily[d] for d in range(first,date-1) if daily[d] is not None]
  if date-first<15:warmup+=1;continue
  week=[daily[d] for d in range(date-8,date-1)]
  if daily[date] is None or len(available)<14 or any(v is None for v in week):
   missing.append(dict(coin=coin,target=date,reason="INVALID_TARGET" if daily[date] is None else "INCOMPLETE_VALID_PRIOR_WEEK"));continue
  assert date-2 in daily and date-1 not in range(first,date-1)
  y=daily[date];base=math.fsum(available)/len(available);candidate=math.fsum(week)/7
  def loss(h):
   r=y/h;return r-math.log(r)-1,abs(y-h),(y-h)**2
  a=loss(base);b=loss(candidate);out.append(dict(coin=coin,period="earlier" if date<boundary else "later",month=dt.datetime.fromtimestamp(date*86400,U).strftime("%Y-%m"),target=date,baseline=a,candidate=b))
assert len(out)+len(missing)+warmup==730
res=[]
def agg(g):
 return dict(n=len(g),base_qlike=math.fsum(x["baseline"][0] for x in g)/len(g),candidate_qlike=math.fsum(x["candidate"][0] for x in g)/len(g),base_mae=math.fsum(x["baseline"][1] for x in g)/len(g),candidate_mae=math.fsum(x["candidate"][1] for x in g)/len(g),base_mse=math.fsum(x["baseline"][2] for x in g)/len(g),candidate_mse=math.fsum(x["candidate"][2] for x in g)/len(g),candidate_daily_qlike_win=sum(x["candidate"][0]<x["baseline"][0] for x in g))
for coin in ("BTC","ETH"):
 for period in ("earlier","later","all"):
  g=[x for x in out if x["coin"]==coin and (period=="all" or x["period"]==period)]
  res.append(dict(coin=coin,period=period,**agg(g)))
months=[dict(coin=c,month=m,**agg([x for x in out if x["coin"]==c and x["month"]==m])) for c in ("BTC","ETH") for m in sorted({x["month"] for x in out if x["coin"]==c})]
(P/"variance-rule-transfer-private.json").write_text(json.dumps(out,sort_keys=True))
print(json.dumps(dict(status="L1_FIXED_PRIOR_ONLY_VAR_RULE_TRANSFER_VALIDITY_REFINED",asset_day_predictions=len(out),invalid_source_days=invalid_source_days,missing_scoring_cases=len(missing),warmup_cases=warmup,period_results=res,monthly_results=months,raw_rows_public=0,real_orders=0,qualified_strategies=0,scope="Prior-only 7-day mean vs expanding available mean omitting most recent day; actual trade OHLC variance proxy; zero-volume or zero-variance source day rejected and contiguous prior week required; first strict run failed on actual zero proxy, preserved; same earlier source previously explored by other analyses, no independent final OOS, no profit or direction claim.",attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz); CC BY 4.0."),sort_keys=True,indent=2))
