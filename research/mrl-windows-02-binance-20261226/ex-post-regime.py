"""L1 ex-post regime review from existing aggregate simulation result, no raw data."""
import argparse,json
from decimal import Decimal,localcontext
from pathlib import Path
def main(path):
 r=json.loads(Path(path).read_text());out=[]
 for rule in ("sma_12_48","momentum_24h"):
  for group in ("hold_positive","hold_negative"):
   vals=[]
   for s in r["series"]:
    scenarios=[x for x in s["scenarios"] if x["cost_bps_per_side_combined_hypothetical"]==10]
    a=next(x for x in scenarios if x["rule"]==rule);h=next(x for x in scenarios if x["rule"]=="hold")
    ar,hr=Decimal(a["valuation_return"]),Decimal(h["valuation_return"])
    if (hr>0)==(group=="hold_positive"):
     vals.append((ar,hr,a["hypothetical_orders"]))
   n=len(vals);f=lambda x:str(x.quantize(Decimal(".00000001")))
   with localcontext() as c:
    c.prec=40
    out.append({"rule":rule,"ex_post_group":group,"n":n,"rule_mean_return":f(sum(a for a,b,c in vals)/n),"hold_mean_return":f(sum(b for a,b,c in vals)/n),"mean_relative_difference":f(sum(a-b for a,b,c in vals)/n),"positive":sum(a>0 for a,b,c in vals),"beats_hold":sum(a>b for a,b,c in vals),"orders_total":sum(c for a,b,c in vals)})
 return {"status":"L1_EX_POST_DIAGNOSTIC","groups":out,"limits":"groups use realized same-window hypothetical hold return; not ex ante market-state signal and not a strategy selection criterion; 4 calendar months and correlated assets; cost scenario not actual; no formal inference","raw_rows_public":0,"orders_real":0}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("input");p=a.parse_args();print(json.dumps(main(p.input),indent=2,sort_keys=True))
