"""Independent arithmetic on observed-depth virtual adverse-cost stress, not a market forecast."""
import json,sqlite3,hashlib
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
raw=(P/"week-account-bridge-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="df2198bf3ac3a1e43714855dc7decb2bc55f6ffac92440da887ab44b6efb1c81"
book={x["decision_ns"]:x["book"] for x in json.loads(raw)["schedule"] if x["book_available"]}
db=sqlite3.connect((P/"week-price-stress-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
keys=[x[0] for x in db.execute("select distinct scenario from event order by scenario")];assert len(keys)==32
out={};checks=orders=0
for key in keys:
    cap,policy,s=key.split(":");stress=F(s)/10000;cash=F(cap);pos=F(0);path=[];endnav=None
    for seq,t,qty,notional,fee,flow,mark,c,p,e in db.execute("select seq,time_ns,qty,notional,fee,funding,mark,cash,pos,equity from event where scenario=? order by seq",(key,)):
        q,n,f,flow=map(F,(qty,notional,fee,flow))
        if q:
            b=book[t];assert b["event_ns"]<t and b["received_ns"]<t
            sign=1 if q>0 else -1;remaining=abs(q);base=F(0)
            for px,sz in b["asks" if sign>0 else "bids"]:
                z=min(F(sz),remaining);base+=F(px)*z;remaining-=z
                if not remaining:break
            assert remaining==0
            adverse=base*(1+sign*stress)
            assert n==sign*adverse and f==adverse*F("0.00045")
            orders+=1
        else:assert n==f==0
        pos+=q;cash+=-n-f+flow
        assert pos==F(p) and abs(cash-F(c))<F("1e-30")
        if mark is None: assert e is None;endnav=None
        else: endnav=cash+pos*F(mark);assert abs(endnav-F(e))<F("1e-30")
        path.append(q);checks+=1
    assert seq==10247
    out[(cap,policy,s)]=(path,endnav)
pairs=changed=lower=equal=higher=unknown=0
for cap,policy,s in out:
    if F(s)==0:continue
    a,nav_a=out[(cap,policy,"0")];b,nav_b=out[(cap,policy,s)]
    pairs+=1;changed+=int(a!=b)
    if nav_a is None or nav_b is None:unknown+=1;continue
    lower+=int(nav_b<nav_a);equal+=int(nav_b==nav_a);higher+=int(nav_b>nav_a)
db.close();assert checks==327936 and pairs==16
print(json.dumps(dict(status="L1_OBSERVED_ERROR_STRESS_INDEPENDENT_ACCOUNTING_CHECK",scenarios=len(keys),events=checks,independent_depth_cost_checks=orders,paired_cases=pairs,changed_quantity_paths=changed,stressed_final_sample_equity_lower=lower,stressed_final_sample_equity_equal=equal,stressed_final_sample_equity_higher=higher,unknown_final_sample_equity=unknown,scope="Recomputed static visible depth and adverse price adjustment with exact Fractions. Observed quote-print empirical P95 is used only as deterministic stress; same week as exploration, no causal fill attribution or guarantee, no actual market execution.",raw_rows_public=0,real_orders=0),sort_keys=True,indent=2))
