"""Conservative intrahour equity/drawdown envelopes for existing annual virtual ledger.
Actual mark extrema and observed virtual cash, unknown path ordering; no liquidation model."""
import json,sqlite3
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent;H=3600000
def ro(name):return sqlite3.connect((P/name).resolve().as_uri()+"?mode=ro",uri=True)
markdb=ro("btc-year-mark-private.sqlite")
marks={t:(F(l),F(h)) for t,l,h in markdb.execute("select ts_ms,low,high from mark")};markdb.close()
db=ro("btc-year-virtual-account.sqlite");keys=[x[0] for x in db.execute("select distinct scenario from event order by scenario")]
assert len(keys)==32 and len(marks)==8760
summary=[];checked=0;events=0;negative=0;capbreach=0
for key in keys:
    initial=F(key.split(":")[0]);peak=peak_env=initial;dd=dd_env=F(0);by={}
    for t,kind,m,p,c,e in db.execute("select ts,kind,mark,pos,cash,equity from event where scenario=? order by seq",(key,)):
        by.setdefault(t//H*H,[]).append((kind,F(m),F(p),F(c),F(e)))
    assert set(by)==set(marks)
    for h,rs in sorted(by.items()):
        assert sum(x[0]==1 for x in rs)==1
        positions={x[2] for x in rs};assert len(positions)==1
        pos=rs[0][2];lo,hi=marks[h]
        prices=[lo,hi]+[r[1] for r in rs if r[0]==0];l,hp=min(prices),max(prices)
        cashmin=min(x[3] for x in rs);cashmax=max(x[3] for x in rs)
        elo=cashmin+min(pos*l,pos*hp);ehi=cashmax+max(pos*l,pos*hp)
        for _,m,p,c,e in rs:
            assert elo-F("1e-30")<=e<=ehi+F("1e-30")
            peak=max(peak,e);dd=max(dd,(peak-e)/peak)
            events+=1
        peak_env=max(peak_env,ehi);dd_env=max(dd_env,(peak_env-elo)/peak_env)
        negative+=int(elo<=0)
        # Conservative full-hour exposure envelope, not a real risk control.
        capbreach+=int(elo<=0 or abs(pos)*hp>elo)
        checked+=1
    assert dd_env+F("1e-30")>=dd
    if ":flat:" in key:assert dd_env==dd==0
    summary.append(dict(scenario=key,sampled_drawdown=str(dd),adverse_order_envelope=str(dd_env)))
db.close()
assert checked==32*8760 and events==32*9855
(P/"annual-risk-envelope-private.json").write_text(json.dumps(summary,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_ANNUAL_OHLC_ENVELOPE",scenarios=len(summary),hour_interval_checks=checked,event_containment_checks=events,strictly_wider_drawdown_envelopes=sum(F(x["adverse_order_envelope"])>F(x["sampled_drawdown"])+F("1e-30") for x in summary),nonpositive_lower_equity_hours=negative,conservative_over_one_times_exposure_hours=capbreach,flat_controls=8,real_orders=0,raw_rows_public=0,scope="Yearly virtual ledger, actual mark extremes and funding associated mark, conservative cash/price combination; no actual intrahour path ordering, continuous risk control, margin schedule or liquidation truth. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))
