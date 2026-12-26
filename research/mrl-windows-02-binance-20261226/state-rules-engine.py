"""L1 rough historical virtual comparison; no orders or recommendations.
Actual 1h bars, hypothetical next-open fill with explicit total cost scenarios.
"""
import argparse,csv,hashlib,io,json,zipfile
from pathlib import Path
from decimal import Decimal,localcontext
D=Decimal
PINS={"BTC":"685950d060b6a819c8831d4f3064c7517237901d1e9190940031319c1228f9cc","ETH":"78558bba89323c271cf621ae3105d0649cf25416f7ebea7425d4928714c20f8e"}
RULES=("cash","hold","sma_12_48","momentum_24h")
COSTS=(5,10,25)
def prices(root,asset):
 raw=(root/f"spot-{asset}-1h-Nov.zip").read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[asset]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  with z.open(z.namelist()[0]) as f:r=list(csv.reader(io.TextIOWrapper(f,encoding="utf8")))
 assert len(r)==720 and all(int(b[0])-int(a[0])==3600*10**6 for a,b in zip(r,r[1:]))
 return [(D(x[1]),D(x[4])) for x in r]
def run(rule,bps,p):
 c=[x[1] for x in p];cash=D(1);qty=D(0);trades=0;costs=D(0);peak=D(1);drawdown=D(0);fraction=D(bps)/10000
 for t in range(48,len(p)):
  prior=c[:t];assert len(prior)>=48
  # Exploratory state: only prior available closes; no realized-month label.
  up=prior[-1]>prior[-48]
  desired={"cash":False,"hold":True,"sma_12_48":sum(prior[-12:])/12>sum(prior[-48:])/48,
           "momentum_24h":prior[-1]>prior[-25],
           "lagged_state_hold_cash":up,
           "lagged_state_hold_sma":up or sum(prior[-12:])/12>sum(prior[-48:])/48}[rule]
  op,close=p[t];assert op>0 and close>0
  if desired and qty==0:
   qty=cash/(op*(1+fraction));fee=qty*op*fraction;costs+=fee;cash=D(0);trades+=1
  elif not desired and qty>0:
   gross=qty*op;fee=gross*fraction;cash=gross-fee;costs+=fee;qty=D(0);trades+=1
  nav=cash+qty*close;peak=max(peak,nav);drawdown=max(drawdown,(peak-nav)/peak)
 # Closing valuation; no artificial forced liquidation, open holdings not marked realized.
 final=cash+qty*p[-1][1]
 fmt=lambda x:str(x.quantize(D(".00000001")))
 return {"rule":rule,"cost_bps_per_side_combined_hypothetical":bps,"valuation_return":fmt(final-1),"max_marked_drawdown":fmt(drawdown),"hypothetical_orders":trades,"cost_in_initial_equity_units":fmt(costs),"position_open_at_end":qty>0}
def main(root):
 with localcontext() as ctx:
  ctx.prec=40
  out=[]
  for asset in PINS:
   p=prices(root,asset)
   out.append({"asset":asset,"input_sha256":PINS[asset],"evaluated_bars":len(p)-48,"scenarios":[run(r,b,p) for b in COSTS for r in RULES]})
  return {"status":"L1_EXPLORATORY","series":out,"scope":"historical next-open price proxy, normalized virtual equity, 1h long/flat rules, invented explicit combined per-side cost stress assumptions not actual fees; no depth, actual fills, funding, independent out-of-sample or strategy promotion","raw_rows_public":0,"real_orders":0}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("directory");p=a.parse_args();print(json.dumps(main(Path(p.directory)),indent=2,sort_keys=True))
