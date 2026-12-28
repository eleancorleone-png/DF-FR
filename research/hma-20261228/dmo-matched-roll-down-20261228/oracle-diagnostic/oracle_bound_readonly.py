"""Post-outcome hindsight opportunity upper bound for the fixed DMO matched roll-down panel.
Read only. Never calls the original capture/compute, never generates candidate rules or selects a deployable policy.
"""
import hashlib,json,stat,sys
from fractions import Fraction as F
from pathlib import Path
PINS={
 "contract":"4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27",
 "d1a":"b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a",
 "calendar":"0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a",
 "selected":"7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c",
 "2013":"39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58",
 "2014":"a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685",
 "2015":"1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069",
 "2016":"6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127"}
PANEL_SHA="dc75bb64247962c405738488c30439f78d67d9063ff4e20d16a6119b3991594f"
PANEL_BYTES=113575
COSTS=(0,5,10,25)
ACTUAL_5=F("-0.00007700780331794059")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
    return d
def canonical(p):return (json.dumps(p,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def rational(x):
    need(type(x) is str and 0<len(x)<=96,"NUMBER_ENCODING")
    return F(x)
def avg(xs):
    need(bool(xs),"EMPTY_AVERAGE");return sum(xs,F(0))/len(xs)
def month_labels():
    return [f"{y:04d}-{m:02d}" for y in range(2013,2017) for m in range(1,13) if (2013,2)<=(y,m)<=(2016,11)]
def picks(features):
    need(type(features) is list and len(features)==2,"FEATURES")
    vals=[]
    for f in features:
        need(type(f) is list and len(f)==4 and type(f[2]) is int and f[2]>0,"FEATURE")
        y,d,s=rational(f[0]),rational(f[1]),rational(f[3])
        need(d>0,"DURATION")
        vals.append((y,d,f[2],s))
    a,b=vals
    need(abs(a[1]-b[1])<=F(1,2) and abs(a[2]-b[2])<=730 and abs(a[0]-b[0])>=F(1,100),"MATCH_BOUNDS")
    # Common positive holding horizon cancels from exact ordering. Canonical first on tie.
    y=0 if a[0]>=b[0] else 1
    r=0 if a[0]/100+a[1]*a[3]>=b[0]/100+b[1]*b[3] else 1
    return y,r
def pair_stats(legs,y,r,index):
    a,b=[rational(l[index]) for l in legs];v=(a,b)
    oracle=max(v);equal=(a+b)/2;yield_value=v[y];roll_value=v[r]
    oy=oracle-yield_value;oe=oracle-equal;ry=roll_value-yield_value
    need(oy>=0 and oe>=0 and oe==abs(a-b)/2 and oy==max(F(0),v[1-y]-yield_value),"ORACLE_IDENTITY")
    need(ry<=oy and (r!=y or ry==0),"UPPER_BOUND_IDENTITY")
    return (oracle,equal,yield_value,roll_value,oy,oe,ry)
def aggregate(panel):
    need(panel.get("schema")=="df-fr/dmo-matched-roll-down-panel/v1" and panel.get("source_pins")==PINS and panel.get("initial_fixed_33")==33 and panel.get("initial_calendar_admitted")==33,"SOURCE_IDENTITY")
    need(panel.get("cost_scenarios_oneway_bp")==list(COSTS),"COST_IDENTITY")
    months=panel.get("months");need(type(months) is list and len(months)==46,"MONTH_COUNT")
    out={k:[] for k in COSTS};changed={k:{"win":0,"loss":0,"tie":0} for k in COSTS}
    total_old=total_feature=total_complete=total_changed=months_changed=complete_months=checks=0;tokens=set()
    for label,m in zip(month_labels(),months):
        need(m["month"]==label and type(m["holding_days"]) is int and 20<=m["holding_days"]<=45,"MONTH_IDENTITY")
        pairs=m["pairs"];need(type(pairs) is list and len(pairs)==m["slope_pairs"] and 0<=len(pairs)<=m["original_pairs"]<=16,"PAIR_COUNT")
        total_old+=m["original_pairs"];total_feature+=len(pairs);locked=[];missing=0
        for row in pairs:
            need(type(row) is list and len(row)==4,"PAIR_SCHEMA")
            token,rnd,features,legs=row
            need(type(token) is str and len(token)==64 and token not in tokens and all(c in "0123456789abcdef" for c in token),"PAIR_TOKEN");tokens.add(token)
            need(type(rnd) is int and rnd in (0,1),"RANDOM_IDENTITY")
            y,r=picks(features);need(type(legs) is list and len(legs)==2,"LEG_SHAPE")
            for l in legs:
                if l is None:missing+=1;continue
                need(type(l) is list and len(l)==4,"RETURN_FIELDS")
                v=list(map(rational,l))
                need(v[0]>v[1]>v[2]>v[3] and abs((v[0]-v[1])-(v[1]-v[2]))<=F(1,10**30) and abs((v[2]-v[3])-3*(v[0]-v[1]))<=F(1,10**30),"COST_CONTRACT")
            locked.append((legs,y,r))
        need(missing==sum(m["invalid_legs"].values()),"MISSING_LEG_COUNT")
        if not locked or missing:continue
        complete_months+=1;total_complete+=len(locked)
        ch=sum(y!=r for l,y,r in locked);total_changed+=ch;months_changed+=bool(ch)
        for i,c in enumerate(COSTS):
            vals=[]
            for l,y,r in locked:
                v=pair_stats(l,y,r,i);vals.append(v);checks+=1
                if y!=r:changed[c]["win" if v[-1]>0 else "loss" if v[-1]<0 else "tie"]+=1
            out[c].append(tuple(avg([row[j] for row in vals]) for j in range(7)))
    need((total_old,total_feature,complete_months,total_complete,total_changed,months_changed)==(242,183,43,174,58,37),"FROZEN_OPPORTUNITY_COUNTS")
    report={}
    for c in COSTS:
        v=[avg([row[j] for row in out[c]]) for j in range(7)]
        need(sum(changed[c].values())==58,"CHANGED_COUNT")
        need(v[4]==v[0]-v[2] and v[5]==v[0]-v[1] and v[6]==v[3]-v[2],"MONTH_WEIGHT_IDENTITY")
        if c==5:need(abs(v[6]-ACTUAL_5)<F(1,10**12),"ORIGINAL_PRIMARY_MATCH")
        keys=("hindsight_oracle","equal","yield","yield_roll","oracle_minus_yield","oracle_minus_equal","roll_minus_yield")
        report[str(c)]={"mean_monthly_reference_fraction":{k:float(x) for k,x in zip(keys,v)},"changed_58":changed[c],"oracle_minus_yield_below_5bp":v[4]<F(1,2000),"oracle_minus_yield_exact_fraction":[str(v[4].numerator),str(v[4].denominator)]}
    return {"status":"POSTHOC_ORACLE_BOUND_DIAGNOSTIC_ONLY","source_panel_sha256":PANEL_SHA,"source_panel_bytes":PANEL_BYTES,"original_pairs":total_old,"feature_pairs":total_feature,"complete_months":complete_months,"complete_pairs":total_complete,"changed_pairs":total_changed,"changed_months":months_changed,"pair_cost_oracle_identity_checks":checks,"per_cost":report,"scope":"Hindsight per-pair maximization on fixed existing complete matched tickets, arithmetic per-pair within month and per-month across 43; no lookahead-free implementable strategy or evidence of ex-ante predictive selection; applies only to fixed pool/one endpoint per pair/same cost and reset convention, not broader candidates or portfolio constraints. Not new independent OOS, not original primary rerun or qualification.","source_attribution":"UK Debt Management Office, GEMMA historic gilt reference prices and calendar, Open Government Licence v3.0; DF-FR computed aggregate, not executable marks","raw_rows_public":0,"real_orders":0,"esa":False}
def controls():
    legs=[["0.02","0.019","0.018","0.015"],["0.01","0.009","0.008","0.005"]]
    a=pair_stats(legs,0,1,1);need(a[4]==0 and a[5]==F(1,200) and a[-1]==-F(1,100),"TOY_YIELD_BEST")
    b=pair_stats(legs,1,0,1);need(b[4]==F(1,100) and b[-1]==F(1,100),"TOY_ROLL_BEST")
    c=pair_stats([legs[0],legs[0]],1,0,1);need(c[4]==c[5]==c[-1]==0,"TOY_TIE")
    need(avg([avg([F(0),F(2)]),avg([F(3)])])==F(2) and avg([F(0),F(2),F(3)])==F(5,3),"TOY_MONTH_NOT_POOL")
    need(picks([["1","2",1000,"0.01"],["1.1","2",1100,"0"]])==(1,0),"TOY_SCORE")
    print(json.dumps({"status":"PASS_ARTIFICIAL_ORACLE_CONTROLS","checks":5,"market_reads":0}))
if __name__=="__main__":
    if sys.argv[1:]==["--controls"]:controls()
    elif len(sys.argv)==3 and sys.argv[1]=="--execute-approved-readonly":
        p=Path(sys.argv[2]);need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_FILE")
        b=p.read_bytes();need(len(b)==PANEL_BYTES and sha(b)==PANEL_SHA,"PANEL_PIN")
        o=json.loads(b,object_pairs_hook=no_duplicates);need(canonical(o)==b,"PANEL_CANONICAL")
        print(json.dumps(aggregate(o),sort_keys=True,indent=2,allow_nan=False))
    else:sys.exit("USAGE")
