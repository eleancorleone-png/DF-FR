"""Current public Hyperliquid rule counterfactual on frozen historical virtual path.
Not a historical rules attestation, leverage instruction, or actual liquidation simulation."""
import sqlite3,json,hashlib
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent
m=json.loads((P/"current-public-meta-summary.json").read_bytes());raw=(P/"current-public-meta.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==m["source_sha256"]
tier=m["btc"]["tiers"];bounds=[F(x["lowerBound"]) for x in tier];rates=[F(1,2*int(x["maxLeverage"])) for x in tier]
assert bounds[0]==0 and bounds==sorted(set(bounds)) and rates==sorted(rates) and m["btc"]["name"]=="BTC"
deduct=[F(0)]
for i in range(1,len(bounds)):deduct.append(deduct[-1]+bounds[i]*(rates[i]-rates[i-1]))
def maintenance(n):
    assert n>=0;i=max(i for i,b in enumerate(bounds) if n>=b);return n*rates[i]-deduct[i]
def independent(n):
    return sum(max(F(0),min(n,bounds[i+1] if i+1<len(bounds) else n)-lo)*rates[i] for i,lo in enumerate(bounds))
controls=0
for b in bounds:
    for n in (max(0,b-F(1)),b,b+1):
        assert maintenance(n)==independent(n) and maintenance(n)>=0;controls+=1
db=sqlite3.connect((P/"native-causal-virtual-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
keys=[r[0] for r in db.execute("select distinct scenario from ledger order by scenario")]
fee_current=F("0.00045") # documented current ordinary base taker fee, not past account eligibility
grid=10**int(m["btc"]["szDecimals"])
checks=0;grid_mismatch=0;fee_changes=0;nonpositive=0;counter_nonpositive=0;threshold_crossing=0;details=[]
for key in keys:
    shift=F(0);min_buffer=None;min_alt=None
    for kind,mark,q,n,fee,pos,eq in db.execute("select kind,mark,qty,notional,fee,pos,equity from ledger where scenario=? order by seq",(key,)):
        q,n,fee,pos,eq=map(F,(q,n,fee,pos,eq))
        if q:
            grid_mismatch+=int((abs(q)*grid).denominator!=1)
            alt=abs(n)*fee_current;shift+=fee-alt;fee_changes+=int(fee!=alt)
        if mark is None:assert pos==0;continue
        size=abs(pos)*F(mark);req=maintenance(size);assert req==independent(size);checks+=1
        threshold_crossing+=int(size>=bounds[-1] and len(bounds)>1)
        b=eq-req;alt=eq+shift-req;nonpositive+=int(b<=0);counter_nonpositive+=int(alt<=0)
        min_buffer=b if min_buffer is None else min(min_buffer,b);min_alt=alt if min_alt is None else min(min_alt,alt)
    details.append(dict(scenario=key,documented_current_mark_margin_buffer_min=str(min_buffer),fee_only_current_counterfactual_buffer_min=str(min_alt)))
db.close();(P/"documented-rule-counterfactual-private.json").write_text(json.dumps(details,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_CURRENT_DOCUMENTED_RULE_COUNTERFACTUAL",scenarios=len(keys),sampled_maintenance_checks=checks,synthetic_margin_boundary_controls=controls,active_quantity_changes_not_on_current_size_grid=grid_mismatch,fee_changes_under_current_base_rate=fee_changes,observed_path_nonpositive_maintenance_buffers=nonpositive,fee_only_counterfactual_nonpositive_buffers=counter_nonpositive,upper_tier_sampled_events=threshold_crossing,real_orders=0,raw_rows_public=0,scope="Current public tier formula and fee table snapshot applied only as counterfactual to fixed past proxy quantities/cash/mark samples; no claim current rules were historic or feasible exit/liquidation. No account fee inquiry or leverage.",references=["https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees","https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margin-tiers","https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications"]),sort_keys=True,indent=2))
