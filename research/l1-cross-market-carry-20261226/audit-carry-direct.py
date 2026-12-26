"""Independent endpoint arithmetic and opportunity-cost sensitivity, not executable carry."""
import importlib.util, datetime as dt,json,math
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("orig",P/"carry-proxy-study.py");M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
prior=json.loads((P/"carry-proxy-summary.json").read_bytes());rows=[]
for x in prior["rows"]:
    p=x["period"];a=M.M.ASSETS.index(x["asset"]);fee=D(x["fee_per_leg"]);start,end=[(dt.date.fromisoformat(t)-M.td[0]).days for t in M.PERIODS[p]]
    s0=M.spot[a][M.sidx[M.td[start]]][0];s1=M.spot[a][M.sidx[M.td[end-1]]][1]
    p0=M.pdaily[a][start*24][0];p1=M.pdaily[a][end*24-1][1]
    q=D(5000)/(s0+p0) if x["policy"]!="cash" else D(0)
    short=q if x["policy"]=="carry" else D(0)
    sp=q*(s1-s0);pp=short*(p0-p1)
    funding=short*sum((M.pdaily[a][k-1][1]*M.pdaily[a][k][3] for k in range(start*24+1,end*24)),D(0))
    turn=q*(s0+s1)+short*(p0+p1);fees=turn*fee
    net=sp+pp+funding-fees
    for k,v in [("spot_pnl_over_initial",sp),("perp_pnl_over_initial",pp),("basis_or_gross_price_pnl_over_initial",sp+pp),("funding_over_initial",funding),("fees_over_initial",fees),("turnover_over_initial",turn),("net_return",net)]:
        assert math.isclose(x[k],float(v/D(10000)),rel_tol=1e-12,abs_tol=1e-12),(p,x["asset"],k,x[k],v)
    assert x["funding_events"]==(24*(end-start)-1 if short else 0)
    if x["policy"]=="carry":assert abs(sp+pp-q*((p0-s0)-(p1-s1)))<D("1e-25")
    if x["policy"]=="carry":
        # Opportunity-cost is a hypothetical whole-account annual simple hurdle,
        # not an observed interest rate or investment alternative.
        duration=D(end-start)/D(365);before=net/D(10000)
        rows.append({"period":p,"asset":x["asset"],"fee_per_leg":x["fee_per_leg"],"annualized_simple_break_even_hurdle":float(before/duration),"return_after_hypothetical_1pct_annual_hurdle":float(before-D("0.01")*duration),"return_after_hypothetical_2pct_annual_hurdle":float(before-D("0.02")*duration),"funding_reference_plus_minus_1pct_return_change_bound_hypothetical":float(short*sum((abs(M.pdaily[a][k-1][1]*M.pdaily[a][k][3]) for k in range(start*24+1,end*24)),D(0))*D("0.01")/D(10000))})
j={"status":"L1_INDEPENDENT_ENDPOINT_CARRY_AUDIT","actual_cases":len(prior["rows"]),"direct_checks":len(prior["rows"])*8+len(rows),"carry_hurdle_rows":rows,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Independent terminal spot/perp difference, funding direct sum, turnover and cost match all proxy ledger outputs. Hypothetical 1/2 percent annual whole-account hurdles and +/-1 percent reference price perturbation not observed rates or actual oracle bound. No opportunity-cost adjusted real profit claim."}
(P/"carry-direct-audit.json").write_text(json.dumps(j,sort_keys=True,indent=2))
print(j["status"],j["actual_cases"],j["direct_checks"])
for r in rows:
 if r["period"]=="annual_overlapping" and r["fee_per_leg"]=="0.00045":print(r)
