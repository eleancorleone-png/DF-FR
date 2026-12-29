"""DF-FR bounded historical D/P portfolio-layer research. No data download."""
import argparse,csv,hashlib,importlib.util,io,json,math,os,random,statistics,sys,zipfile
from pathlib import Path
from decimal import Decimal
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
ZIP_BYTES=198099
SEED="DF-FR-KET-DP-WIDE-NURTURE-V1"
COST=(0,10,25,50)
ARM=("RNG","ECON","KNOW","CULTIVATE")
# 6 original disjoint author categories: zero dividend and positive dividend quintiles.
SLEEVES=("ZERO","Q1","Q2","Q3","Q4","Q5")
SUPPORT={x:(i,) for i,x in enumerate(SLEEVES)}
SUPPORT.update({a+"+"+b:(SLEEVES.index(a),SLEEVES.index(b)) for a,b in
 [("Q1","Q2"),("Q2","Q3"),("Q3","Q4"),("Q4","Q5"),("ZERO","Q1"),("ZERO","Q5")]})
KNOW=("Q4","Q5","Q3+Q4","Q4+Q5")
def require(ok,tag):
    if not ok:raise ValueError(tag)
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def months(y1,y2):return [y*100+m for y in range(y1,y2+1) for m in range(1,13)]
DEV1=months(1952,1974);DEV2=months(1975,1994);EVAL=months(1995,2024)
def norm(s):return "".join(c for c in s.lower() if c.isalnum())
ALIASES=({"dp0","dpzero","dividends0","zero","no dividends".replace(" ",""),"0","dp"},
         {"lo20","low20"},{"qnt2","quintile2"},{"qnt3","quintile3"},{"qnt4","quintile4"},{"hi20","high20"})
# 'DP' alone is NOT a zero group label.
ALIASES[0].discard("dp")
def columns(row):
    h=[norm(x) for x in row]
    ix=[]
    for allowed in ALIASES:
        cand=[i for i,v in enumerate(h) if v in allowed]
        require(len(cand)==1,"HEADER_D_P_QUINTILE_IDENTITY")
        ix.append(cand[0])
    require(ix==sorted(ix) and min(ix)>0,"HEADER_ORDER")
    return ix
def dataset(zpath,expected_sha,dates):
    raw=Path(zpath).read_bytes()
    require(len(raw)==ZIP_BYTES and sha(raw)==expected_sha,"ZIP_PIN")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        require(len(names)==1 and names[0].lower().endswith(".csv") and "/" not in names[0],"ZIP_LAYOUT")
        require(z.testzip() is None,"ZIP_CRC")
        member=z.read(names[0])
    # Raw bytes are necessarily in process; only the requested date range's economic cells are parsed.
    lines=csv.reader(io.StringIO(member.decode("utf-8-sig")))
    found=False;ix=None;rows={};all_dates=[]
    for row in lines:
        if not row:continue
        left=row[0].strip()
        if not found:
            if norm(left)=="averagevalueweightedreturnsmonthly":found=True
            continue
        if ix is None:
            if all(not x.strip() for x in row):continue
            ix=columns(row);continue
        if not (len(left)==6 and left.isdigit()):
            if all(not x.strip() for x in row):continue
            break
        n=int(left);require(1<=n%100<=12 and n<=202412,"MONTH_BOUND")
        all_dates.append(n)
        if n not in dates:continue
        require(n not in rows and len(row)>max(ix),"MONTH_DUP_OR_WIDTH")
        vals=[Decimal(row[i].strip()) for i in ix]
        require(all(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>-100 for x in vals),"MISSING_OR_RETURN_DOMAIN")
        rows[n]=tuple(float(x/100) for x in vals)
    require(found and ix is not None and len(all_dates)==len(set(all_dates)) and all_dates==sorted(all_dates) and all_dates[-1]==202412,"SOURCE_MONTHLY_SECTION")
    require(sorted(rows)==list(dates),"REQUIRED_COMMON_MONTHS")
    return rows,{"zip_sha256":expected_sha,"member_sha256":sha(member),"zip_bytes":len(raw),"member_bytes":len(member),"last_label":all_dates[-1],"section":"Average Value Weighted Returns -- Monthly"}
def kernel(p):
    p=Path(p);raw=p.read_bytes();require(sha(raw)==KERNEL_SHA,"KERNEL_PIN")
    spec=importlib.util.spec_from_file_location("pinned_faber_step",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
def order(seed,ids):return sorted(ids,key=lambda x:(sha((SEED+"|"+seed+"|"+x).encode()),x))
def weight(cid):
    if cid=="EW6":return [1/6]*6
    ix=SUPPORT[cid];return [1/len(ix) if i in ix else 0 for i in range(6)]
def distance(a,b):return sum(abs(x-y) for x,y in zip(weight(a),weight(b)))
def path(step,rows,dates,cid,bp,prev=None):
    if cid=="CASH":return {"logs":[0.]*len(dates),"nets":[0.]*len(dates),"turn":[0.]*len(dates),"grosslogs":[0.]*len(dates),"last":None}
    w=weight(cid);logs=[];nets=[];turn=[];grosslogs=[]
    for m in dates:
        r=rows[m]
        n,t,prev=step(w,prev,r,bp/10000,prev is None)
        require(n>-1 and math.isfinite(n),"ECONOMIC_ROW")
        g=sum(x*y for x,y in zip(w,r))
        logs.append(math.log1p(n));nets.append(n);turn.append(t);grosslogs.append(math.log1p(g))
    return {"logs":logs,"nets":nets,"turn":turn,"grosslogs":grosslogs,"last":prev}
def joined(a,b):return {k:a[k]+b[k] for k in ("logs","nets","turn","grosslogs")}|{"last":b["last"]}
def choose(dev,blind=False,offered=None):
    ranked=sorted(dev,key=lambda k:(-math.fsum(dev[k]["logs"]),k))
    x=offered[0] if blind else ranked[0]
    return x if math.fsum(dev[x]["logs"])>0 else "CASH"
def develop(step,rows):
    rand=order("common",SUPPORT)[:4]
    arms={"RNG":rand,"ECON":rand,"KNOW":list(KNOW)}
    # Same path-segment budget (4 first-half + 4 continuation-half per arm).
    # Shared RNG/ECON offers, independent logical scoring calls.
    halves={};seconds={};devs={};lineage={}
    for a in ARM:
        first=arms[a][:] if a!="CULTIVATE" else rand[:2]
        h={x:path(step,rows,DEV1,x,25) for x in first}
        lineage[a]={x:{"role":"FIXED_INCOME_PRIOR" if a=="KNOW" else "COMMON_SEEDED_OFFER","parent_id":None} for x in first}
        if a=="CULTIVATE":
            champion=min(first,key=lambda x:(-math.fsum(h[x]["logs"]),x))
            neighbor=sorted(set(SUPPORT)-set(first),key=lambda x:(distance(champion,x),sha((SEED+"|neighbor|"+x).encode()),x))[:2]
            for x in neighbor:lineage[a][x]={"role":"DEVELOPMENT_HALF1_NEIGHBOR","parent_id":champion,"target_l1_distance":distance(champion,x)}
            first+=neighbor;arms[a]=first
            for x in neighbor:h[x]=path(step,rows,DEV1,x,25)
        require(len(first)==4 and len(set(first))==4,"OFFER_BUDGET")
        halves[a]=h
        seconds[a]={x:path(step,rows,DEV2,x,25,h[x]["last"]) for x in first}
        devs[a]={x:joined(h[x],seconds[a][x]) for x in first}
    selected={a:choose(devs[a],blind=a=="RNG",offered=arms[a]) for a in ARM}
    candidates={};decisions={}
    for a in ARM:
        # RNG changes selection, not generation; all four paths are still computed.
        considered=arms[a][0] if a=="RNG" else min(devs[a],key=lambda x:(-math.fsum(devs[a][x]["logs"]),x))
        decisions[a]={"policy":"BLIND_FIRST_SHARED_OFFER" if a=="RNG" else "MAX_FULL_DEV_NET_LOG",
                      "considered_id":considered,"selected_id":selected[a],
                      "reason":"CONSIDERED_DEV_NET_LOG_NONPOSITIVE_CASH" if selected[a]=="CASH" else "CONSIDERED_DEV_NET_LOG_POSITIVE"}
        candidates[a]={}
        for x in arms[a]:
            if x==selected[a]:role="LOCKED_RESEARCH_NOMINEE"
            elif x==considered:role="CONSIDERED_NONPOSITIVE_CASH_FALLBACK"
            else:role="NOT_SELECTED_BY_THIS_ARM"
            candidates[a][x]={"lineage":lineage[a][x],"development_half1":stats(halves[a][x]),
                              "development_half2_continuation":stats(seconds[a][x]),"development_full":stats(devs[a][x]),
                              "selection_role":role,"research_pool":"RETAINED_NO_FORMAL_ELIMINATION",
                              "observation_label":"PENDING_LOCKED_NOMINEE" if x==selected[a] else "UNKNOWN_NOT_SCHEDULED_IN_ARM"}
    unique_ids=sorted(set().union(*map(set,arms.values())))
    nominee_ids=sorted(set(selected.values())-{"CASH"})
    return {"offers":arms,"selected":selected,"decisions":decisions,"candidate_development":candidates,
            "development_segments":{a:8 for a in ARM},"development_candidate_paths":{a:4 for a in ARM},
            "development_month_steps":{a:4*(len(DEV1)+len(DEV2)) for a in ARM},
            "unique_support":len(unique_ids),"nomination_count":sum(x!="CASH" for x in selected.values()),
            "unique_nominee_count":len(nominee_ids),"nominee_ids":nominee_ids,
            "offer_identity_arm_counts":{x:sum(x in arms[a] for a in ARM) for x in unique_ids},"dev_comparable":True}
def stats(p):
    l=p["logs"];n=p["nets"];t=p["turn"];g=p["grosslogs"]
    cumulative=peak=0.;dd=0.
    for x in l:
        cumulative+=x;peak=max(peak,cumulative);dd=min(dd,math.expm1(cumulative-peak))
    return {"months":len(l),"annual_net_log":12*math.fsum(l)/len(l),"annual_gross_log":12*math.fsum(g)/len(l),"annual_log_cost":12*(math.fsum(g)-math.fsum(l))/len(l),"annual_vol":statistics.stdev(n)*math.sqrt(12),"max_month_end_dd":dd,"annual_l1":12*math.fsum(t)/len(t),"wealth_proxy":math.exp(math.fsum(l))}
def interval(kernel,v):
    r=random.Random(29001);n=len(v)
    draws=[[r.randrange(n) for _ in range(n//12)] for _ in range(2000)]
    return [12*x for x in kernel.circular_boot(v,draws,n)]
def evaluate(k,rows,lock):
    selected=lock["selection"]["selected"]
    arms={**selected,"EW6":"EW6","HIGH_DP":"Q5","CASH":"CASH"}
    p={};result={}
    for a,x in arms.items():
        p[a]={bp:path(k.step,rows,EVAL,x,bp) for bp in COST}
        result[a]={str(bp):stats(p[a][bp]) for bp in COST}
    diff={};ci={}
    for a,b in (("CULTIVATE","ECON"),("KNOW","ECON"),("ECON","RNG"),("CULTIVATE","EW6")):
        v=[x-y for x,y in zip(p[a][25]["logs"],p[b][25]["logs"])]
        key=a+"-"+b;diff[key]=12*math.fsum(v)/len(v);ci[key]=interval(k,v)
    main="CULTIVATE-ECON"
    # An unselected candidate can coincide structurally with another arm or a baseline.
    # It was not independently evaluated in its own arm; report identity overlap separately.
    obs={a:{x:{"label":"EVALUATED_THIS_ARM_NOMINEE" if x==selected[a] else "UNKNOWN_NOT_RUN_THIS_ARM",
               "same_identity_observed_in_other_arms_or_benchmarks":[b for b,y in arms.items() if a!=b and x==y]}
            for x in lock["selection"]["offers"][a]} for a in ARM}
    coverage={"candidate_slots":sum(len(v) for v in obs.values()),
              "nominee_slots_evaluated":sum(x!="CASH" for x in selected.values()),
              "unique_candidate_ids":lock["selection"]["unique_support"],
              "unique_nominated_candidate_ids":lock["selection"]["unique_nominee_count"],
              "unselected_slots_not_run_in_arm":sum(x!=selected[a] for a in ARM for x in obs[a]),
              "per_arm":obs,"cost_paths_per_arm_or_baseline":len(COST)}
    return {"status":"SUPPORTED_SCOPED_HISTORICAL" if diff[main]>=.005 and ci[main][0]>0 else "NOT_SUPPORTED_SCOPED_HISTORICAL",
            "primary":main,"threshold_annual_log":.005,"paired_annual_net_log_difference":diff,"paired_circular_12mo_interval":ci,
            "metrics":result,"selection":lock["selection"],"observation_coverage":coverage,"source":lock["source"],"code_sha256":lock["code_sha256"],"protocol_sha256":lock["protocol_sha256"],
            "evaluation_months":len(EVAL),"fees":"hypothetical external drift L1; underlying portfolio formation, execution and tax cost UNKNOWN"}
def write_once(p,b):
    with open(p,"xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["lock","evaluate"])
    for name in ("zip","zip-sha256","kernel","protocol","protocol-sha256","lock","output"):a.add_argument("--"+name,required=True)
    a.add_argument("--lock-sha256")
    v=a.parse_args();code_sha=sha(Path(__file__).read_bytes());require(sha(Path(v.protocol).read_bytes())==v.protocol_sha256,"PROTOCOL_PIN")
    k=kernel(v.kernel)
    if v.mode=="lock":
        rows,source=dataset(v.zip,v.zip_sha256,DEV1+DEV2)
        lock={"schema":"DF_FR_DP_HISTORICAL_LOCK_V1","code_sha256":code_sha,"protocol_sha256":v.protocol_sha256,"kernel_sha256":KERNEL_SHA,"source":source,"selection":develop(k.step,rows)}
        b=canon(lock);write_once(v.lock,b)
        # No evaluation values parsed by this phase.
        write_once(v.output,canon({"status":"LOCKED_DEVELOPMENT_ONLY","lock_sha256":sha(b),"source":source,"development_months":len(DEV1)+len(DEV2),"selection":lock["selection"]}))
    else:
        b=Path(v.lock).read_bytes();require(sha(b)==v.lock_sha256,"LOCK_PIN")
        lock=json.loads(b);require(lock["schema"]=="DF_FR_DP_HISTORICAL_LOCK_V1" and lock["code_sha256"]==code_sha and lock["protocol_sha256"]==v.protocol_sha256 and lock["kernel_sha256"]==KERNEL_SHA,"LOCK_ID")
        rows,source=dataset(v.zip,v.zip_sha256,EVAL);require(source==lock["source"],"LOCK_SOURCE")
        write_once(v.output,canon(evaluate(k,rows,lock)))
if __name__=="__main__":
    try:main()
    except Exception as e:
        # No exception repr or data values in public output.
        print("HOLD_NO_RETRY",type(e).__name__,file=sys.stderr);sys.exit(2)
