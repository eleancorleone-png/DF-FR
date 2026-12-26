"""Independent interval P&L decomposition for fixed completed exploratory cases."""
import importlib.util,json,math,statistics
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("orig",P/"pair-proxy-study.py")
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
ds,offset=M.load()
# Independent prior-only signal and timing construction, not a call to main schedule.
valid=[];rat=[]
for day in range(365):
    left=day*24;right=left+24
    valid.append(min(ds[a][i][2] for a in (0,1) for i in range(left,right))>0)
    rat.append(math.log(float(ds[1][right-1][1]))-math.log(float(ds[0][right-1][1])))
z={}
for day in range(30,365):
    x=rat[day-30:day]
    if all(valid[day-30:day]):
        avg=sum(x)/len(x);sd=math.sqrt(sum((v-avg)**2 for v in x)/len(x))
        if sd>0:z[day]=(x[-1]-avg)/sd
def episodes(start,end,policy):
    if policy=="cash":return []
    if policy.startswith("static"):return [(start,end-1,True,1)]
    res=[];entry=None;side=None;direction=None
    for i in range(start,end,24):
        s=z.get(i//24)
        if entry is not None:
            if s is None or abs(s)<=0.5 or s*direction<=0 or i-entry>=168:
                res.append((entry,i,False,side));entry=None
        elif s is not None and abs(s)>=2:
            direction=1 if s>0 else -1
            side=-direction if policy=="relative_reversion" else direction
            entry=i
    if entry is not None:res.append((entry,end-1,True,side))
    return res
prior=json.loads((P/"pair-proxy-summary.json").read_bytes());rows=[]
for x in prior["results"]:
    period=x["period"];policy=x["policy"];fee=D(x["fee_per_leg"]);start,end=M.PERIODS[period]
    equity=D(10000);gross=funding=fees=turnover=D(0);contrib=[];active=0
    ep=episodes(start,end,policy)
    for l,r,terminal,side in ep:
        o=[ds[a][l][0] for a in (0,1)]
        c=[ds[a][r][1 if terminal else 0] for a in (0,1)]
        n=equity/D(4)
        q=[(1 if policy=="static_two_long" else -side)*n/o[0],side*n/o[1]]
        g=sum(q[a]*(c[a]-o[a]) for a in (0,1))
        fu=-sum(q[a]*ds[a][i-1][1]*ds[a][i][3] for a in (0,1) for i in range(l+1,r+1))
        tr=sum(abs(q[a])*(o[a]+c[a]) for a in (0,1))
        ch=fee*tr
        equity+=g+fu-ch
        gross+=g;funding+=fu;fees+=ch;turnover+=tr
        active+=r-l+int(terminal)
        contrib.append(g+fu-ch)
    raw={"gross_return":gross/D(10000),"funding_return":funding/D(10000),"fees_over_initial":fees/D(10000),"turnover_over_initial":turnover/D(10000),"net_return":(equity-D(10000))/D(10000)}
    for k,v in raw.items():assert math.isclose(float(v),x[k],abs_tol=1e-12,rel_tol=1e-12),(period,policy,k,v,x[k])
    assert len(ep)==x["entries"]==x["exits"] and active==x["active_hours"]
    # No episode timestamps or raw source values public. Omit largest episode once as a
    # non-rerun additive concentration diagnostic; this is not an executable result.
    best=max(contrib,default=D(0));net=sum(contrib,D(0))
    rows.append({"period":period,"policy":policy,"fee_per_leg":str(fee),"episodes":len(ep),"positive_episodes":sum(v>0 for v in contrib),"negative_episodes":sum(v<0 for v in contrib),"gross_funding_break_even_bp":float((gross+funding)/turnover*10000) if turnover else None,"largest_episode_share_of_positive_sum":float(best/sum((v for v in contrib if v>0),D(0))) if best>0 else None,"additive_net_return_without_best_episode":float((net-best)/D(10000)) if contrib else 0.0,"identity_and_count_checks":8})
j={"status":"L1_INDEPENDENT_INTERVAL_DECOMPOSITION","cases":len(rows),"checks":sum(r["identity_and_count_checks"] for r in rows),"rows":rows,"scope":"Independent endpoint episode P&L, verified against incremental hourly ledger. Episode subtraction diagnostic is not a rerun, changes compounding and is not counterfactual strategy performance. No inference with only 4 and 7 timing episodes, no true historical execution cost or formal qualification.","raw_rows_public":0,"real_orders":0,"qualified_strategies":0}
(P/"pair-episode-audit.json").write_text(json.dumps(j,sort_keys=True,indent=2))
print(j["status"],j["cases"],j["checks"])
for r in rows:
    if r["policy"]=="opposite_same_timing" and r["fee_per_leg"]=="0.00045":print(r)
