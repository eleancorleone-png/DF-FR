"""Pure fixed roll-down feature ranking and matched reference-ticket evaluation.
Private captured panel only. No network, price files, account, engine or live orders.
"""
import collections,decimal as de,hashlib,json,os,random,stat,sys
from pathlib import Path
D=de.Decimal;de.getcontext().prec=36
PINS={
 "contract":"4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27",
 "d1a":"b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a",
 "calendar":"0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a",
 "selected":"7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c",
 "2013":"39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58",
 "2014":"a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685",
 "2015":"1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069",
 "2016":"6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127"}
PANEL_SCHEMA="df-fr/dmo-matched-roll-down-panel/v1"
CAP=262144;WORKER_LIMIT=131072
ARMS=("YIELD","YIELD_ROLL","EQUAL","RANDOM")
COSTS=(0,5,10,25)
BOOT_SEED=28062016;B=2000;BLOCK=6
class Hold(Exception):pass
def req(ok,msg):
    if not ok:raise Hold(msg)
def canonical(o):return (json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def no_duplicates(pairs):
    out={}
    for k,v in pairs:req(k not in out,"duplicate_json_key");out[k]=v
    return out
def dec(s):
    req(type(s) is str and 0<len(s)<=96,"decimal_encoding")
    v=D(s);req(v.is_finite(),"decimal_finite");return v
def month_labels():
    return [f"{y:04d}-{m:02d}" for y in range(2013,2017) for m in range(1,13) if (2013,2)<=(y,m)<=(2016,11)]
def counts_dict(d):
    return type(d) is dict and all(type(k) is str and type(v) is int and v>=0 for k,v in d.items())
def validate_panel(panel):
    req(type(panel) is dict and set(panel)=={"schema","source_pins","initial_fixed_33","initial_calendar_admitted","initial_calendar_exclusions","calendar_counts","cost_scenarios_oneway_bp","months"},"panel_schema")
    req(panel["schema"]==PANEL_SCHEMA and panel["source_pins"]==PINS and panel["initial_fixed_33"]==33 and panel["initial_calendar_admitted"]==33,"panel_source_identity")
    req(panel["initial_calendar_exclusions"]=={} and panel["calendar_counts"]=={str(y):253 for y in range(2013,2017)} and panel["cost_scenarios_oneway_bp"]==list(COSTS),"calendar_or_cost_contract")
    months=panel["months"];req(type(months) is list and len(months)==46,"month_count")
    tokens=set();old=0
    for m,label in zip(months,month_labels()):
        req(type(m) is dict and set(m)=={"month","holding_days","original_pairs","slope_pairs","signal_candidates","signal_exclusions","low_yield_gap_pairs","unmatched_identities","invalid_legs","pairs"} and m["month"]==label,"month_schema")
        for k in ("holding_days","original_pairs","slope_pairs","signal_candidates","low_yield_gap_pairs","unmatched_identities"):req(type(m[k]) is int and m[k]>=0,"month_count_field")
        req(20<=m["holding_days"]<=45 and m["slope_pairs"]<=m["original_pairs"]<=16 and 2*m["original_pairs"]<=m["signal_candidates"]<=33,"month_budget")
        req(counts_dict(m["signal_exclusions"]) and counts_dict(m["invalid_legs"]),"count_map")
        rows=m["pairs"];req(type(rows) is list and len(rows)==m["slope_pairs"],"pair_count")
        old+=m["original_pairs"];missing=0
        for r in rows:
            req(type(r) is list and len(r)==4,"pair_schema")
            token,rnd,fs,legs=r;req(type(token) is str and len(token)==64 and all(c in "0123456789abcdef" for c in token) and token not in tokens,"pair_token");tokens.add(token)
            req(type(rnd) is int and rnd in (0,1) and type(fs) is list and len(fs)==2 and type(legs) is list and len(legs)==2,"pair_shape")
            parsed=[]
            for f in fs:
                req(type(f) is list and len(f)==4 and type(f[2]) is int and f[2]>0,"feature_shape")
                y,d,s=dec(f[0]),dec(f[1]),dec(f[3]);req(d>0,"duration_positive");parsed.append((y,d,f[2],s))
            req(abs(parsed[0][1]-parsed[1][1])<=D(".5") and abs(parsed[0][2]-parsed[1][2])<=730 and abs(parsed[0][0]-parsed[1][0])>=D(".01"),"inherited_matching")
            for l in legs:
                if l is None:missing+=1;continue
                req(type(l) is list and len(l)==4,"return_shape")
                a,b,c,d=map(dec,l)
                req(a>b>c>d and abs((a-b)-(b-c))<=D("1e-30") and abs((c-d)-3*(a-b))<=D("1e-30"),"linear_cost_contract")
        req(sum(m["invalid_legs"].values())==missing,"missing_legs_binding")
    req(old==242,"original_pair_slots")
    raw=canonical(panel);req(len(raw)<=CAP,"panel_bound")
    return sha(raw)
def choices(features,holding_days):
    f=[(dec(x[0]),dec(x[1]),dec(x[3])) for x in features]
    h=D(holding_days)/D("365.25")
    ys=[y/D(100)*h for y,d,s in f]
    rs=[(y/D(100)+d*s)*h for y,d,s in f]
    # Ties to canonical first leg. Old pure YTM gap already >=1bp, so no YIELD tie.
    y=0 if ys[0]>=ys[1] else 1;r=0 if rs[0]>=rs[1] else 1
    return y,r,rs[0]==rs[1]
def bootstrap(values):
    good=[v for v in values if v is not None];n=len(values)
    if len(good)<30:return None
    rng=random.Random(BOOT_SEED);samples=[]
    for _ in range(B):
        block=[]
        while len(block)<n:
            s=rng.randrange(n);block.extend(values[(s+j)%n] for j in range(BLOCK))
        arr=[v for v in block[:n] if v is not None]
        if not arr:return None
        samples.append(sum(arr)/len(arr))
    samples.sort();return [samples[49],samples[1949]]
def mean(v):
    good=[x for x in v if x is not None];return sum(good)/len(good) if good else None
def compute(panel):
    digest=validate_panel(panel);reports=[];old=valid=complete_pairs=diff_pairs=diff_months=signal_diff=score_ties=0
    values={bps:{arm:[] for arm in ARMS} for bps in COSTS};signed_duration=[];abs_duration=[]
    for m in panel["months"]:
        old+=m["original_pairs"];valid+=m["slope_pairs"]
        locks=[choices(fs,m["holding_days"]) for _,rnd,fs,l in m["pairs"]]
        signal_diff+=sum(y!=r for y,r,t in locks);score_ties+=sum(t for y,r,t in locks)
        complete=bool(locks) and all(all(l is not None for l in row[3]) for row in m["pairs"])
        if complete:
            n=len(locks);complete_pairs+=n;diff=sum(y!=r for y,r,t in locks);diff_pairs+=diff;diff_months+=bool(diff)
            for row,(y,r,t) in zip(m["pairs"],locks):
                d=dec(row[2][r][1])-dec(row[2][y][1]);signed_duration.append(float(d));abs_duration.append(float(abs(d)))
            buckets={bps:{arm:[] for arm in ARMS} for bps in COSTS}
            for (_,rnd,fs,legs),(y,r,t) in zip(m["pairs"],locks):
                for c,bps in enumerate(COSTS):
                    l0,l1=dec(legs[0][c]),dec(legs[1][c]);lv=(l0,l1)
                    for arm,val in (("YIELD",lv[y]),("YIELD_ROLL",lv[r]),("EQUAL",(l0+l1)/D(2)),("RANDOM",lv[rnd])):buckets[bps][arm].append(val)
            for bps in COSTS:
                for arm in ARMS:values[bps][arm].append(float(sum(buckets[bps][arm])/D(n)))
        else:
            diff=None
            for bps in COSTS:
                for arm in ARMS:values[bps][arm].append(None)
        reports.append({"month":m["month"],"signal_candidates":m["signal_candidates"],"original_pairs":m["original_pairs"],"slope_pairs":m["slope_pairs"],"complete_month":complete,"signal_different_pairs":sum(y!=r for y,r,t in locks),"complete_different_pairs":diff,"roll_score_ties":sum(t for y,r,t in locks),"signal_exclusions":m["signal_exclusions"],"invalid_legs":m["invalid_legs"]})
    n=sum(m["complete_month"] for m in reports)
    summary={}
    for bps in COSTS:
        a=values[bps];delta=[r-y if r is not None and y is not None else None for r,y in zip(a["YIELD_ROLL"],a["YIELD"])]
        summary[str(bps)]={"mean":{k:mean(v) for k,v in a.items()},"worst_month":{k:min((i for i in v if i is not None),default=None) for k,v in a.items()},"negative_months":{k:sum(i<0 for i in v if i is not None) for k,v in a.items()},"roll_minus_yield_mean":mean(delta),"roll_minus_yield_block_ci":bootstrap(delta)}
    primary=summary["5"];feature_cov=valid/old
    diff_cov=diff_pairs/complete_pairs if complete_pairs else 0.0
    if feature_cov<.70 or n<30 or primary["roll_minus_yield_block_ci"] is None:status="HOLD_COVERAGE"
    elif diff_months<12 or diff_cov<.20:status="HOLD_NO_IDENTIFIABLE_FEATURE_INCREMENT"
    elif primary["roll_minus_yield_mean"]>=.0005 and primary["roll_minus_yield_block_ci"][0]>0:status="SUPPORT_SCOPED_DESCRIPTIVE"
    else:status="NOT_SUPPORTED_SCOPED_DESCRIPTIVE"
    return {"status":status,"panel_sha256":digest,"source_pins":PINS,"scope":"Historical exposed DMO reference-ticket matched feature comparison, not executable returns or true carry","planned_months":46,"complete_months":n,"old_pair_slots":old,"slope_pair_slots":valid,"slope_pair_coverage":feature_cov,"complete_pairs":complete_pairs,"signal_different_pairs":signal_diff,"complete_different_pairs":diff_pairs,"complete_different_months":diff_months,"complete_different_pair_fraction":diff_cov,"roll_score_ties":score_ties,"equal_pair_slots_per_arm":{arm:valid for arm in ARMS},"conditional_costs_bp_each_side":list(COSTS),"summary":summary,"duration_selected_roll_minus_yield_mean":mean(signed_duration),"duration_selected_difference_abs_mean":mean(abs_duration),"month_coverage":reports,"raw_rows_public":0,"independent_oos":False,"real_orders":0,"esa":False,"production_worker_modified":False}
def writeonce(path,b):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    req(path.read_bytes()==b,"private_readback")
def main(panel_path,expected,out):
    req(out.is_dir() and not out.is_symlink() and stat.S_IMODE(out.stat().st_mode)==0o700 and not any(out.iterdir()),"fresh_private_dir")
    req(panel_path.is_file() and not panel_path.is_symlink() and stat.S_IMODE(panel_path.stat().st_mode)==0o600,"private_panel_file")
    raw=panel_path.read_bytes();req(0<len(raw)<=CAP and sha(raw)==expected,"panel_pin")
    panel=json.loads(raw,object_pairs_hook=no_duplicates);req(canonical(panel)==raw,"panel_canonical")
    result=compute(panel);req(result["panel_sha256"]==expected,"result_panel_identity")
    writeonce(out/"result.json",canonical(result));print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 2 if result["status"].startswith("HOLD") else 0
def toy_panel(reverse=True):
    months=[]
    for j,label in enumerate(month_labels()):
        n=6 if j<12 else 5
        rs=[]
        for k in range(n):
            token=sha(f"synthetic-{j}-{k}".encode());features=[["1.0","2",1000,"0.01" if reverse else "0"],["1.1","2",1100,"0"]]
            # Equal artificial cost coefficients; distinct gross returns, no market data.
            outcomes=[[".010",".009",".008",".005"],[".005",".004",".003",".000"]]
            rs.append([token,k%2,features,outcomes])
        months.append({"month":label,"holding_days":30,"original_pairs":n,"slope_pairs":n,"signal_candidates":2*n,"signal_exclusions":{},"low_yield_gap_pairs":0,"unmatched_identities":0,"invalid_legs":{},"pairs":rs})
    return {"schema":PANEL_SCHEMA,"source_pins":PINS,"initial_fixed_33":33,"initial_calendar_admitted":33,"initial_calendar_exclusions":{},"calendar_counts":{str(y):253 for y in range(2013,2017)},"cost_scenarios_oneway_bp":list(COSTS),"months":months}
def controls():
    p=toy_panel();req(len(p["months"])==46 and choices(p["months"][0]["pairs"][0][2],30)[:2]==(1,0),"known_reverse_feature")
    r=compute(p);req(r["status"]=="SUPPORT_SCOPED_DESCRIPTIVE" and r["complete_different_pairs"]==242 and r["complete_different_months"]==46,"known_synthetic_difference")
    q=compute(toy_panel(False));req(q["status"]=="HOLD_NO_IDENTIFIABLE_FEATURE_INCREMENT" and q["complete_different_pairs"]==0,"identical_selection_refused")
    p=toy_panel();p["months"][0]["pairs"][0][3][0]=None;p["months"][0]["invalid_legs"]={"artificial_missing":1}
    r=compute(p);req(r["complete_months"]==45 and not r["month_coverage"][0]["complete_month"],"whole_month_missing")
    p=toy_panel();p["months"][0]["pairs"][0][2][1][1]="3"
    try:validate_panel(p)
    except Hold:pass
    else:raise AssertionError("MATCH_BOUND_REFUSED")
    p=toy_panel();p["months"][0]["pairs"][0][3][0][1]=".020"
    try:validate_panel(p)
    except Hold:pass
    else:raise AssertionError("COST_REFUSED")
    print(json.dumps({"controls":6,"status":"PASS_ROLL_COMPUTE_ARTIFICIAL","private_reads":0,"source_gets":0}))
if __name__=="__main__":
    try:
        if sys.argv[1:]==["--controls"]:controls()
        elif len(sys.argv)==5 and sys.argv[1]=="--execute-approved-once":sys.exit(main(Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4])))
        else:sys.exit("USAGE")
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD_RUNTIME","exception_type":type(e).__name__}));sys.exit(2)
