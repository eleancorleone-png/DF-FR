"""Use already implemented L1 execution proxy unchanged on preselected disjoint windows."""
import argparse,calendar,csv,datetime as dt,hashlib,io,importlib.util,json,zipfile
from pathlib import Path
from decimal import Decimal,localcontext
RULES=("cash","hold","sma_12_48","momentum_24h","lagged_state_hold_cash","lagged_state_hold_sma")
COSTS=(5,10,25)
MONTHS=("2026-01","2026-04","2026-07","2026-10")
def main(root,prior):
 spec=importlib.util.spec_from_file_location("prior",prior);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 result=[];manifest=json.loads((root/"manifest.json").read_text())
 assert len(manifest)==8 and all(x["status"]=="PASS" for x in manifest)
 pins={x["name"]:x["sha256"] for x in manifest}
 for month in MONTHS:
  y,mo=map(int,month.split("-"));expected=24*calendar.monthrange(y,mo)[1]
  start=int(dt.datetime(y,mo,1,tzinfo=dt.timezone.utc).timestamp())*10**6
  for asset in ("BTC","ETH"):
   name=f"{asset}USDT-1h-{month}.zip";raw=(root/name).read_bytes()
   assert hashlib.sha256(raw).hexdigest()==pins[name]==(root/(name+".CHECKSUM")).read_text().split()[0]
   with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert len(z.namelist())==1 and z.testzip() is None
    with z.open(z.namelist()[0]) as f:rows=list(csv.reader(io.TextIOWrapper(f,encoding="utf-8")))
   assert len(rows)==expected and all(len(r)==12 for r in rows)
   assert [int(r[0]) for r in rows]==[start+i*3600*10**6 for i in range(expected)]
   prices=[(Decimal(r[1]),Decimal(r[4])) for r in rows]
   assert all(o>0 and c>0 and o.is_finite() and c.is_finite() for o,c in prices)
   with localcontext() as ctx:
    ctx.prec=40
    acts=[m.run(rule,bps,prices) for bps in COSTS for rule in RULES]
   result.append({"asset":asset,"month":month,"input_sha256":pins[name],"bars":expected,"evaluated_bars":expected-48,"scenarios":acts})
 # One observation per asset-month; cross-asset dependence prohibits independent inference.
 summary=[]
 for bps in COSTS:
  for rule in RULES:
   values=[]
   for s in result:
    x=next(a for a in s["scenarios"] if a["rule"]==rule and a["cost_bps_per_side_combined_hypothetical"]==bps)
    hold=next(a for a in s["scenarios"] if a["rule"]=="hold" and a["cost_bps_per_side_combined_hypothetical"]==bps)
    values.append((Decimal(x["valuation_return"]),Decimal(hold["valuation_return"])))
   summary.append({"rule":rule,"combined_cost_bps_per_side":bps,"n_asset_months":len(values),"positive":sum(a>0 for a,b in values),"negative":sum(a<0 for a,b in values),"zero":sum(a==0 for a,b in values),"better_than_hypothetical_holding":sum(a>b for a,b in values)})
 return {"status":"L1_EXPLORATORY_STATE_MATCH", "series":result, "summary":summary, "raw_rows_public":0,"orders_real":0,"limitations":"same previously exposed windows, state defined by trailing available closes (47h span), not hindsight period labels; exploratory only, not independent OOS, not actual fees or fills"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("root");a.add_argument("prior");p=a.parse_args()
 print(json.dumps(main(Path(p.root),Path(p.prior)),indent=2,sort_keys=True))
