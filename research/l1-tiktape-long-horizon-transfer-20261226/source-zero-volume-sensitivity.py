"""Actual anomaly found during later variance validation; preserve original and matched validity sensitivity."""
from pathlib import Path
from fractions import Fraction as F
import json,hashlib,datetime as dt,collections
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
rows=pq.read_table(P/"ohlcv_1h.parquet",columns=["coin","open_time_ms","volume","open","close"]).to_pylist();DAY=86400000
bad=collections.defaultdict(list)
for r in rows:
 if r["coin"] in ("BTC","ETH") and r["volume"]==0:bad[(r["coin"],r["open_time_ms"]//DAY*DAY)].append(r["open_time_ms"])
assert len(bad)==1 and sum(len(v) for v in bad.values())==23
excluded={(coin,day+offset*DAY) for coin,day in bad for offset in (0,1)} # prior-reference sensitivity, conservative.
sources=[("hourly",json.loads((P/"long-horizon-private-results.json").read_text())["results"]),("4h",json.loads((P/"long-horizon-4h-private.json").read_text()))]
results=[]
for name,rs in sources:
 for coin in ("BTC","ETH"):
  for k in (0,1):
   for p in sorted({r["policy"] for r in rs}):
    g=[x for x in rs if x["coin"]==coin and x["policy"]==p and x["stress_arm"]==k];valid=[x for x in g if (coin,x["day_ms"]) not in excluded];assert g and valid
    a=sum(F(x["net"]) for x in g)/len(g);b=sum(F(x["net"]) for x in valid)/len(valid)
    results.append(dict(frequency=name,coin=coin,stress_arm=k,policy=p,original_complete_days=len(g),sensitivity_days=len(valid),original_mean_proxy=float(a),validity_sensitivity_mean_proxy=float(b),sign_changed=(a>0)!=(b>0)))
print(json.dumps(dict(status="L1_ZERO_VOLUME_SOURCE_VALIDITY_SENSITIVITY",bad_days=[dict(coin=c,day=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date().isoformat(),zero_volume_hours=len(v)) for (c,t),v in bad.items()],conservative_excluded_asset_day_count=len(excluded),results=results,raw_rows_public=0,real_orders=0,scope="Later variance check revealed BTC 2026-03-31 zero-variance proxy and 23 zero-volume hours. Cause unknown; no official historical confirmation. Keep original proxy results, separately exclude affected and next day (prior-reference sensitivity). No fill claim or retrospective deletion of data."),sort_keys=True,indent=2))
