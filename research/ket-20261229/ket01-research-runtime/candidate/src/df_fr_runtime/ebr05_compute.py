"""EBR05 bounded deterministic historical state-routing science, aggregate-only."""
import hashlib,json,math,random,statistics
SCHEMA="ebr05-market-state-panel-v1"
SOURCE_SHA={"fama_french":"0b04328f5d25a6037281de3d7778ebd3932aebffba6fd4eb3fdfec44d4ba5a06","feds2021":"4a4bcdf5694c254b2c372d9694a28a8581103a0dcdf10fc36b60231edee8984d"}
NAMES=("BMdec","Mom12m","GP","CASH")
ARMS=("HARD","SOFT_RANK","STATIC_MIX","STATIC_BEST","EQUAL3","RANDOM","BMdec","Mom12m","GP","CASH")
COSTS=(0,10,25,50)
LIMIT=131072;BOOT_N=2000;BLOCK=12;BOOT_SEED=2026122805;ROUTE_SEED=20261228051
TRAIN_FIRST=24;TRAIN_LAST=117;EVAL_FIRST=120;END=240
MONTHS=tuple(f"{2000+i//12:04d}-{1+i%12:02d}" for i in range(240))
RESULT_SCHEMA="ebr05-market-state-aggregate-v1"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode("ascii")
def numeric(x):
    return type(x) in (int,float) and abs(x)<=10000 and math.isfinite(x)
def validate_panel(panel):
    need(type(panel) is dict and set(panel)=={"schema","source_sha256","months"},"PANEL_KEYS")
    need(panel["schema"]==SCHEMA and panel["source_sha256"]==SOURCE_SHA,"PANEL_IDENTITY")
    need(type(panel["months"]) is list and len(panel["months"])==240,"PANEL_COVERAGE")
    for month,row in zip(MONTHS,panel["months"]):
        need(type(row) is dict and set(row)=={"month","market_excess","factor_returns"} and row["month"]==month,"MONTH_KEYS")
        need(numeric(row["market_excess"]) and abs(row["market_excess"])<=100 and type(row["factor_returns"]) is list and len(row["factor_returns"])==3 and all(numeric(x) and abs(x)<=100 for x in row["factor_returns"]),"NUMERIC")
    raw=canonical(panel);need(len(raw)<=LIMIT,"PANEL_LIMIT")
    return hashlib.sha256(raw).hexdigest()
def mean(v):return math.fsum(v)/len(v)
def risk(mkt,t):
    need(14<=t<len(mkt),"RISK_WINDOW")
    v=mkt[t-14:t-2];need(len(v)==12,"RISK_WINDOW")
    return statistics.stdev(v)
def endpoint(mu):
    need(len(mu)==3 and all(numeric(x) for x in mu),"TRAIN_MEANS")
    i=max(range(3),key=lambda j:(mu[j],-j))
    return i if mu[i]>0 else 3
def unit(i):
    return tuple(float(j==i) for j in range(3))
def mix(a,b,p):
    return tuple((1-p)*x+p*y for x,y in zip(a,b))
def rank_weight(values,x):
    return (sum(v<x for v in values)+.5*sum(v==x for v in values))/len(values)
def randomized_high(label,h,n):
    r=int.from_bytes(hashlib.sha256(f"{ROUTE_SEED}|{label}".encode("ascii")).digest()[:8],"big")
    return r*n < h*(2**64)
def target_l1(weights):
    zero=(0.,0.,0.);out=[];prior=zero
    for w in weights:
        need(len(w)==3 and all(0<=v<=1 for v in w) and math.fsum(w)<=1+1e-12,"EXPOSURE")
        out.append(math.fsum(abs(x-y) for x,y in zip(w,prior)));prior=w
    out[-1]+=math.fsum(prior)
    return out
def learn(mkt,factors):
    t=list(range(TRAIN_FIRST,TRAIN_LAST+1));rr=[risk(mkt,i) for i in t]
    med=statistics.median(rr);gg=[[],[]]
    for i,x in zip(t,rr):gg[int(x>med)].append(i)
    counts=[len(g) for g in gg];mu=[None if not g else [mean([factors[i][j] for i in g]) for j in range(3)] for g in gg]
    allmu=[mean([factors[i][j] for i in t]) for j in range(3)]
    info={"n":len(t),"low_n":counts[0],"high_n":counts[1],"low_means":mu[0],"high_means":mu[1],"overall_means":allmu,"low_endpoint":None,"high_endpoint":None,"overall_endpoint":NAMES[endpoint(allmu)]}
    if min(counts)<20:return info,rr,med,None
    low,high=endpoint(mu[0]),endpoint(mu[1]);info["low_endpoint"]=NAMES[low];info["high_endpoint"]=NAMES[high]
    return info,rr,med,(low,high,endpoint(allmu))
def pct(v,p):
    a=sorted(v);i=(len(a)-1)*p;k=int(i)
    return a[k]+(a[min(k+1,len(a)-1)]-a[k])*(i-k)
def paired_intervals(deltas):
    r=random.Random(BOOT_SEED);out={k:[] for k in deltas}
    n=120
    for _ in range(BOOT_N):
        ix=[]
        while len(ix)<n:
            s=r.randrange(n);ix.extend((s+i)%n for i in range(BLOCK))
        ix=ix[:n]
        for k,v in deltas.items():out[k].append(mean([v[i] for i in ix]))
    return {k:[pct(v,.025),pct(v,.975)] for k,v in out.items()}
def gross_stats(v):
    return {"mean":mean(v),"sample_sd":statistics.stdev(v),"negative_months":sum(x<0 for x in v),"min":min(v),"max":max(v),"q05":pct(v,.05)}
def compute(panel):
    panel_sha=validate_panel(panel);mkt=[float(x["market_excess"]) for x in panel["months"]]
    # Learning may access only explicitly cut training labels; evaluation outcomes are not read by plan.
    train=[tuple(float(v) for v in x["factor_returns"]) for x in panel["months"][:TRAIN_LAST+1]]
    info,rr,med,ep=learn(mkt,train)
    base={"schema":RESULT_SCHEMA,"panel_sha256":panel_sha,"research_only":True,"source_sha256":SOURCE_SHA,"n_panel":240,"train":info,"evaluation":None,"arms":None,"primary":None,"status":None,"raw_rows_public":0,"real_orders":0,"esa":False,"independent_oos":False}
    if ep is None:
        base["status"]="HOLD_TRAINING_STATE_COVERAGE";return base
    low,high,best=ep
    if low==high:
        base["status"]="HOLD_IDENTICAL_ENDPOINTS";return base
    wl,wh,wbest=unit(low),unit(high),unit(best);p=info["high_n"]/info["n"]
    plan={k:[] for k in ARMS};state_high=0;rand_high=0
    for t in range(EVAL_FIRST,END):
        q=risk(mkt,t);hi=q>med;rh=randomized_high(MONTHS[t],info["high_n"],info["n"])
        state_high+=hi;rand_high+=rh
        row={"HARD":wh if hi else wl,"SOFT_RANK":mix(wl,wh,rank_weight(rr,q)),"STATIC_MIX":mix(wl,wh,p),"STATIC_BEST":wbest,"EQUAL3":(1/3,1/3,1/3),"RANDOM":wh if rh else wl,"BMdec":unit(0),"Mom12m":unit(1),"GP":unit(2),"CASH":unit(3)}
        for arm,w in row.items():plan[arm].append(w)
    # Lock every routing weight and all costs before using held-out-label values (same old exposed history).
    frozen={arm:tuple(v) for arm,v in plan.items()}
    l1={arm:target_l1(w) for arm,w in frozen.items()}
    base["evaluation"]={"n":120,"high_n":state_high,"low_n":120-state_high,"random_high_n":rand_high,"random_low_n":120-rand_high}
    if min(state_high,120-state_high)==0:
        # A realized single-state comparison cannot identify routing contribution; retain coverage, do not score.
        base["status"]="HOLD_EVALUATION_SINGLE_STATE";return base
    outcome=[tuple(float(v) for v in x["factor_returns"]) for x in panel["months"][EVAL_FIRST:END]]
    returns={};arms={}
    for arm,w in frozen.items():
        gross=[math.fsum(x*y for x,y in zip(ww,yy)) for ww,yy in zip(w,outcome)]
        weight_sum=[math.fsum(x) for x in w]
        arm_result={"l1_total":math.fsum(l1[arm]),"target_changes_internal":sum(w[i]!=w[i-1] for i in range(1,120)),"mean_gross_exposure":mean(weight_sum),"zero_exposure_months":sum(s==0 for s in weight_sum),"gross":gross_stats(gross),"costs":{}}
        returns[arm]={}
        for c in COSTS:
            cost=[x*c/100 for x in l1[arm]]
            net=[x-y for x,y in zip(gross,cost)]
            returns[arm][c]=net
            arm_result["costs"][str(c)]={"total_cost_native":math.fsum(cost),"mean_cost_native":mean(cost),"net":gross_stats(net)}
        arms[arm]=arm_result
    ds={str(c):[x-y for x,y in zip(returns["HARD"][c],returns["STATIC_MIX"][c])] for c in COSTS}
    ci=paired_intervals(ds)
    contrasts={k:{"mean":mean(v),"ci95":ci[k],"negative_months":sum(x<0 for x in v)} for k,v in ds.items()}
    d=contrasts["25"];support=d["mean"]>=.05 and d["ci95"][0]>0 and contrasts["0"]["mean"]>0
    base["arms"]=arms;base["primary"]={"contrast":"HARD_MINUS_STATIC_MIX","conditional_cost_25bps":contrasts["25"],"all_costs":contrasts,"material_native":.05,"support":support}
    base["status"]="SUPPORTED_SCOPED_DESCRIPTIVE" if support else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"
    return base
def validate_result(panel,result):
    """Bounded receipt arithmetic; no primary raw evaluation or bootstrap replay."""
    sha=validate_panel(panel)
    keys={"schema","panel_sha256","research_only","source_sha256","n_panel","train","evaluation","arms","primary","status","raw_rows_public","real_orders","esa","independent_oos"}
    need(type(result) is dict and set(result)==keys,"RESULT_KEYS")
    need(result["schema"]==RESULT_SCHEMA and result["panel_sha256"]==sha and result["source_sha256"]==SOURCE_SHA,"RESULT_ID")
    need(result["n_panel"]==240 and result["research_only"] is True and result["esa"] is False and result["independent_oos"] is False and result["real_orders"]==0 and result["raw_rows_public"]==0,"SCOPE")
    def close(a,b):return numeric(a) and numeric(b) and abs(a-b)<=1e-8*max(1,abs(a),abs(b))
    def count(x,n):return type(x) is int and 0<=x<=n
    t=result["train"];need(type(t) is dict and set(t)=={"n","low_n","high_n","low_means","high_means","overall_means","low_endpoint","high_endpoint","overall_endpoint"},"TRAIN_KEYS")
    need(t["n"]==94 and count(t["low_n"],94) and count(t["high_n"],94) and t["low_n"]+t["high_n"]==94,"TRAIN_COUNTS")
    need(type(t["overall_means"]) is list and len(t["overall_means"])==3 and all(numeric(x) for x in t["overall_means"]),"TRAIN_MEANS")
    need(t["overall_endpoint"]==NAMES[endpoint(t["overall_means"])],"OVERALL_CHOICE")
    for key,nkey in (("low","low_n"),("high","high_n")):
        mu=t[key+"_means"]
        need((mu is None and t[nkey]==0) or (t[nkey]>0 and type(mu) is list and len(mu)==3 and all(numeric(x) for x in mu)),"STATE_MEANS")
    if t["low_n"] and t["high_n"]:
        need(all(close(t["overall_means"][i],(t["low_n"]*t["low_means"][i]+t["high_n"]*t["high_means"][i])/94) for i in range(3)),"TRAIN_PARTITION")
    status=result["status"];ev=result["evaluation"];arms=result["arms"];primary=result["primary"]
    if min(t["low_n"],t["high_n"])<20:
        need(status=="HOLD_TRAINING_STATE_COVERAGE" and t["low_endpoint"] is None and t["high_endpoint"] is None and ev is None and arms is None and primary is None,"HOLD_TRAIN")
        return True
    need(t["low_endpoint"]==NAMES[endpoint(t["low_means"])] and t["high_endpoint"]==NAMES[endpoint(t["high_means"])],"STATE_CHOICE")
    if t["low_endpoint"]==t["high_endpoint"]:
        need(status=="HOLD_IDENTICAL_ENDPOINTS" and ev is None and arms is None and primary is None,"HOLD_SAME")
        return True
    need(type(ev) is dict and set(ev)=={"n","high_n","low_n","random_high_n","random_low_n"} and ev["n"]==120,"EVAL_KEYS")
    for k in ("high_n","low_n","random_high_n","random_low_n"):need(count(ev[k],120),"EVAL_COUNT")
    need(ev["high_n"]+ev["low_n"]==120 and ev["random_high_n"]+ev["random_low_n"]==120,"EVAL_PARTITION")
    need(ev["random_high_n"]==sum(randomized_high(MONTHS[i],t["high_n"],94) for i in range(120,240)),"RANDOM_COUNT")
    if min(ev["high_n"],ev["low_n"])==0:
        need(status=="HOLD_EVALUATION_SINGLE_STATE" and arms is None and primary is None,"HOLD_EVAL");return True
    def stats(v):
        need(type(v) is dict and set(v)=={"mean","sample_sd","negative_months","min","max","q05"},"STATS_KEYS")
        need(all(numeric(v[k]) for k in ("mean","sample_sd","min","max","q05")) and v["sample_sd"]>=0 and count(v["negative_months"],120) and v["min"]-1e-10<=v["mean"]<=v["max"]+1e-10 and v["min"]-1e-10<=v["q05"]<=v["max"]+1e-10,"STATS_RANGE")
    need(type(arms) is dict and set(arms)==set(ARMS),"ARM_KEYS")
    for arm,v in arms.items():
        need(type(v) is dict and set(v)=={"l1_total","target_changes_internal","mean_gross_exposure","zero_exposure_months","gross","costs"},"ARM_FIELDS")
        l1=v["l1_total"];need(numeric(l1) and 0<=l1<=240 and numeric(v["mean_gross_exposure"]) and 0<=v["mean_gross_exposure"]<=1+1e-12 and count(v["zero_exposure_months"],120) and count(v["target_changes_internal"],119),"ARM_BOUNDS")
        stats(v["gross"]);need(type(v["costs"]) is dict and set(v["costs"])=={str(c) for c in COSTS},"COST_KEYS")
        for c in COSTS:
            z=v["costs"][str(c)];need(type(z) is dict and set(z)=={"total_cost_native","mean_cost_native","net"},"COST_FIELDS")
            stats(z["net"]);need(close(z["total_cost_native"],l1*c/100) and close(z["mean_cost_native"],z["total_cost_native"]/120) and close(z["net"]["mean"],v["gross"]["mean"]-z["mean_cost_native"]),"COST_ARITH")
            if c==0:need(z["net"]==v["gross"],"ZERO_COST")
        if arm in ("CASH","BMdec","Mom12m","GP","EQUAL3","STATIC_BEST","STATIC_MIX"):
            exp=0. if arm=="CASH" else (float(t["overall_endpoint"]!="CASH") if arm=="STATIC_BEST" else ((t["low_n"]*int(t["low_endpoint"]!="CASH")+t["high_n"]*int(t["high_endpoint"]!="CASH"))/94 if arm=="STATIC_MIX" else 1.))
            need(v["target_changes_internal"]==0 and close(l1,2*exp) and close(v["mean_gross_exposure"],exp),"STATIC_EXPOSURE")
            if arm=="CASH":need(v["gross"]["mean"]==0 and v["gross"]["min"]==0 and v["gross"]["max"]==0,"CASH_ZERO")
        if arm in ("HARD","RANDOM"):
            hi=ev["high_n"] if arm=="HARD" else ev["random_high_n"];noncash=(120-hi)*int(t["low_endpoint"]!="CASH")+hi*int(t["high_endpoint"]!="CASH")
            need(close(v["mean_gross_exposure"],noncash/120) and v["zero_exposure_months"]==120-noncash,"ROUTE_EXPOSURE")
    need(close(arms["EQUAL3"]["gross"]["mean"],mean([arms[x]["gross"]["mean"] for x in NAMES[:3]])),"EQUAL_MEAN")
    need(type(primary) is dict and set(primary)=={"contrast","conditional_cost_25bps","all_costs","material_native","support"} and primary["contrast"]=="HARD_MINUS_STATIC_MIX" and primary["material_native"]==.05 and type(primary["support"]) is bool,"PRIMARY_FIELDS")
    ac=primary["all_costs"];need(type(ac) is dict and set(ac)=={str(c) for c in COSTS} and primary["conditional_cost_25bps"]==ac["25"],"PRIMARY_COSTS")
    for c in COSTS:
        v=ac[str(c)];need(type(v) is dict and set(v)=={"mean","ci95","negative_months"},"CONTRAST_FIELDS")
        need(close(v["mean"],arms["HARD"]["costs"][str(c)]["net"]["mean"]-arms["STATIC_MIX"]["costs"][str(c)]["net"]["mean"]) and count(v["negative_months"],120),"CONTRAST_MEAN")
        ci=v["ci95"];need(type(ci) is list and len(ci)==2 and all(numeric(x) for x in ci) and ci[0]<=ci[1],"CI_SHAPE")
    ok=ac["25"]["mean"]>=.05 and ac["25"]["ci95"][0]>0 and ac["0"]["mean"]>0
    need(primary["support"]==ok and status==("SUPPORTED_SCOPED_DESCRIPTIVE" if ok else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"),"VERDICT")
    need(len(canonical(result))<=131072,"RESULT_LIMIT")
    return True
