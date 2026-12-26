"""Programmatic research-only annual ledger analysis; private numeric details."""
import json,sqlite3
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent
db=sqlite3.connect((P/"btc-year-virtual-account.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
scenarios=[x[0] for x in db.execute("select distinct scenario from event order by scenario")]
assert len(scenarios)==32
old={x["scenario"]:x for x in json.loads((P/"btc-year-virtual-account-private-summary.json").read_text())}
out=[];count=0
for key in scenarios:
    cap,policy,fee=key.split(":");initial=F(cap);peak=initial;dd=F(0);fees=F(0);funding=F(0);turnover=F(0);orders=0;pos=F(0)
    for seq,t,kind,m,px,q,notional,cost,flow,p,c,e in db.execute("select seq,ts,kind,mark,execution_proxy,qty,notional,fee,funding,pos,cash,equity from event where scenario=? order by seq",(key,)):
        q,notional,cost,flow,p,c,e=map(F,(q,notional,cost,flow,p,c,e))
        peak=max(peak,e);dd=max(dd,(peak-e)/peak);fees+=cost;funding+=flow;turnover+=abs(notional);orders+=int(q!=0);pos+=q;count+=1
        assert pos==p
    assert seq==9854 and pos==0
    orig=old[key]
    assert abs(F(orig["ending_equity"])-e)<=F("1e-30") and abs(F(orig["event_sampled_drawdown"])-dd)<=F("1e-30") and F(orig["fees"])==fees and F(orig["funding"])==funding and orig["virtual_orders"]==orders
    out.append(dict(cap=int(cap),policy=policy,fee=fee,return_ratio=str((e-initial)/initial),drawdown=str(dd),fee_ratio=str(fees/initial),funding_ratio=str(funding/initial),turnover_ratio=str(turnover/initial),orders=orders))
db.close();assert count==315360
group={(x["cap"],x["policy"],x["fee"]):x for x in out}
def ret(cap,policy,fee):return F(group[cap,policy,fee]["return_ratio"])
policies=("flat","fixed_long","fixed_short","lagged_direction")
caps=(1000,10000,100000,1000000)
low,high="0.0005","0.0025"
assert all(ret(c,"flat",f)==0 for c in caps for f in (low,high))
signflip=sum((ret(c,p,low)>0)!=(ret(c,p,high)>0) for c in caps for p in policies if p!="flat")
noncash_positive={f:sum(ret(c,p,f)>0 for c in caps for p in policies if p!="flat") for f in (low,high)}
rank_changes=0
for c in caps:
    lowrank=sorted(policies,key=lambda p:(ret(c,p,low),p))
    highrank=sorted(policies,key=lambda p:(ret(c,p,high),p))
    rank_changes+=int(lowrank!=highrank)
(P/"annual-account-analysis-private.json").write_text(json.dumps(out,indent=2,sort_keys=True))
print(json.dumps(dict(status="L1_ANNUAL_LEDGER_CROSSCHECK",scenarios=len(out),events_checked=count,metrics_independent_match=True,flat_controls=8,positive_to_nonpositive_or_reverse_across_fee_stress=signflip,fee_stress_ordering_changes=rank_changes,noncash_positive_scenarios_by_hypothetical_fee=noncash_positive,real_orders=0,raw_rows_public=0,scope="Retrospective hypothetical annual ledger with trade-hour opening-price execution and fee stress, no actual depth/fill or statistical qualification. Counts alone do not measure alpha; caps are not independent assets."),sort_keys=True,indent=2))
