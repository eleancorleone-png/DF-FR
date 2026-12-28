#!/usr/bin/env python3
import sys, hashlib, json, math, statistics, random
from pathlib import Path
from datetime import datetime, timezone
sys.dont_write_bytecode=True
ROOT=Path("/home/northstarlab/df-fr-ebr-r-faber-industry10-20261228-private")
SOURCE_SHA="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
BASE_RECEIPT_SHA="cbcc034711cd745f704a7ff56b6edfa6b294f9dd2328538b9c3d63a3291e2fae"
STUDY_SHA="c7bc6843cb51d39309ef3599b997ae1331e6f9c8b432e7afe60fb958e87d175f"
def sha(b):return hashlib.sha256(b).hexdigest()
def policy(rank, incumbents):
    if sorted(rank)!=list(range(10)) or any(i not in range(10) for i in incumbents) or len(incumbents) not in (0,3):raise ValueError("rank/state")
    keep=set(incumbents).intersection(rank[:5])
    for j in rank:
        if len(keep)==3:break
        keep.add(j)
    assert len(keep)==3
    return keep
def preflight():
    a=policy(list(range(10)),set());assert a=={0,1,2}
    b=policy([3,4,0,1,2,5,6,7,8,9],a);assert b==a
    c=policy([3,4,5,6,7,0,1,2,8,9],b);assert c=={3,4,5}
    d=policy([6,3,7,0,5,4,1,2,8,9],c);assert d=={3,5,6}
    try:policy([0]*10,a)
    except ValueError:pass
    else:raise AssertionError("invalid ranking failed to reject")
    assert len(d)==3 and sum(1/3 for _ in d)==1
    return {"status":"PASS","controls":6}
def qtile(s,q):
    s=sorted(s);n=(len(s)-1)*q;i=int(n);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(n-i)
def circular_boot(v,draws,n):
    # All windows divisible by 12. Sum fixed circular 12-month blocks.
    b=[sum(v[(i+j)%n] for j in range(12)) for i in range(n)]
    x=[sum(b[k] for k in row)/n for row in draws]
    return [qtile(x,.025),qtile(x,.975)]
def execute():
    source=(ROOT/"source.zip").read_bytes();receipt_b=(ROOT/"receipt.json").read_bytes();code=(ROOT/"study.py").read_bytes()
    assert sha(source)==SOURCE_SHA and sha(receipt_b)==BASE_RECEIPT_SHA and sha(code)==STUDY_SHA
    ctx={"__name__":"faber_reuse","__file__":str(ROOT/"study.py")}
    exec(compile(code,str(ROOT/"study.py"),"exec"),ctx)
    rows=ctx["parse"](source); base=json.loads(receipt_b); result={}; checks=0; diffmax=0
    for window,start,end in [("paper_period",192801,200912),("later_exposed_window",201001,201912)]:
        dates=list(ctx["month_range"](start,end));n=len(dates); state=set(); paths={"strict":[],"hold5":[]}
        for t in dates:
            rank=sorted(range(10),key=lambda j:(-ctx["scores"](rows,t,"combo")[j],j))
            state=policy(rank,state)
            for a,s in [("strict",set(rank[:3])),("hold5",state)]:
                w=[1/3 if j in s else 0. for j in range(10)]
                assert len(s)==3 and abs(sum(w)-1)<1e-12
                checks+=2
                paths[a].append(w)
        paths_result={}
        gts={}
        for name,ws in paths.items():
            drift=[0.]*10;old=None;g=[];turn=[];member=[]
            for t,w in zip(dates,ws):
                gross,T,newdr=ctx["step"](w,drift,rows[t],0,old is None)
                if old is not None: member.append(sum(abs(a-b) for a,b in zip(w,old))/2)
                g.append(gross);turn.append(T);drift=newdr;old=w
                checks+=3
            for c in [0,.001,.0025,.005]:
                seq=[(1-c*T)*(1+v)-1 for T,v in zip(turn,g)]
                stats=ctx["summarize"](seq,turn,member,dates)
                stats.pop("year_return")
                if name=="strict":
                    prior=base[window]["results"][f"combo:3:{c}"]
                    for k in ["cagr","ann_vol_sample","max_month_end_dd","annual_gross_drift_l1","annual_membership_oneway"]:
                        d=abs(stats[k]-prior[k]);diffmax=max(diffmax,d);assert d<1e-11,(window,k,c,d);checks+=1
                paths_result[f"{name}:{c}"]=stats
            gts[name]=g,turn
        # Same random draws shared across costs within each window.
        rng=random.Random(20261228)
        assert n%12==0
        draws=[[rng.randrange(n) for _ in range(n//12)] for j in range(2000)]
        gs,ts=gts["strict"];gh,th=gts["hold5"]
        gross_d=[math.log1p(a)-math.log1p(b) for a,b in zip(gh,gs)]
        diffs={}
        for c in [0,.001,.0025,.005]:
            fee_d=[math.log1p(-c*a)-math.log1p(-c*b) for a,b in zip(th,ts)]
            paired=[math.log((1-c*a)*(1+g))-math.log((1-c*b)*(1+h)) for a,b,g,h in zip(th,ts,gh,gs)]
            assert max(abs(a-b-d) for a,b,d in zip(paired,gross_d,fee_d))<1e-13
            checks+=n
            ci=circular_boot(paired,draws,n)
            diffs[str(c)]={"net_log_monthly_mean_bps":1e4*statistics.mean(paired),"gross_log_monthly_mean_bps":1e4*statistics.mean(gross_d),"fee_log_monthly_mean_bps":1e4*statistics.mean(fee_d),"paired_12m_2000_percentile_ci_bp":[1e4*x for x in ci],"cagr_delta":paths_result[f"hold5:{c}"]["cagr"]-paths_result[f"strict:{c}"]["cagr"],"equal_reference_cagr":base[window]["results"][f"combo:10:{c}"]["cagr"]}
        result[window]={"months":n,"policies":paths_result,"paired_differences":diffs,"full_exposure_months":2*n,"membership_changes_strict_vs_hold5":sum(a!=b for a,b in zip(paths["strict"],paths["hold5"]))}
    return {"status":"ACTUAL_FIXED_RULE_HISTORICAL_COMPARISON","source_sha256":SOURCE_SHA,"base_receipt_sha256":BASE_RECEIPT_SHA,"study_source_sha256":STUDY_SHA,"source_gets":0,"checks":checks,"strict_aggregate_max_abs":diffmax,"preflight":preflight(),"results":result,"real_orders":0}
if __name__=="__main__":
    p=preflight()
    if sys.argv[1]=="check":print(json.dumps(p));sys.exit(0)
    if sys.argv[1]!="actual":raise ValueError("mode")
    out=execute()
    with open("receipt.json","x",encoding="utf-8") as f:json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps({"output_sha256":sha(Path("receipt.json").read_bytes()),"bytes":Path("receipt.json").stat().st_size,"result":out}))
