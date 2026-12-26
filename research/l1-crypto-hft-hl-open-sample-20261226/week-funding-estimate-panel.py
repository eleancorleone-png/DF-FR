"""Conditional diagnostic for predeclared provider estimate leads; not a trading test."""
import json,collections
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent
out=[]
for sym,p in [("BTC","week-funding-prediction-private.json"),("ETH","week-ETH-funding-prediction-private.json")]:
    rows=json.loads((P/p).read_text())
    for lead in [1,5,15,30]:
        group=[r for r in rows if r["lead"]==lead];assert len(group)==167
        for regime,g in [("fixed_interest_payment",[r for r in group if D(r["actual"])==D("0.0000125")]),("other_payment",[r for r in group if D(r["actual"])!=D("0.0000125")])]:
            n=len(g);assert n
            a=[D(r["ep"]) for r in g];b=[D(r["eb"]) for r in g];c=[D(r["e0"]) for r in g]
            out.append(dict(symbol=sym,lead_minutes=lead,regime=regime,n=n,estimate_mae=float(sum(a)/n),lag_mae=float(sum(b)/n),fixed_mae=float(sum(c)/n),estimate_lag_win=sum(x<y for x,y in zip(a,b)),estimate_lag_tie=sum(x==y for x,y in zip(a,b)),estimate_fixed_win=sum(x<y for x,y in zip(a,c)),estimate_fixed_tie=sum(x==y for x,y in zip(a,c))))
print(json.dumps(dict(status="L1_FUNDING_ESTIMATE_CONDITIONAL_DIAGNOSTIC",asset_hours=334,lead_conditional_results=out,scope="Conditioning uses outcome solely for retrospective error diagnosis, not an available-at-decision feature. Same venue and week, correlated observations. Payment estimates reflect accumulated premium not a forecast of future returns. CC BY-NC 4.0 source CryptoHFTData, pinned revision 7f633ae3359405da4215c6a9099dc8da8671a53b; official Hyperliquid payments. No exact target timestamp, live execution, profit or strategy evidence.",raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
