"""Programmatic observed-sample metrics with explicit missing NAV, not silent zero/fill."""
import sqlite3,json
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent
db=sqlite3.connect((P/"week-virtual-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
keys=[r[0] for r in db.execute("select distinct scenario from event order by scenario")]
assert len(keys)==32
summary=[];checks=0;missing=0;stale=0
for key in keys:
    initial=F(key.split(":")[0]);cash=initial;position=F(0);peak=initial;dd=F(0);known=unknown=0;funds=fees=F(0)
    for seq,kind,status,mark,qty,n,fee,flow,pos,c,e in db.execute("select seq,kind,status,mark,qty,notional,fee,funding,pos,cash,equity from event where scenario=? order by seq",(key,)):
        q,n,fee,flow,pos,c=map(F,(qty,n,fee,flow,pos,c))
        cash+=-n-fee+flow;position+=q
        assert abs(cash-c)<=F("1e-30") and position==pos
        if status=="REJECT_UNAVAILABLE_BOOK_OR_MARK":
            assert qty==str(q) or F(qty)==q
            assert q==n==fee==0;stale+=1
        if mark is None:
            assert e is None and status in ("REJECT_UNAVAILABLE_BOOK_OR_MARK","FUNDING_MISSING_REFERENCE_FLAT");unknown+=1;missing+=1
        else:
            assert e is not None;equity=F(e);assert abs(cash+position*F(mark)-equity)<=F("1e-30")
            peak=max(peak,equity);dd=max(dd,(peak-equity)/peak);known+=1
        funds+=flow;fees+=fee;checks+=1
    assert seq==10247 and known+unknown==10248
    summary.append(dict(scenario=key,known_equity_samples=known,missing_equity_samples=unknown,observed_sample_drawdown=str(dd),continuous_drawdown="UNKNOWN",fees=str(fees),funding_oracle_proxy=str(funds)))
db.close();assert checks==327936 and missing==128 and stale==448
(P/"week-ledger-risk-private.json").write_text(json.dumps(summary,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_WEEK_INDEPENDENT_RISK_READ_MODEL",scenarios=len(summary),independent_ledger_event_checks=checks,stale_rejected_events=stale,unknown_equity_samples=missing,scenarios_with_missing_equity=sum(x["missing_equity_samples"]>0 for x in summary),continuous_drawdown_unknown=len(summary),real_orders=0,raw_rows_public=0,scope="Independent Fraction accounting on week stored ledger; observed-sample drawdown only; missing mark not filled, no claim of continuous risk or liquidation."),sort_keys=True,indent=2))
