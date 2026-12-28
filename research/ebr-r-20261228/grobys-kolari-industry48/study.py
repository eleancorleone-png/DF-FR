#!/usr/bin/env python3
import csv, json, io, zipfile, hashlib, math, statistics, urllib.request, datetime, re, sys
from decimal import Decimal
from pathlib import Path
D=Path.cwd()
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/ftp_202412/48_Industry_Portfolios_CSV.zip"
RULES=[(1,0),(6,1),(12,1)]
COSTS=[0,.001,.0025,.005]
def save(name,v):
    with (D/name).open("x",encoding="utf-8") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")
def sha(b):return hashlib.sha256(b).hexdigest()
def months(a,b):
    while a<=b:
        yield a
        a=(a//100+1)*100+1 if a%100==12 else a+1
def parse(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)!=1 or not infos[0].filename.lower().endswith(".csv") or infos[0].file_size>20_000_000:raise ValueError("unexpected archive")
        text=z.read(infos[0]).decode("utf-8-sig")
    start=False; names=None;rows={}
    for line in text.splitlines():
        s=line.strip()
        if not start:
            if re.search(r"average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly",s,re.I):start=True
            continue
        v=[x.strip() for x in next(csv.reader([line]))]
        if names is None:
            if len(v)==49 and all(v[1:]) and len(set(v[1:]))==48:names=v[1:]
            elif s and len(v)>1:raise ValueError("monthly value-weighted header invalid")
            continue
        if len(v)!=49 or not re.fullmatch(r"\d{6}",v[0]):
            if rows:break
            continue
        m=int(v[0])
        if m>201802:break
        if m in rows:raise ValueError("duplicate month")
        out=[]
        for a in v[1:]:
            f=Decimal(a)
            if not f.is_finite():raise ValueError("nonfinite")
            if f in (Decimal("-99.99"),Decimal("-999")):out.append(None)
            else:
                if f<-100:raise ValueError("bad return")
                out.append(float(f/100))
        rows[m]=out
    if list(rows)!=list(months(192607,201802)) or not names:raise ValueError("coverage")
    return names,rows
def position(data,i,h,skip):
    lo=i-skip-h;hi=i-skip
    if lo<0:raise ValueError("no warmup")
    scores={};n=len(data[i])
    for j in range(n):
        seq=[data[t][j] for t in range(lo,hi)]
        if all(x is not None for x in seq):scores[j]=math.prod(Decimal(1)+Decimal(str(x)) for x in seq)-Decimal(1)
    ranked=sorted(scores,key=lambda j:(-scores[j],j))
    k=len(ranked)//5
    if k==0:return None,None,len(ranked),False
    longs=set(ranked[:k]);shorts=set(ranked[-k:])
    if len(longs&shorts)>0:raise ValueError("overlap")
    longs_w=[1/k if j in longs else 0. for j in range(n)]
    shorts_w=[1/k if j in shorts else 0. for j in range(n)]
    tie_at_cut=(scores[ranked[k-1]]==scores[ranked[k]] or scores[ranked[-k]]==scores[ranked[-k-1]])
    return longs_w,shorts_w,len(ranked),tie_at_cut
def legs(x,L,S):
    if any((a or b) and v is None for a,b,v in zip(L,S,x)):return None
    l=sum(a*v for a,v in zip(L,x) if a);s=sum(b*v for b,v in zip(S,x) if b)
    return l,s,l-s
def turnover(L,S,prev,initial=False):
    if initial:return 2.
    if prev is None:return None
    return sum(abs(a-b) for a,b in zip(L,prev[0]))+sum(abs(a-b) for a,b in zip(S,prev[1]))
def calc(data,dates):
    i0=dates.index(192708);series={};checks=0;diag={}
    for h,g in RULES:
        tag=f"{h}-{g}-1";out={};prev=None;eligible=[];tie=0;missing_formation=0;missing_eval=0;missing_cost=0
        for i in range(i0,len(dates)):
            L,S,n,t=position(data,i,h,g);eligible.append(n);tie+=t
            if L is None:
                prev=None;missing_formation+=1;continue
            assert abs(sum(L)-1)<1e-12 and abs(sum(S)-1)<1e-12 and all(a*b==0 for a,b in zip(L,S))
            checks+=3
            f=turnover(L,S,prev,i==i0);prev=(L,S)
            w=legs(data[i],L,S)
            if w is None:
                missing_eval+=1;continue
            if f is None:missing_cost+=1
            out[dates[i]]=(w,f)
            checks+=1
        series[tag]=out
        diag[tag]={"eligible_min":min(eligible),"eligible_max":max(eligible),"eligible_mean":statistics.mean(eligible),"ties_at_boundary_count":tie,"no_formation":missing_formation,"missing_selected_outcome":missing_eval,"unknown_turnover":missing_cost,"gross_valid_months":len(out)}
    return series,diag,checks
def stats(vals):
    s=statistics.stdev(vals)
    return {"n":len(vals),"monthly_mean_pct":100*statistics.mean(vals),"monthly_sd_pct":100*s,"annualized_spread_mean_sd_ratio":statistics.mean(vals)/s*math.sqrt(12) if s else None,"min_month_pct":100*min(vals),"max_month_pct":100*max(vals)}
def output(series,dates):
    agg={}
    for tag,x in series.items():
        s={m:q for m,q in x.items() if m in dates}
        vv=[q[0][2] for q in s.values()]
        res={"gross":stats(vv),"long_leg_mean_pct":100*statistics.mean(q[0][0] for q in s.values()),"short_underlying_mean_pct":100*statistics.mean(q[0][1] for q in s.values()),"target_L1_mean":statistics.mean(q[1] for q in s.values() if q[1] is not None),"cost_proxy":{}}
        for c in COSTS:
            z=[q[0][2]-c*q[1] for q in s.values() if q[1] is not None]
            res["cost_proxy"][str(c)]=stats(z)
        agg[tag]=res
    pairs={}
    for a,b in [(list(series)[0],list(series)[1]),(list(series)[0],list(series)[2]),(list(series)[1],list(series)[2])]:
        common=sorted(set(series[a])&set(series[b])&set(dates))
        corr=statistics.correlation([series[a][m][0][2] for m in common],[series[b][m][0][2] for m in common])
        pairs[a+"|"+b]={"n":len(common),"pearson":corr}
    return {"summary":agg,"pair_correlation":pairs}
def check():
    # Formation, not current observation, decides eligibility and rank.
    x=[[0.]*10 for _ in range(14)]
    x[11]=[.2,.1,0,0,0,0,0,0,-.1,-.2]
    x[12]=[-.9,-.8,0,0,0,0,0,0,.8,.9]
    x[13]=[1.,1.,0,0,0,0,0,0,-.5,-.5]
    L,S,n,t=position(x,13,1,1);assert L[:2]==[.5,.5] and S[-2:]==[.5,.5]
    l,s,g=legs(x[13],L,S);assert l==1 and s==-.5 and g==1.5
    L2,S2,_,_=position(x,13,1,0);assert L2[-2:]==[.5,.5] and S2[:2]==[.5,.5]
    assert turnover(L2,S2,(L,S))==4 and turnover(L,S,(L,S))==0 and turnover(L,S,None,True)==2
    assert legs([None]+x[13][1:],L,S) is None
    x[11][0]=None;L,S,n,_=position(x,13,1,1);assert n==9 and L[0]==0
    assert len(list(months(192708,201802)))==1087
    return {"status":"PASS","controls":9}
if __name__=="__main__":
    p=check();mode=sys.argv[1]
    if mode=="check":print(json.dumps(p));sys.exit(0)
    if mode!="actual":raise ValueError("mode")
    if any((D/n).exists() for n in ("attempt.json","source.zip","receipt.json")):raise ValueError("existing attempt")
    save("attempt.json",{"utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"url":URL,"count":1})
    req=urllib.request.Request(URL,headers={"User-Agent":"DF-FR academic research (noncommercial)"})
    with urllib.request.urlopen(req,timeout=30) as f:
        if f.status!=200 or f.geturl()!=URL:raise ValueError("status/redirect")
        raw=f.read(5_000_001)
        if not 0<len(raw)<=5_000_000:raise ValueError("sizing")
        meta={"http_status":f.status,"bytes":len(raw),"sha256":sha(raw),"last_modified":f.headers.get("Last-Modified"),"received_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    with (D/"source.zip").open("xb") as z:z.write(raw)
    save("source-receipt.json",meta)
    names, rows=parse(raw);d=list(rows);x=list(rows.values())
    s,diag,checks=calc(x,d)
    prior={"1-0-1":{"mean":.62,"sd":4.39},"6-1-1":{"mean":.57,"sd":4.14},"12-1-1":{"mean":.80,"sd":5.03}}
    main=output(s,set(months(192708,201802)));sub=output(s,set(months(197001,201802)))
    diffs={k:{"mean_pct_diff":main["summary"][k]["gross"]["monthly_mean_pct"]-v["mean"],"sd_pct_diff":main["summary"][k]["gross"]["monthly_sd_pct"]-v["sd"]} for k,v in prior.items()}
    r={"status":"ACTUAL_LATER_VINTAGE_PLAIN_INDUSTRY_SPREAD_REPRODUCTION","source":meta,"parsed_months":len(rows),"industry_count":len(names),"preflight":p,"checks":checks,"eligibility":diag,"full_window_192708_201802":main,"fixed_subgroup_197001_201802":sub,"paper_table2_differences":diffs,"source_gets":1,"real_orders":0}
    save("receipt.json",r);print(json.dumps({"result":r,"receipt_sha256":sha((D/"receipt.json").read_bytes()),"bytes":(D/"receipt.json").stat().st_size}))
