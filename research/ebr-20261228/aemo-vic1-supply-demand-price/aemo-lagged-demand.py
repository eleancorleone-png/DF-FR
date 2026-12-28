#!/usr/bin/env python3
"""Fixed offline descriptive science; no market request or trading."""
import argparse,datetime as dt,hashlib,json,math,random,re,time
from pathlib import Path
from collections import defaultdict
MONTHS=("2024-01","2024-07")
HOUR=dt.timedelta(hours=1)
MIN_DAY=31
SOURCE_SIZES={"2024-01":408883,"2024-07":412875}
PREFIX="https://www.nemweb.com.au/Reports/CURRENT/WebData/NEM/PRICEANDDEMAND/"
NREP=2000; BLOCK=7; SEED=20240107
def req(ok,s):
    if not ok:raise ValueError(s)
def avg(v): req(bool(v),"EMPTY");return math.fsum(v)/len(v)
def std(v):
    a=avg(v);return math.sqrt(avg([(x-a)**2 for x in v]))
def read_panel(p,pin):
    req(p.is_file() and not p.is_symlink() and p.stat().st_size<=300000,"PANEL_FILE")
    b=p.read_bytes();req(hashlib.sha256(b).hexdigest()==pin,"PANEL_HASH")
    x=json.loads(b);req(set(x)=={"schema","timezone","header","sources","hours"},"PANEL_SCHEMA")
    req(x["schema"]=="AEMO.VIC1.HOURLY.2024.JAN_JUL.v1" and x["timezone"]=="+10:00" and x["header"]==["REGION","SETTLEMENTDATE","TOTALDEMAND","RRP","PERIODTYPE"],"PANEL_IDENTITY")
    req(set(x["sources"])==set(x["hours"])==set(MONTHS),"PANEL_MONTHS")
    pp={}
    for m in MONTHS:
        s=x["sources"][m];req(set(s)=={"url","bytes","sha256","counts"} and s["bytes"]==SOURCE_SIZES[m] and bool(re.fullmatch(r"[a-f0-9]{64}",s["sha256"])),"SOURCE_RECEIPT")
        req(s["url"]==PREFIX+"PRICE_AND_DEMAND_"+m.replace("-","")+"_VIC1.CSV","SOURCE_URL")
        c=s["counts"]
        req(set(c)=={"expected_intervals","source_rows","valid_intervals","negative_rrp_intervals","zero_rrp_intervals","non_trade","invalid_numeric","absent_intervals","valid_hours","expected_hours","absent_or_invalid_hours"} and all(type(v) is int and v>=0 for v in c.values()),"COUNTS")
        req(c["expected_intervals"]==8928==c["source_rows"]+c["absent_intervals"] and c["source_rows"]==c["valid_intervals"]+c["non_trade"]+c["invalid_numeric"] and c["expected_hours"]==744==c["valid_hours"]+c["absent_or_invalid_hours"] and c["valid_intervals"]>=12*c["valid_hours"] and c["negative_rrp_intervals"]+c["zero_rrp_intervals"]<=c["valid_intervals"],"COUNT_CONTRACT")
        hh=x["hours"][m];req(len(hh)==744,"HOURLY_BOUND")
        start=dt.datetime.strptime(m,"%Y-%m");out=[]
        for i,row in enumerate(hh):
            req(type(row) is list and len(row)==3 and row[0]==(start+i*HOUR).isoformat(timespec="minutes"),"GRID")
            if row[1:] == [None,None]:out.append(None);continue
            req(all(type(v) is str for v in row[1:]),"NUMERIC_SCHEMA")
            d,r=map(float,row[1:]);req(math.isfinite(d) and d>=0 and math.isfinite(r),"NUMERIC")
            out.append((d,r))
        req(sum(v is not None for v in out)==c["valid_hours"],"PANEL_COUNTS")
        pp[m]=out
    return x,pp
def examples(m,h):
    start=dt.datetime.strptime(m,"%Y-%m")
    records=[]
    # Every record of the target hour is in the future relative to all chosen features.
    # Require full H-3 and H-2 features and H outcome; H-1 gap is never consulted.
    for i in range(3,744):
        if any(h[j] is None for j in (i-3,i-2,i)):continue
        t=start+i*HOUR
        records.append({"day":t.day-1,"hour":t.hour,"weekend":int(t.weekday()>=5),
                        "lag_price":h[i-2][1],"lag_demand":h[i-2][0],
                        "lag_change":h[i-2][0]-h[i-3][0],"target":h[i][1]})
    return records
def vector(r,keys,sc):
    # Intercept, fixed treatment coding hour0 omitted, weekend; then selected lag features.
    return [1.0]+[float(r["hour"]==h) for h in range(1,24)]+[float(r["weekend"])]+[(r[k]-sc[k][0])/sc[k][1] for k in keys]
def solve(a,b):
    n=len(b);m=[list(row)+[v] for row,v in zip(a,b)]
    scale=max(abs(a[i][i]) for i in range(n))
    for k in range(n):
        i=max(range(k,n),key=lambda j:abs(m[j][k]))
        req(abs(m[i][k])>1e-10*scale,"RANK_OR_ILL_CONDITIONED")
        m[i],m[k]=m[k],m[i];p=m[k][k]
        for j in range(k+1,n):
            f=m[j][k]/p
            for z in range(k+1,n+1):m[j][z]-=f*m[k][z]
            m[j][k]=0.0
    out=[0.0]*n
    for i in range(n-1,-1,-1):out[i]=(m[i][n]-math.fsum(m[i][j]*out[j] for j in range(i+1,n)))/m[i][i]
    req(all(math.isfinite(v) for v in out),"FIT_NONFINITE")
    # Fixed normal-equation residual guard, not model tuning.
    req(max(abs(math.fsum(row[j]*out[j] for j in range(n))-v) for row,v in zip(a,b))<=1e-7*max(1.0,max(abs(v) for v in b)),"FIT_RESIDUAL")
    return out
def fit(train,keys,sc):
    x=[vector(r,keys,sc) for r in train];y=[r["target"] for r in train];n=len(x[0]);cols=list(zip(*x))
    a=[[math.fsum(u*v for u,v in zip(c,d)) for d in cols] for c in cols]
    b=[math.fsum(u*v for u,v in zip(c,y)) for c in cols]
    return solve(a,b)
def predict(r,keys,sc,b):return math.fsum(x*y for x,y in zip(vector(r,keys,sc),b))
def score(y,p):
    e=[v-u for u,v in zip(y,p)]
    return {"mae_aud_per_mwh":avg([abs(v) for v in e]),"rmse_aud_per_mwh":math.sqrt(avg([v*v for v in e])),"bias_aud_per_mwh":avg(e)}
def block_ci(rec,base,plus):
    by=defaultdict(list)
    for r,b,p in zip(rec,base,plus):
        y=r["target"];by[r["day"]].append(abs(b-y)-abs(p-y))
    # All 31 calendar blocks retained; missing paired rows not imputed.
    sums=[math.fsum(by[i]) for i in range(MIN_DAY)];ns=[len(by[i]) for i in range(MIN_DAY)]
    rng=random.Random(SEED); draws=[]
    for _ in range(NREP):
        idx=[]
        while len(idx)<MIN_DAY:
            s=rng.randrange(MIN_DAY);idx.extend((s+j)%MIN_DAY for j in range(BLOCK))
        idx=idx[:MIN_DAY];n=sum(ns[i] for i in idx)
        req(n>0,"BOOT_EMPTY");draws.append(math.fsum(sums[i] for i in idx)/n)
    draws.sort()
    # Nearest-rank deterministic empirical 2.5 and 97.5 percentiles.
    return [draws[(NREP*25+999)//1000-1],draws[(NREP*975+999)//1000-1]]
def run_science(train,test):
    out={"train_common_rows":len(train),"eval_common_rows":len(test),"potential_each":741,
         "train_coverage":len(train)/741,"eval_coverage":len(test)/741,
         "eval_days_observed":len({r["day"] for r in test})}
    if len(train)*100<90*741 or len(test)*100<90*741 or out["eval_days_observed"]!=31:
        return dict(out,status="HOLD_COMMON_COVERAGE")
    keys=("lag_price","lag_demand","lag_change")
    sc={}
    for k in keys:
        v=[r[k] for r in train];m=avg(v);s=std(v)
        req(math.isfinite(m) and math.isfinite(s) and s>1e-12,"TRAIN_SCALING")
        sc[k]=(m,s)
    keyset={"CALENDAR":(),"BASELINE":("lag_price",),"DEMAND_AUGMENTED":keys}
    predictions={"PERSISTENCE":[r["lag_price"] for r in test]}
    for name,k in keyset.items():
        beta=fit(train,k,sc);predictions[name]=[predict(r,k,sc,beta) for r in test]
    y=[r["target"] for r in test]
    all_scores={k:score(y,v) for k,v in predictions.items()}
    a=all_scores["BASELINE"]["mae_aud_per_mwh"];b=all_scores["DEMAND_AUGMENTED"]["mae_aud_per_mwh"]
    delta=a-b;rel=delta/a if a>0 else None
    interval=block_ci(test,predictions["BASELINE"],predictions["DEMAND_AUGMENTED"])
    status="SUPPORTED_SCOPED_DESCRIPTIVE" if rel is not None and rel>=.05 and interval[0]>0 else ("HOLD_ZERO_BASELINE_MAE" if rel is None else "NOT_SUPPORTED")
    return dict(out,status=status,metrics=all_scores,mae_reduction_aud_per_mwh=delta,relative_mae_reduction=rel,
                paired_calendar_block_interval_aud_per_mwh=interval,block_days=BLOCK,bootstrap_draws=NREP,bootstrap_seed=SEED,
                eval_target_negative_hours=sum(v<0 for v in y),eval_target_zero_hours=sum(v==0 for v in y))
def control():
    assert solve([[2.0,0.0],[0.0,3.0]],[4.0,9.0])==[2.0,3.0]
    try:solve([[1.0,1.0],[1.0,1.0]],[1.0,1.0])
    except ValueError as e:assert str(e)=="RANK_OR_ILL_CONDITIONED"
    else:raise AssertionError("singularity")
    h=[(float(i),-float(i)) for i in range(744)];s=examples("2024-01",h)
    assert len(s)==741 and s[0]["lag_price"]==-1 and s[0]["lag_demand"]==1 and s[0]["lag_change"]==1 and s[0]["target"]==-3
    h[2]=None;assert len(examples("2024-01",h))==739
    r=score([-1.0,1.0],[0.0,0.0]);assert r["mae_aud_per_mwh"]==1 and r["bias_aud_per_mwh"]==0
    q=[{"day":i,"target":0.0} for i in range(31)]
    assert block_ci(q,[2.0]*31,[1.0]*31)==[1.0,1.0]
    assert run_science([],[])["status"]=="HOLD_COMMON_COVERAGE"
    print(json.dumps({"status":"PASS_OFFLINE_SCI_CONTROLS","checks":7}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--panel",type=Path);p.add_argument("--panel-sha");a=p.parse_args()
    if a.control and not a.panel and not a.panel_sha:control()
    elif not a.control and a.panel and a.panel_sha:
        try:
            t=time.monotonic();x,panel=read_panel(a.panel,a.panel_sha)
            if any(x["sources"][m]["counts"]["valid_hours"]*100<95*744 for m in MONTHS):r={"status":"HOLD_SOURCE_COVERAGE"}
            else:r=run_science(examples(MONTHS[0],panel[MONTHS[0]]),examples(MONTHS[1],panel[MONTHS[1]]))
            print(json.dumps(dict(r,panel_sha256=a.panel_sha,elapsed_seconds=round(time.monotonic()-t,6),raw_rows_public=0,orders=0),sort_keys=True,indent=2,allow_nan=False))
        except (ValueError,OverflowError,OSError,TypeError,KeyError) as e:
            print(json.dumps({"status":"HOLD_SCIENCE","error_type":type(e).__name__}));raise SystemExit(2)
    else:p.error("Choose control or exact captured panel.")
