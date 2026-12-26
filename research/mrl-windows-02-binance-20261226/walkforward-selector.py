"""Research-only retrospective selection diagnostic, previously exposed spot windows.
No actual order routing, model inference, strategy admission, or market predictions.
"""
import json,sys,importlib.util
from pathlib import Path
from decimal import Decimal as D,localcontext
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("prior",P/"state-rules-engine.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
RULES=("cash","hold","sma_12_48","momentum_24h","lagged_state_hold_cash","lagged_state_hold_sma")
COSTS=(5,10,25)
MONTHS=("2026-01","2026-04","2026-07","2026-10","2026-11")
ASSETS=("BTC","ETH")
def load():
    # Re-execute the previously archived L1 engine rather than trusting old result rows.
    spec2=importlib.util.spec_from_file_location("previous",P/"state-match-l1.py")
    old=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(old)
    result=old.main(P,P/"state-rules-engine.py")
    series=result["series"]
    with localcontext() as c:
        c.prec=40
        for asset in ASSETS:
            prices=m.prices(P.parent/"df-fr-binance-official-private",asset)
            series.append(dict(asset=asset,month="2026-11",scenarios=[m.run(rule,bps,prices) for bps in COSTS for rule in RULES]))
    table={}
    for block in series:
        for x in block["scenarios"]:
            k=(block["month"],block["asset"],x["cost_bps_per_side_combined_hypothetical"],x["rule"])
            assert k not in table
            table[k]=D(x["valuation_return"])
    assert len(table)==5*2*3*6 and all(x.is_finite() for x in table.values())
    return table

def select(table,history,bps,mode):
    assert history and all(month in MONTHS for month in history)
    # All assets in one period enter together. No current-period or later inputs.
    def score(rule):
        values=[table[m,a,bps,rule] for m in history for a in ASSETS]
        return sum(values)/len(values) if mode=="prior_mean" else min(values)
    return max(RULES,key=lambda r:(score(r),-RULES.index(r)))
def evaluate(table):
    out=[]
    for t in range(1,len(MONTHS)):
        month=MONTHS[t];history=MONTHS[:t]
        for bps in COSTS:
            for mode in ("prior_mean","prior_worst","cash","hold"):
                pick=select(table,history,bps,mode) if mode.startswith("prior") else mode
                # Counterfactual negative control: arbitrarily change all ineligible results.
                changed={k:(v if k[0] in history else D(100) if k[3]!="cash" else D(-100)) for k,v in table.items()}
                if mode.startswith("prior"): assert select(changed,history,bps,mode)==pick
                returns=[table[month,a,bps,pick] for a in ASSETS]
                oracle=max(sum(table[month,a,bps,r] for a in ASSETS)/2 for r in RULES)
                value=sum(returns)/2
                assert value<=oracle
                out.append(dict(month=month,cost=bps,mode=mode,rule=pick,mean_return=str(value),oracle_gap=str(oracle-value),positive_assets=sum(r>0 for r in returns)))
    return out
def main():
    table=load();rows=evaluate(table)
    assert len(rows)==48
    summary=[]
    for b in COSTS:
        for mode in ("prior_mean","prior_worst","cash","hold"):
            r=[x for x in rows if x["mode"]==mode and x["cost"]==b]
            summary.append(dict(cost_bps=b,selector=mode,periods=len(r),positive_periods=sum(D(x["mean_return"])>0 for x in r),negative_periods=sum(D(x["mean_return"])<0 for x in r),cash_selections=sum(x["rule"]=="cash" for x in r),positive_asset_periods=sum(x["positive_assets"] for x in r)))
    (P/"walkforward-selector-private.json").write_text(json.dumps(rows,sort_keys=True,indent=2))
    print(json.dumps(dict(status="L1_RETROSPECTIVE_SELECTION_DIAGNOSTIC",windows=5,assets=2,candidates=6,candidate_valuations=len(table),evaluation_cells=len(rows),future_mutation_checks=24,summary=summary,real_orders=0,limits="Previously exposed calendar windows, not independent confirmation. Monthly arms reset virtual capital independently; next-open price and fixed costs are proxies. Correlated assets, four evaluation periods; no strategy competence or live trade evidence."),sort_keys=True,indent=2))
if __name__=="__main__": main()

