"""Reuse monthly L1 ledger semantics on the full one-year same-market data.
Fictional hourly execution proxy and hypothetical fee stresses; no real orders.
"""
import sqlite3,json
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent;H=3600000
def ro(name):return sqlite3.connect((P/name).resolve().as_uri()+"?mode=ro",uri=True)
def load():
    db=ro("year-private.sqlite");trade={t:(D(o),D(c)) for t,o,c in db.execute("select ts_ms,open,close from bar where symbol='BTCUSDT'")};db.close()
    db=ro("btc-year-mark-private.sqlite");mark={t:D(p) for t,p in db.execute("select ts_ms,open from mark")};db.close()
    db=ro("btc-year-funding-private.sqlite");fund={t:(D(r),D(p)) for t,r,p in db.execute("select distinct ts_ms,rate,associated_mark from settlement")};db.close()
    assert set(trade)==set(mark) and len(trade)==8760 and len(fund)==1095
    assert sorted(trade)==list(range(min(trade),max(trade)+H,H))
    return trade,mark,fund
def run():
    trade,mark,fund=load();start,end=min(trade),max(trade)
    schedule=sorted([(t,1) for t in trade]+[(t,0) for t in fund]);assert len(schedule)==9855
    db=sqlite3.connect(P/"btc-year-virtual-account.sqlite")
    db.execute("pragma synchronous=FULL")
    db.execute("create table if not exists event(scenario text,seq integer,ts integer,kind integer,mark text,execution_proxy text,qty text,notional text,fee text,funding text,pos text,cash text,equity text,primary key(scenario,seq))")
    new=dup=checks=0;flat=0;details=[];outside_cap=0
    with localcontext() as ctx:
        ctx.prec=55
        for capital in (1000,10000,100000,1000000):
            for policy in ("flat","fixed_long","fixed_short","lagged_direction"):
                for cost in (D(".0005"),D(".0025")):
                    key=f"{capital}:{policy}:{cost}";cash=peak=D(capital);pos=D(0);fees=flows=dd=D(0);orders=active_fund=0
                    cf,pf=F(capital),F(0)
                    with db:
                        for seq,(t,kind) in enumerate(schedule):
                            qty=notional=fee=flow=D(0);execution=None
                            if kind==0:
                                rate,m=fund[t];flow=-pos*m*rate;cash+=flow;flows+=flow;active_fund+=int(pos!=0)
                                assert F(flow)==-pf*F(m)*F(rate)
                            else:
                                m=mark[t];ix=(t-start)//H
                                if ix%8==1 or t==end:
                                    # No target change at a reported funding time, including small offsets.
                                    assert all(abs(t-ft)>1000 for ft in fund)
                                    execution=trade[t][0];target=D(0);direction=0
                                    if t!=end and ix>=49:
                                        if policy=="fixed_long":direction=1
                                        elif policy=="fixed_short":direction=-1
                                        elif policy=="lagged_direction":direction=1 if trade[t-2*H][1]>trade[t-49*H][1] else -1
                                        target=(D(capital)*D(".1")*direction/execution).quantize(D(".000001"),rounding=ROUND_DOWN)
                                    qty=target-pos;notional=qty*execution;fee=abs(notional)*cost;cash-=notional+fee;pos+=qty;fees+=fee;orders+=int(qty!=0)
                                    assert F(notional)==F(qty)*F(execution) and F(fee)==abs(F(notional))*F(cost)
                            eq=cash+pos*m;peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
                            outside_cap+=int(eq<=0 or abs(pos*m)>eq)
                            cf+=-F(notional)-F(fee)+F(flow);pf+=F(qty)
                            assert abs(cf-F(cash))<=F("1e-30") and pf==F(pos) and abs(cf+pf*F(m)-F(eq))<=F("1e-30")
                            v=(key,seq,t,kind,str(m),str(execution) if execution is not None else None,str(qty),str(notional),str(fee),str(flow),str(pos),str(cash),str(eq))
                            old=db.execute("select * from event where scenario=? and seq=?",v[:2]).fetchone()
                            if old is None:db.execute("insert into event values(?,?,?,?,?,?,?,?,?,?,?,?,?)",v);new+=1
                            elif old==v:dup+=1
                            else:raise ValueError("LEDGER_CONFLICT")
                            checks+=1
                    assert pos==0
                    if policy=="flat":assert eq==D(capital) and fees==flows==orders==0;flat+=1
                    details.append(dict(scenario=key,ending_equity=str(eq),event_sampled_drawdown=str(dd),funding=str(flows),fees=str(fees),virtual_orders=orders,active_funding_events=active_fund))
    assert len(details)==32 and checks==32*9855
    assert db.execute("pragma integrity_check").fetchone()==("ok",) and db.execute("select count(*) from event").fetchone()[0]==checks
    db.close()
    (P/"btc-year-virtual-account-private-summary.json").write_text(json.dumps(details,sort_keys=True,indent=2))
    return dict(status="L1_ANNUAL_REAL_REFERENCE_VIRTUAL_LEDGER",scenarios=32,capital_arms=4,fee_stress_arms=2,flat_controls=flat,events_per_scenario=len(schedule),independent_fraction_checks=checks,new=new,duplicates=dup,sampled_nonpositive_equity_or_over_one_times_exposure=outside_cap,virtual_orders=sum(x["virtual_orders"] for x in details),active_virtual_funding_events=sum(x["active_funding_events"] for x in details),real_orders=0,raw_rows_public=0,scope="Same market annual traded-price opening proxy, hourly mark and official associated funding marks; 10% initial capital hypothetical target/1e-6 arithmetic grid, fee assumptions not historical schedules, no depth/certain fills, liquidation or strategy promotion; sampled equity/exposure is diagnostic only. Binance Vision CC BY-NC-SA 4.0.")
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
