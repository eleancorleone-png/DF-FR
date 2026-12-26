"""Actual spot/perpetual aggregate price/funding decomposition, hypothetical virtual accounts."""
import importlib.util,datetime as dt,json,hashlib,math
from decimal import Decimal as D
from pathlib import Path
import pandas as pd
P=Path(__file__).resolve().parent
def imp(n,f):
 s=importlib.util.spec_from_file_location(n,P/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=imp("pair_study","pair-proxy-study.py");K=imp("spot_study","kraken-pair-transfer.py")
pdaily,perp=M.load();dates,spot=K.unpack()
td=[dt.date(2025,11,1)+dt.timedelta(days=i) for i in range(365)]
sidx={d:i for i,d in enumerate(dates)}
assert all(d in sidx for d in td)
PERIODS={"q1":("2025-11-01","2026-02-01"),"q2":("2026-02-01","2026-05-01"),"q3":("2026-05-01","2026-08-01"),"q4":("2026-08-01","2026-11-01"),"annual_overlapping":("2025-11-01","2026-11-01")}
COSTS=("0","0.00045","0.001","0.0025")
df=pd.read_parquet(P/"ohlcv_1h.parquet");high=[[D(str(x)) for x in df[df.coin==a].sort_values("open_time_ms").high] for a in M.ASSETS]
def run(a,start,end,policy,fee):
    initial=D(10000);sp0=spot[a][sidx[td[start]]][0];pp0=pdaily[a][start*24][0]
    q=initial/D(2)/(sp0+pp0) if policy!="cash" else D(0)
    qp=-q if policy=="carry" else D(0)
    assert q>=0 and qp<=0 and (q*sp0+abs(qp)*pp0)<=initial/D(2)+D("1e-28")
    fee_open_spot=q*sp0*fee;fee_open_perp=abs(qp)*pp0*fee
    fees=fee_open_spot+fee_open_perp
    turnover=q*sp0+abs(qp)*pp0
    funding=D(0);funding_positive=funding_negative=D(0);fc=0
    # Separate hypothetical collateral reserve, no cross-venue automatic transfers.
    reserve=initial/D(4);minreserve=reserve-fee_open_perp
    peak=initial;dd=D(0);checks=0;zero_volume=0;basis_checks=0
    prev_sp=sp0;prev_pp=pp0;inc_sp=inc_pp=D(0)
    last_sp=last_pp=None
    for d in range(start,end):
        for i in range(d*24,(d+1)*24):
            if pdaily[a][i][2]==0:zero_volume+=1
            if i>start*24 and qp:
                event=-qp*pdaily[a][i-1][1]*pdaily[a][i][3]
                funding+=event;fc+=1
                if event>0:funding_positive+=event
                if event<0:funding_negative+=event
            # High is observed perpetual TRADE price, not mark or legal maintenance rule.
            if qp:minreserve=min(minreserve,reserve+qp*(high[a][i]-pp0)+funding-fee_open_perp)
        sc=spot[a][sidx[td[d]]][1];pc=pdaily[a][(d+1)*24-1][1]
        inc_sp+=q*(sc-prev_sp);inc_pp+=qp*(pc-prev_pp)
        sg=q*(sc-sp0);pg=qp*(pc-pp0)
        assert abs(inc_sp-sg)<D("1e-25") and abs(inc_pp-pg)<D("1e-25");checks+=2
        if policy=="carry":
            basis=q*((pp0-sp0)-(pc-sc))
            assert abs(sg+pg-basis)<D("1e-25");basis_checks+=1
        if d==end-1:
            fee_close_spot=q*sc*fee;fee_close_perp=abs(qp)*pc*fee
            fees+=fee_close_spot+fee_close_perp;turnover+=q*sc+abs(qp)*pc
            if qp:minreserve=min(minreserve,reserve+pg+funding-fee_open_perp-fee_close_perp)
        nav=initial+sg+pg+funding-fees
        assert nav>0
        peak=max(peak,nav);dd=max(dd,(peak-nav)/peak)
        last_sp=sg;last_pp=pg;prev_sp=sc;prev_pp=pc
        checks+=1
    assert abs(funding-funding_positive-funding_negative)<D("1e-25")
    net=last_sp+last_pp+funding-fees
    assert abs(nav-initial-net)<D("1e-25")
    return {"days":end-start,"spot_pnl_over_initial":float(last_sp/initial),"perp_pnl_over_initial":float(last_pp/initial),"basis_or_gross_price_pnl_over_initial":float((last_sp+last_pp)/initial),"funding_over_initial":float(funding/initial),"positive_funding_over_initial":float(funding_positive/initial),"negative_funding_over_initial":float(funding_negative/initial),"fees_over_initial":float(fees/initial),"net_return":float(net/initial),"turnover_over_initial":float(turnover/initial),"break_even_fee_bp":float((last_sp+last_pp+funding)/turnover*10000) if turnover else None,"sampled_daily_drawdown":float(dd),"adverse_perp_trade_price_reserve_fraction":float(minreserve/reserve) if qp else None,"funding_events":fc,"zero_volume_perp_hours_in_window":zero_volume,"economic_checks":checks+basis_checks+2}
def main():
    rows=[]
    for p,(s,e) in PERIODS.items():
        start=(dt.date.fromisoformat(s)-td[0]).days;end=(dt.date.fromisoformat(e)-td[0]).days
        for a in (0,1):
            for fee in COSTS:
                for policy in ("carry","same_quantity_spot_only","cash"):
                    x=run(a,start,end,policy,D(fee));y=run(a,start,end,policy,D(fee));assert x==y
                    rows.append({"period":p,"asset":M.ASSETS[a],"fee_per_leg":fee,"policy":policy,**x})
    j={"status":"L1_ACTUAL_STRUCTURAL_CARRY_DECOMPOSITION","cases":len(rows),"exact_repeats":len(rows),"economic_identity_checks_first_pass":sum(r["economic_checks"] for r in rows),"rows":rows,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Hypothetical same base quantity long spot Kraken/short perp Hyperliquid, actual daily/1h source prices and nominal rates, proxy USDC=USD and prior perp close funding reference, fixed friction, no transfer/custody/margin/liquidation truth or historical account fees. Perp trade high reserve diagnostic is not mark price liquidation evidence. Annual cohort overlaps quarters. No eligibility."}
    (P/"carry-proxy-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2))
    print(j["status"],j["cases"],j["economic_identity_checks_first_pass"])
    for r in rows:
        if r["policy"]=="carry" and r["fee_per_leg"]=="0.001":print(r["period"],r["asset"],round(r["net_return"],5),round(r["basis_or_gross_price_pnl_over_initial"],5),round(r["funding_over_initial"],5),round(r["adverse_perp_trade_price_reserve_fraction"],3))
if __name__=="__main__":main()
