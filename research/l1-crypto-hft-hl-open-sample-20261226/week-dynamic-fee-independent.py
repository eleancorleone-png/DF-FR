"""Independent read-only check of full virtual dynamic fee re-execution.
Current documented fee table; no historical applicability or actual fills claimed.
"""
import json,sqlite3
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent
db=sqlite3.connect((P/"week-dynamic-fee-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
keys=[r[0] for r in db.execute("select distinct scenario from event order by scenario")];assert len(keys)==32
dayns=86400*10**9
checks=fees_checked=daychanges=0;details={}
for key in keys:
    cap,policy,mode=key.split(":");last=None;prev=None;totals={};cash=F(cap);pos=F(0);fee_total=F(0);highest=0;qtyseq=[]
    for seq,t,mark,qty,nt,fee,flow,c,p,e in db.execute("select seq,time_ns,mark,qty,notional,fee,funding,cash,pos,equity from event where scenario=? order by seq",(key,)):
        day=t//dayns
        if day!=last:
            vol=sum((v for dt,v in totals.items() if day-14<=dt<day),F(0))
            bp=45
            if mode=="rolling_current":
                for threshold,b in [(5_000_000,40),(25_000_000,35),(100_000_000,30),(500_000_000,28),(2_000_000_000,26),(7_000_000_000,24)]:
                    if vol>threshold:bp=b
            daychanges+=int(prev is not None and prev!=bp);prev=bp;last=day
        n=F(nt);q=F(qty);fee=F(fee);fund=F(flow)
        assert fee==abs(n)*F(bp,100000);totals[day]=totals.get(day,F(0))+abs(n)
        cash+=-n-fee+fund;pos+=q;fee_total+=fee
        assert abs(cash-F(c))<=F("1e-30") and pos==F(p)
        if mark is None: assert e is None
        else: assert abs(cash+pos*F(mark)-F(e))<=F("1e-30")
        qtyseq.append((q,n));fees_checked+=int(n!=0);checks+=1
    assert seq==10247
    details[(cap,policy,mode)]=(qtyseq,fee_total)
pairs=changed=less=equal=more=0
for cap,policy,mode in details:
    if mode!="rolling_current":continue
    a,af=details[(cap,policy,"base_current")];b,bf=details[(cap,policy,"rolling_current")]
    pairs+=1;changed+=int(a!=b);less+=int(bf<af);equal+=int(bf==af);more+=int(bf>af)
db.close();assert checks==327936 and pairs==16
print(json.dumps(dict(status="L1_INDEPENDENT_DYNAMIC_TIER_LEDGER_READBACK",scenarios=32,checks=checks,fee_postings_checked=fees_checked,utc_tier_transitions=daychanges,paired_account_policy_cases=pairs,pairs_with_changed_quantity_or_notional_path=changed,pairs_rolling_total_fee_lower=less,pairs_equal_total_fee=equal,pairs_rolling_total_fee_higher=more,source="https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",raw_rows_public=0,real_orders=0,scope="Independent Fraction checks on two actually rerun virtual modes. Current base fee versus rolling prior 14 UTC-day volume with initial empty history, no account discounts. Native static observed-depth proxy; historical fee applicability, market reaction and executable results remain unproved."),sort_keys=True,indent=2))
