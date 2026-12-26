"""Current documented *hypothetical* rolling-volume fee tiers on fixed observed-depth virtual paths.
https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees
No actual account, staking, referral, maker, builder or HIP-3 fees. Empty initial rolling history assumed.
Repricing is not a rerun; budget/quantity might change if fee changed at simulation decision.
"""
from fractions import Fraction as F
from datetime import datetime,timezone,timedelta
import sqlite3,json,collections
from pathlib import Path
P=Path(__file__).resolve().parent
S=[(0,F("0.00045")),(5_000_000,F("0.00040")),(25_000_000,F("0.00035")),(100_000_000,F("0.00030")),(500_000_000,F("0.00028")),(2_000_000_000,F("0.00026")),(7_000_000_000,F("0.00024"))]
def tier(volume):
    return max(i for i,(v,f) in enumerate(S) if i==0 or volume>v)
def prior(day,history):return sum((history.get(day-timedelta(days=i),F(0)) for i in range(1,15)),F(0))
controls=0
for i,(threshold,rate) in enumerate(S[1:],1):
    assert tier(F(threshold))==i-1 and tier(F(threshold)+F("0.00001"))==i
    controls+=2
d=datetime(2026,12,3,tzinfo=timezone.utc).date()
assert prior(d,{d:F(100),d-timedelta(days=1):F(2),d-timedelta(days=14):F(10),d-timedelta(days=15):F(1000)})==12;controls+=1
db=sqlite3.connect((P/"week-virtual-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
keys=[x[0] for x in db.execute("select distinct scenario from event order by scenario")];assert len(keys)==32
private=[];orders=checks=transitions=flat=0
for key in keys:
    history=collections.defaultdict(F);prior_fee=base_fee=dynamic_fee=delta=F(0);last=None;last_tier=0;max_tier=0;cash=F(key.split(":")[0]);pos=F(0);known=0
    counts=collections.Counter()
    for t,qty,notional,fee,funding,mark,original_cash,original_equity in db.execute("select time_ns,qty,notional,fee,funding,mark,cash,equity from event where scenario=? order by seq",(key,)):
        day=datetime.fromtimestamp(t//10**9,timezone.utc).date()
        if day!=last:
            v=prior(day,history);k=tier(v);transitions+=int(last is not None and last_tier!=k);last=day;last_tier=k;max_tier=max(max_tier,k)
        n=abs(F(notional));orig=F(fee);dyn=n*S[k][1]
        if n: orders+=1;counts[str(k)]+=1
        if not n: assert orig==dyn==0
        history[day]+=n;prior_fee+=orig;base_fee+=n*S[0][1];dynamic_fee+=dyn
        cash+=-F(notional)-dyn+F(funding);pos+=F(qty);delta+=orig-dyn
        assert abs(cash-(F(original_cash)+delta))<=F("1e-30")
        assert dynamic_fee<=base_fee
        if mark is None:
            assert original_equity is None
        else:
            assert abs(cash+pos*F(mark)-(F(original_equity)+delta))<=F("1e-30");known+=1
        checks+=1
    if ":flat:" in key: assert prior_fee==base_fee==dynamic_fee==0;flat+=1
    private.append(dict(scenario=key,highest_hypothetical_tier=max_tier,base_fee=str(base_fee),tier_fee=str(dynamic_fee),prior_fee=str(prior_fee),tier_trade_counts=dict(counts),known_equities=known))
db.close();assert checks==327936 and orders==644 and flat==8
(P/"week-fee-tier-counterfactual-private.json").write_text(json.dumps(private,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_CURRENT_RULE_FIXED_PATH_VOLUME_TIER_COUNTERFACTUAL",scenarios=len(private),event_checks=checks,static_proxy_orders=orders,flat_controls=flat,cutoff_and_window_controls=controls,utc_day_tier_transitions=transitions,scenarios_reaching_above_base=sum(x["highest_hypothetical_tier"]>0 for x in private),highest_modeled_tier=max(x["highest_hypothetical_tier"] for x in private),raw_rows_public=0,real_orders=0,scope="Current public base taker tier table, strict > thresholds, prior 14 UTC days volume, empty prehistory, no spot/staking/referral/HIP3/builder fee. Exact fixed-path accounting counterfactual, not a decision rerun, no historical applicability or real capacity proof.",source="https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees"),sort_keys=True,indent=2))
