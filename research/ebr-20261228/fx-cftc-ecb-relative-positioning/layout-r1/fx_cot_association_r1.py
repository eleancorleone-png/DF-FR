"""Bounded historical association of relative positioning and ECB reference-rate changes.
No network; no order/strategy; only aggregate output. Pure stdlib.
"""
import csv,datetime as dt,hashlib,io,json,math,os,random,stat,sys,zipfile
from pathlib import Path
from statistics import mean,median,pstdev
from decimal import Decimal
from capture_fx_cot import FIELDS,header_only,encode,sha,writeonce,private_empty,require
D=dt.date
START=D(2017,1,1); SPLIT=D(2020,1,1); END=D(2023,1,1)
COT_START=D(2016,12,1); CODES=("096742","097741")
NAMES={"096742":{"BRITISH POUND","BRITISH POUND STERLING"},"097741":{"JAPANESE YEN"}}
EXCHANGE="CHICAGO MERCANTILE EXCHANGE"
SKIPS=((D(2018,12,24),D(2019,3,31)),(D(2020,12,21),D(2020,12,21)),(D(2021,6,15),D(2021,6,15)))
ECB_ZIP_SHA="1a3137de6553ef01b9189aaeca0f6cb8ecdbbdf69b3b63df52db8ead3b0f4293"
ECB_CSV_SHA="6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c"
ECB_FIELDS={"FREQ","CURRENCY","CURRENCY_DENOM","EXR_TYPE","EXR_SUFFIX","TIME_PERIOD","OBS_VALUE"}
def number(s):
    v=Decimal(s);require(v.is_finite() and v>=0 and v==v.to_integral_value(),"COT_INTEGER");return int(v)
def cot_date(s):
    require(len(s)>=10 and s[10:] in ("","T00:00:00","T00:00:00.000"),"COT_DATE_ENCODING")
    d=D.fromisoformat(s[:10]);require(COT_START<=d<END,"COT_DATE_SCOPE");return d
def parse_cot(b):
    n=header_only(b);out={k:{} for k in CODES};ids=set();market=set()
    for r in csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")):
        code=r["cftc_contract_market_code"];require(code in CODES,"COT_CODE")
        label=r["contract_market_name"].strip().upper()
        full=r["market_and_exchange_names"].strip().upper()
        require(label in NAMES[code] and full in {v+" - "+EXCHANGE for v in NAMES[code]},"COT_NAME_EXCHANGE")
        require(r["futonly_or_combined"].strip()=="FutOnly","COT_FUT_ONLY")
        mk=r["cftc_market_code"].strip();require(bool(mk),"COT_MARKET_CODE_EMPTY");market.add(mk)
        d=cot_date(r["report_date_as_yyyy_mm_dd"]);ident=r["id"]
        require(bool(ident) and ident not in ids and d not in out[code],"DUPLICATE_COT");ids.add(ident)
        oi,lo,sh,sp=map(number,[r[k] for k in ("open_interest_all","lev_money_positions_long","lev_money_positions_short","lev_money_positions_spread")])
        require(oi>0 and lo+sp<=oi and sh+sp<=oi,"COT_POSITION_CONTRACT")
        out[code][d]=(lo-sh)/oi
    require(len(market)==1 and sum(map(len,out.values()))==n and all(len(out[k])>=250 for k in CODES),"COT_MARKET_OR_COVERAGE")
    return out
def ecb_bound_members(z,csv_bytes,csv_sha,receipt_bytes,receipt_sha):
    require(z.namelist()==["reference.csv","acquisition-receipt.json"] and z.testzip() is None,"ECB_ZIP_LAYOUT")
    metadata=z.read("acquisition-receipt.json")
    require(len(metadata)==receipt_bytes and sha(metadata)==receipt_sha,"ECB_RECEIPT_PIN")
    receipt=json.loads(metadata)
    require(receipt.get("raw_sha256")==csv_sha and receipt.get("byte_count")==csv_bytes,"ECB_RECEIPT_BINDING")
    raw=z.read("reference.csv")
    require(len(raw)==csv_bytes and sha(raw)==csv_sha,"ECB_MEMBER_PIN")
    return raw
def ecb_read_zip(path):
    b=path.read_bytes();require(len(b)==29588 and sha(b)==ECB_ZIP_SHA,"ECB_ZIP_PIN")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        raw=ecb_bound_members(z,984088,ECB_CSV_SHA,755,"bf04a5bc6bb6018e81a47f8e4685a3a060ba21ec455bca3095e0a84e62b852b4")
    out={k:{} for k in ("GBP","JPY","USD")}
    r=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    require(ECB_FIELDS<=set(r.fieldnames or ()) and len(r.fieldnames)==len(set(r.fieldnames)),"ECB_FIELDS")
    for x in r:
        c=x["CURRENCY"];require(c in out and x["FREQ"]=="D" and x["CURRENCY_DENOM"]=="EUR" and x["EXR_TYPE"]=="SP00" and x["EXR_SUFFIX"]=="A","ECB_SERIES")
        d=D.fromisoformat(x["TIME_PERIOD"]);require(START<=d<END and d not in out[c],"ECB_DATE")
        v=float(x["OBS_VALUE"]);require(math.isfinite(v) and v>0,"ECB_VALUE");out[c][d]=v
    require(all(len(v)==1537 for v in out.values()) and set(out["GBP"])==set(out["JPY"])==set(out["USD"]),"ECB_COVERAGE")
    return {d:math.log(out["JPY"][d])-math.log(out["GBP"][d]) for d in out["GBP"]}
def week_dates():
    x=START+dt.timedelta(days=(4-START.weekday())%7)
    while x+dt.timedelta(days=7)<END:
        if x<SPLIT and x+dt.timedelta(days=7)>=SPLIT:x+=dt.timedelta(days=7);continue
        yield x;x+=dt.timedelta(days=7)
def minus(f,n):return f-dt.timedelta(days=n)
def feature(f,fx,cot,common):
    dates=[minus(f,n) for n in (7,14,21,28,35)]
    if not all(d in fx for d in dates):return None,"REFERENCE_FEATURE_GAP"
    lo,hi=minus(f,31),minus(f,24)
    candidates=[d for d in common if lo<=d<=hi]
    if not candidates:return None,"COT_LABEL_GAP"
    c=max(candidates)
    if any(a<=c<=b for a,b in SKIPS):return None,"COT_DELAY_EXCLUSION"
    returns=[fx[a]-fx[b] for a,b in zip(dates,dates[1:])]
    p=cot[CODES[0]][c]-cot[CODES[1]][c]
    return (returns[0],math.sqrt(mean([r*r for r in returns])),p),"FEATURE_LOCKED"
def target(f,fx):
    b=f+dt.timedelta(days=7)
    return fx[b]-fx[f] if f in fx and b in fx else None
def vector(x,threshold,aug):
    ret,risk,pos=x;high=float(risk>=threshold)
    return (ret,risk,high,pos,pos*high) if aug else (ret,risk,high)
def solve(a,b):
    n=len(b);m=[list(r)+[v] for r,v in zip(a,b)]
    for k in range(n):
        j=max(range(k,n),key=lambda z:abs(m[z][k]));require(abs(m[j][k])>1e-10,"OLS_RANK")
        m[k],m[j]=m[j],m[k];p=m[k][k];m[k]=[x/p for x in m[k]]
        for i in range(n):
            if i!=k:
                f=m[i][k];m[i]=[x-f*y for x,y in zip(m[i],m[k])]
    return [m[i][-1] for i in range(n)]
def fit(train,threshold,aug):
    raw=[vector(x,threshold,aug) for x,y in train];p=len(raw[0]);mu=[mean(r[j] for r in raw) for j in range(p)];sd=[pstdev(r[j] for r in raw) for j in range(p)]
    require(all(s>1e-12 for s in sd),"OLS_VARIANCE")
    def design(x):
        v=vector(x,threshold,aug);return [1.0]+[(v[j]-mu[j])/sd[j] for j in range(p)]
    rows=[design(x) for x,y in train];ys=[y for x,y in train]
    a=[[math.fsum(r[i]*r[j] for r in rows) for j in range(p+1)] for i in range(p+1)]
    b=[math.fsum(r[i]*y for r,y in zip(rows,ys)) for i in range(p+1)]
    beta=solve(a,b);require(all(math.isfinite(x) for x in beta),"OLS_FINITE")
    return lambda x:math.fsum(v*w for v,w in zip(design(x),beta))
def quantile(x,p):
    x=sorted(x);u=(len(x)-1)*p;i=int(u);return x[i]+(u-i)*(x[min(i+1,len(x)-1)]-x[i])
def block_interval(diffs):
    n=len(diffs);rng=random.Random(20171228);vals=[]
    for _ in range(2000):
        sample=[]
        while len(sample)<n:
            j=rng.randrange(n);sample.extend(diffs[(j+i)%n] for i in range(13))
        q=[x for x in sample[:n] if x is not None];require(bool(q),"BOOTSTRAP_EMPTY");vals.append(mean(q))
    return [quantile(vals,.025),quantile(vals,.975)]
def grouped(x):
    return {str(k):v for k,v in sorted(x.items())}
def compute(fx,cot):
    common=sorted(set(cot[CODES[0]])&set(cot[CODES[1]]))
    dates=list(week_dates());records=[];dropped={};phase_counts={"train":0,"eval":0}
    for f in dates:
        phase="train" if f<SPLIT else "eval";phase_counts[phase]+=1
        x,reason=feature(f,fx,cot,common);records.append((f,phase,x))
        if x is None:dropped[phase+":"+reason]=dropped.get(phase+":"+reason,0)+1
    train=[]
    for f,phase,x in records:
        if phase!="train" or x is None:continue
        y=target(f,fx)
        if y is None:dropped["train:TARGET_GAP"]=dropped.get("train:TARGET_GAP",0)+1
        else:train.append((x,y))
    require(len(train)>=100 and len(train)/phase_counts["train"]>=.70,"TRAIN_COVERAGE")
    threshold=median(x[1] for x,y in train)
    require(threshold>0 and min(sum(x[1]>=threshold for x,y in train),sum(x[1]<threshold for x,y in train))>=20,"TRAIN_REGIME_COVERAGE")
    baseline=fit(train,threshold,False);aug=fit(train,threshold,True)
    # All evaluation predictions fixed before consulting evaluation target values below.
    locked=[(f,x,baseline(x),aug(x)) if x is not None else (f,None,None,None) for f,phase,x in records if phase=="eval"]
    diffs=[];errors=[];regimes={"high":[],"low":[]}
    for f,x,p,q in locked:
        if x is None:diffs.append(None);continue
        y=target(f,fx)
        if y is None:dropped["eval:TARGET_GAP"]=dropped.get("eval:TARGET_GAP",0)+1;diffs.append(None);continue
        e=(abs(y-p),abs(y-q),abs(y),abs(y-x[0]));delta=e[0]-e[1]
        require(all(math.isfinite(z) for z in e),"NONFINITE_ERROR")
        errors.append(e);diffs.append(delta);regimes["high" if x[1]>=threshold else "low"].append(e)
    require(len(errors)>=100 and len(errors)/phase_counts["eval"]>=.70 and all(len(v)>=20 for v in regimes.values()),"EVAL_COVERAGE")
    ma=[mean(r[i] for r in errors) for i in range(4)];require(ma[0]>0,"ZERO_BASELINE")
    imp=ma[0]-ma[1];ci=block_interval(diffs);status="SUPPORTED_SCOPED_HISTORICAL_ASSOCIATION" if imp/ma[0]>=.05 and ci[0]>0 else "NOT_SUPPORTED"
    return {"status":status,"scope":"Historical revised reference-rate association only, not causal/PIT/prospective/OOS/strategy/ESA","source_attribution":["Commodity Futures Trading Commission, TFF Futures Only","Source: ECB statistics; derived reference-rate changes calculated by DF-FR"],"counts":{"calendar":phase_counts,"training":len(train),"evaluation":len(errors),"dropped":grouped(dropped),"cot_common_labels":len(common),"regime_evaluation":{k:len(v) for k,v in regimes.items()}},"primary":{"units":"natural-log JPY per GBP change","baseline_mae":ma[0],"augmented_mae":ma[1],"absolute_improvement":imp,"relative_improvement":imp/ma[0],"paired_calendar_13_week_block_95pct":ci,"bootstrap_draws":2000},"diagnostics":{"zero_change_mae":ma[2],"lag_persistence_mae":ma[3],"regime_mae":{k:{"baseline":mean(r[0] for r in v),"augmented":mean(r[1] for r in v)} for k,v in regimes.items()}},"historic_availability":"UNKNOWN","raw_rows_public":0,"orders":0,"esa":False}
def controls():
    assert math.isclose(math.log(2)-math.log(1),math.log(2))
    f=D(2021,7,9);d=[minus(f,n) for n in (7,14,21,28,35)];fx={x:float(i) for i,x in enumerate(d)};c=minus(f,28);cot={CODES[0]:{c:.25},CODES[1]:{c:-.5}}
    x,r=feature(f,fx,cot,[c]);assert r=="FEATURE_LOCKED" and x==(-1.,1.,.75)
    assert feature(f,fx,cot,[minus(f,23)])[0] is None
    assert feature(f,{},cot,[c])[0] is None
    # Known late report exclusion on exact label, regardless of value.
    late=D(2021,6,15);fl=late+dt.timedelta(days=24);assert fl==f and feature(f,fx,cot,[late])[1]=="COT_DELAY_EXCLUSION"
    assert target(f,fx) is None
    assert solve([[2.,0.],[0.,3.]],[4.,9.])==[2.,3.]
    try:solve([[1.,1.],[1.,1.]],[1.,1.])
    except ValueError:pass
    else:raise AssertionError("SINGULAR_ACCEPT")
    assert block_interval([.125,None]*26)==[.125,.125]
    assert all(f.weekday()==4 and f+dt.timedelta(days=7)<END for f in week_dates())
    return {"status":"PASS_SYNTHETIC_SCIENCE_CONTROLS","checks":10,"network_requests":0}
def main(ecb,capture_dir,out):
    private_empty(out)
    receipt=json.loads((capture_dir/"capture-receipt.json").read_bytes())
    require(receipt["status"]=="PASS_SCOPED_FIXED_CFTC_SOURCE" and receipt["http_attempts_reserved"]==1 and receipt["retry"]==0,"CAPTURE_RECEIPT")
    b=(capture_dir/"cot.private.csv").read_bytes();require(len(b)==receipt["bytes"]==104224 and sha(b)==receipt["sha256"]=="889ea14e9422f6238f7ef503807f29fb9063e88f95d8a3a2b5d049d72901ec2b","COT_PIN")
    try:
        result=compute(ecb_read_zip(ecb),parse_cot(b))
    except Exception as e:
        result={"status":"HOLD_SCIENCE_NO_RETRY","error_type":type(e).__name__,"reason":str(e) if isinstance(e,ValueError) and str(e).isupper() else "VALIDATION_FAILURE","raw_rows_public":0}
    writeonce(out/"aggregation.private.json",encode(result))
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 2 if result["status"].startswith("HOLD") else 0
def layout_controls():
    raw=b"artificial non-economic fixture"
    metadata=encode({"raw_sha256":sha(raw),"byte_count":len(raw)})
    def archive(items):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for name,b in items:z.writestr(name,b)
        return zipfile.ZipFile(io.BytesIO(buf.getvalue()))
    good=[("reference.csv",raw),("acquisition-receipt.json",metadata)]
    with archive(good) as z:
        assert ecb_bound_members(z,len(raw),sha(raw),len(metadata),sha(metadata))==raw
    cases=[
        (good[:1],len(raw),sha(raw),len(metadata),sha(metadata)),
        (list(reversed(good)),len(raw),sha(raw),len(metadata),sha(metadata)),
        (good+[("extra",b"x")],len(raw),sha(raw),len(metadata),sha(metadata)),
        ([good[0],("acquisition-receipt.json",metadata+b"x")],len(raw),sha(raw),len(metadata),sha(metadata)),
        (good,len(raw)+1,sha(raw),len(metadata),sha(metadata)),
        ([("reference.csv",raw+b"x"),good[1]],len(raw),sha(raw),len(metadata),sha(metadata)),
    ]
    for items,n,h,m,k in cases:
        with archive(items) as z:
            try:ecb_bound_members(z,n,h,m,k)
            except ValueError:pass
            else:raise AssertionError("EXPECTED_LAYOUT_REFUSAL")
    return {"status":"PASS_SYNTHETIC_LAYOUT_CONTROLS","checks":7,"network_requests":0}
if __name__=="__main__":
    if sys.argv[1:]==["--layout-controls"]:print(json.dumps(layout_controls(),sort_keys=True))
    elif sys.argv[1:]==["--controls"]:print(json.dumps(controls(),sort_keys=True))
    elif len(sys.argv)==5 and sys.argv[1]=="--execute-approved-once":sys.exit(main(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4])))
    else:sys.exit("USAGE")
