#!/usr/bin/env python3
"""Fixed nonproduction historical association; local processing only. No orders or signal export."""
import argparse,datetime as dt,hashlib,json,math,os,random,re,stat
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
IDS=("CELR","ZEC","IOST","DASH","NANO_XNO","OMG","THETA")
START=dt.date(2019,5,1);END=dt.date(2024,12,31);SPLIT=dt.date(2022,1,1)
DAY=dt.timedelta(days=1);W=7*DAY
ATTR="Binance Vision historical Spot 1d kline archives, CC BY-NC-SA 4.0; personal non-production descriptive research only."
SEED=20190501;BLOCK=4;NREP=2000
def req(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")
def new(p,b):
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    req(p.read_bytes()==b,"READBACK")
def mean(v):req(bool(v),"EMPTY");return math.fsum(v)/len(v)
def load_panel(path,pin):
    req(path.is_file() and not path.is_symlink() and path.stat().st_size<=4_000_000,"PANEL_FILE")
    raw=path.read_bytes();req(sha(raw)==pin,"PANEL_SHA")
    p=json.loads(raw)
    req(set(p)=={"schema","attribution","manifest_sha256","slots","requests","counts","daily"} and p["schema"]=="DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1" and p["attribution"]==ATTR and p["slots"]==471 and 471<=p["requests"]<=942 and re.fullmatch(r"[a-f0-9]{64}",p["manifest_sha256"]),"PANEL_IDENTITY")
    req(set(p["daily"])==set(IDS),"IDENTITIES")
    req(sum(p["counts"].get(k,0) for k in ("VERIFIED","ARCHIVE_404","CHECKSUM_404"))==471,"SLOT_COUNTS")
    req(p["counts"].get("verified_source_rows",0)-p["counts"].get("event_excluded_rows",0)==sum(len(p["daily"][i]) for i in IDS),"ROW_COUNTS")
    ds={}
    for i in IDS:
        ds[i]={}
        for day,r in p["daily"][i].items():
            d=dt.date.fromisoformat(day);req(d.isoformat()==day and START<=d<=END and type(r) is list and len(r)==8,"DAY_SCHEMA")
            sym=r[0]
            if i=="NANO_XNO":req((sym=="NANO" and d<dt.date(2022,1,24)) or (sym=="XNO" and d>dt.date(2022,1,28)),"ALIAS_EVENT")
            else:req(sym==i and (i!="OMG" or d<dt.date(2024,6,17)),"SYMBOL_EVENT")
            req(all(type(v) is str for v in r[1:7]) and type(r[7]) is int and r[7]>=0,"TYPES")
            op,hi,lo,cl,q,tq=map(D,r[1:7]);req(all(x.is_finite() for x in (op,hi,lo,cl,q,tq)) and 0<lo<=min(op,cl)<=max(op,cl)<=hi and 0<=tq<=q,"NUMERIC")
            ds[i][d]=(sym,op,hi,lo,cl,q,tq,r[7])
    return p,ds
def midrank(v):
    n=len(v);req(n>1,"RANK_LENGTH")
    ii=sorted(range(n),key=lambda i:(v[i],i));out=[0.0]*n;j=0
    while j<n:
        k=j+1
        while k<n and v[ii[k]]==v[ii[j]]:k+=1
        r=(j+k-1)/2/(n-1)-.5
        for z in ii[j:k]:out[z]=r
        j=k
    return out
def corr(a,b):
    x=midrank(a);y=midrank(b)
    xx=math.fsum(v*v for v in x);yy=math.fsum(v*v for v in y)
    if yy==0:return None
    if xx==0:return 0.0
    return math.fsum(u*v for u,v in zip(x,y))/math.sqrt(xx*yy)
def mondays():
    m=START
    while m.weekday()!=0:m+=DAY
    while m+15*DAY<=END:
        if m+15*DAY<SPLIT or m>=SPLIT:yield m
        m+=W
def feat(rows):
    req(len(rows)==7 and len({x[0] for x in rows})==1,"FEATURE_ROWS")
    q=sum(x[5] for x in rows);tb=sum(x[6] for x in rows)
    if q<=0:return None
    # Full prior UTC week; no projected price or volume.
    return [float(rows[-1][4]/rows[0][1]-1),float(q),
            mean([math.log(float(x[2]/x[3])) for x in rows]),float(2*tb/q-1)]
def locked_features(ds):
    out=[];stats=Counter()
    for m in mondays():
        cohort=[];split="TRAIN" if m<SPLIT else "EVAL"
        stats[split+"_calendar"]+=1
        for i in IDS:
            rr=[ds[i].get(m+j*DAY) for j in range(7)]
            if any(x is None for x in rr) or len({x[0] for x in rr if x is not None})!=1:
                stats[split+"_feature_missing"]+=1;continue
            f=feat(rr)
            if f is None:stats[split+"_feature_zero_volume"]+=1;continue
            req(all(math.isfinite(v) for v in f),"FEATURE_NONFINITE")
            cohort.append({"identity":i,"symbol":rr[0][0],"feature":f})
        if len(cohort)>=4:
            for j in range(4):
                z=midrank([r["feature"][j] for r in cohort])
                for i,row in enumerate(cohort):row.setdefault("ranks",[]).append(z[i])
            stats[split+"_features_weeks"]+=1
        else:stats[split+"_too_few_features"]+=1
        out.append({"monday":m.isoformat(),"split":split,"cohort":cohort,"feature_group_ok":len(cohort)>=4})
    return out,stats
def target(ds,r,m):
    # Frozen initial name: no bridge across rename, no use of successor/settlement substitute.
    # Full Tue-Mon hold plus exit Tue open; no missing or halted day fabricated.
    z=[ds[r["identity"]].get(m+j*DAY) for j in range(8,16)]
    if any(x is None for x in z):return None
    if any(x[0]!=r["symbol"] for x in z):return None
    v=float(z[-1][1]/z[0][1]-1);req(math.isfinite(v),"TARGET_NONFINITE")
    return v
def with_targets(weeks,ds,split,stats):
    out=[]
    for w in weeks:
        if w["split"]!=split:continue
        if not w["feature_group_ok"]:out.append({**w,"targets":None});continue
        m=dt.date.fromisoformat(w["monday"])
        vals=[target(ds,r,m) for r in w["cohort"]]
        stats[split+"_label_opportunities"]+=len(vals)
        stats[split+"_missing_labels"]+=sum(v is None for v in vals)
        n=sum(v is not None for v in vals)
        # Fixed minimum and >=80% target coverage. No label replacements.
        ok=n>=4 and n*100>=80*len(vals)
        stats[split+"_target_eligible_weeks"]+=int(ok)
        stats[split+"_target_HOLD_weeks"]+=int(not ok)
        out.append({**w,"targets":vals,"target_group_ok":ok})
    return out
def solve(a,b):
    n=len(b);m=[list(r)+[v] for r,v in zip(a,b)];scale=max(abs(a[i][i]) for i in range(n))
    for k in range(n):
        i=max(range(k,n),key=lambda j:abs(m[j][k]));req(abs(m[i][k])>1e-10*scale,"RANK_GUARD")
        m[k],m[i]=m[i],m[k];p=m[k][k]
        for j in range(k+1,n):
            f=m[j][k]/p
            for z in range(k+1,n+1):m[j][z]-=f*m[k][z]
            m[j][k]=0.0
    out=[0.0]*n
    for i in range(n-1,-1,-1):out[i]=(m[i][n]-math.fsum(m[i][j]*out[j] for j in range(i+1,n)))/m[i][i]
    req(all(math.isfinite(v) for v in out),"FIT_NONFINITE")
    req(max(abs(math.fsum(row[j]*out[j] for j in range(n))-v) for row,v in zip(a,b))<=1e-7*max(1.0,max(abs(x) for x in b)),"FIT_RESIDUAL")
    return out
def fit(train,d):
    rows=[]
    for w in train:
        if not w.get("target_group_ok"):continue
        vv=w["targets"];valid=[v for v in vv if v is not None];mu=mean(valid)
        for r,v in zip(w["cohort"],vv):
            if v is not None:rows.append(([1.0]+r["ranks"][:d],v-mu,1/len(valid)))
    req(len(rows)>d+1,"INSUFFICIENT_FIT")
    n=d+1
    a=[[math.fsum(x[i]*x[j]*q for x,y,q in rows) for j in range(n)] for i in range(n)]
    b=[math.fsum(x[i]*y*q for x,y,q in rows) for i in range(n)]
    return solve(a,b)
def predictions(weeks,b0,b1):
    pp=[]
    for w in weeks:
        if not w["feature_group_ok"]:pp.append({**w,"scores":None});continue
        sc={}
        for name,d,b in (("BASELINE",3,b0),("IMBALANCE_AUGMENTED",4,b1)):
            sc[name]=[math.fsum(a*x for a,x in zip(b,[1.0]+r["ranks"][:d])) for r in w["cohort"]]
        pp.append({**w,"scores":sc})
    return pp
def groups(w):
    # Pure descriptive rank-tail groups selected by frozen fit score before target joins.
    # If a tie crosses cutoff, deterministic lexical identity for this diagnostic only.
    ret=w["targets"]; n=len(ret);k=n//3
    if any(x is None for x in ret):return None
    v={"EQUAL":mean(ret),"ZERO_REFERENCE":0.0}
    for arm in ("BASELINE","IMBALANCE_AUGMENTED"):
        order=sorted(range(n),key=lambda i:(w["scores"][arm][i],w["cohort"][i]["identity"]))
        v[arm+"_LOW"]=mean([ret[i] for i in order[:k]])
        v[arm+"_HIGH"]=mean([ret[i] for i in order[-k:]])
    return v
def ci(series):
    # series aligned to original consecutive eval Mondays; missing weeks remain None, not zero.
    n=len(series);rng=random.Random(SEED);vals=[]
    for _ in range(NREP):
        ids=[]
        while len(ids)<n:
            k=rng.randrange(n);ids.extend((k+j)%n for j in range(BLOCK))
        vv=[series[i] for i in ids[:n] if series[i] is not None]
        req(bool(vv),"EMPTY_BOOT")
        vals.append(mean(vv))
    vals.sort();return [vals[49],vals[1949]]
def evaluate(weeks,stats):
    loss=[];delta=[];rhos0=[];rhos1=[];gdata=[]
    for w in weeks:
        if not w.get("target_group_ok"):delta.append(None);continue
        v=w["targets"];i=[a for a,x in enumerate(v) if x is not None];rr=[v[j] for j in i]
        b=[w["scores"]["BASELINE"][j] for j in i];c=[w["scores"]["IMBALANCE_AUGMENTED"][j] for j in i]
        a0=corr(b,rr);a1=corr(c,rr)
        if a0 is None or a1 is None:stats["EVAL_target_all_tied"]+=1;delta.append(None);continue
        delta.append(a1-a0);rhos0.append(a0);rhos1.append(a1)
        mu=mean(rr);y=[x-mu for x in rr]
        loss.append([mean([abs(a-u) for a,u in zip(b,y)]),mean([abs(a-u) for a,u in zip(c,y)])])
        g=groups(w)
        if g is not None:gdata.append(g)
    n=len(rhos0); calendar=len(weeks)
    out={"eval_calendar_weeks":calendar,"eval_scored_weeks":n,
         "eval_complete_group_diagnostic_weeks":len(gdata),"eval_missing_rank_weeks":calendar-n}
    if n<50 or n*100<70*calendar:return dict(out,status="HOLD_EVAL_COVERAGE")
    diff=mean([v for v in delta if v is not None]);interval=ci(delta)
    out.update({"status":"SUPPORTED_SCOPED_DESCRIPTIVE" if diff>=.05 and interval[0]>0 else "NOT_SUPPORTED",
                "mean_weekly_spearman":{"baseline":mean(rhos0),"augmented":mean(rhos1),"difference":diff},
                "paired_4week_block_interval":interval,
                "mean_weekly_relative_return_mae":{"baseline":mean([x[0] for x in loss]),"augmented":mean([x[1] for x in loss])}})
    if gdata:
        mg={k:mean([r[k] for r in gdata]) for k in gdata[0]}
        out["reference_group_means"]=mg
        # Independent hypothetical one round-trip charge, applied equally to each nonzero asset group.
        out["hypothetical_cost_sensitivity"]=[{"roundtrip_bp":bp,"after_assumed_charge":{k:(0.0 if k=="ZERO_REFERENCE" else v-bp/10000) for k,v in mg.items()}} for bp in (0,5,10,25)]
    return out
def run(p,pin,root):
    req(root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700 and not any(root.iterdir()),"FRESH_PRIVATE_DIR")
    panel,ds=load_panel(p,pin)
    weeks,stats=locked_features(ds);lock=enc(weeks);new(root/"features.private.json",lock)
    tr=with_targets(weeks,ds,"TRAIN",stats)
    if stats["TRAIN_target_eligible_weeks"]<50 or stats["TRAIN_target_eligible_weeks"]*100<70*stats["TRAIN_calendar"]:
        out={"status":"HOLD_TRAIN_COVERAGE"}
    else:
        b0=fit(tr,3);b1=fit(tr,4)
        # No score or parameter ever printed or returned outside this owner-local directory.
        ev=predictions([w for w in weeks if w["split"]=="EVAL"],b0,b1)
        # Explicit private score lock before any eval target lookup; history bytes already parsed,
        # not an independently unavailable historical target and not a live PIT test.
        sc=enc(ev);new(root/"eval-score-lock.private.json",sc)
        tgt=with_targets(ev,ds,"EVAL",stats)
        new(root/"eval-target-ledger.private.json",enc(tgt))
        out=evaluate(tgt,stats);out["eval_score_lock_sha256"]=sha(sc)
    out.update({"counts":dict(stats),"panel_sha256":pin,"source_manifest_sha256":panel["manifest_sha256"],
                "feature_lock_sha256":sha(lock),"attribution":ATTR,"raw_rows_public":0,"orders":0})
    b=enc(out);new(root/"scientific-aggregate.private.json",b)
    print(json.dumps({"status":out["status"],"aggregate_sha256":sha(b),"aggregate_bytes":len(b),"raw_rows_public":0,"orders":0}))
def control():
    assert midrank([1.0,1.0,3.0])==[-.25,-.25,.5]
    assert abs(corr([1,2,3],[3,2,1])+1)<1e-12 and corr([1,1,1],[1,2,3])==0 and corr([1,2,3],[1,1,1]) is None
    assert solve([[2.0,0.0],[0.0,3.0]],[4.0,9.0])==[2.0,3.0]
    r=("CELR",D(2),D(3),D(1),D(2),D(10),D(5),1)
    f=feat([r]*7);assert f[0]==0 and f[1]==70 and f[3]==0
    ds={i:{} for i in IDS};m=dt.date(2019,5,6)
    ds["CELR"]={m+j*DAY:r for j in range(8,16)}
    assert target(ds,{"identity":"CELR","symbol":"CELR"},m)==0
    del ds["CELR"][m+9*DAY];assert target(ds,{"identity":"CELR","symbol":"CELR"},m) is None
    assert ci([.1]*20)==[.1,.1]
    assert all(m+15*DAY<=END and (m+15*DAY<SPLIT or m>=SPLIT) for m in mondays())
    print(json.dumps({"status":"PASS_OFFLINE_SCI_CONTROLS","checks":8}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--panel",type=Path);p.add_argument("--panel-sha");p.add_argument("--private-dir",type=Path);a=p.parse_args()
    if a.control and not any((a.panel,a.panel_sha,a.private_dir)):control()
    elif not a.control and all((a.panel,a.panel_sha,a.private_dir)):
        try:run(a.panel,a.panel_sha,a.private_dir)
        except (ValueError,ArithmeticError,OverflowError,OSError,TypeError,KeyError) as e:
            print(json.dumps({"status":"HOLD_SCIENCE_NO_RETRY","error_type":type(e).__name__}));raise SystemExit(2)
    else:p.error("Select controls or exact local pinned panel and fresh directory.")
