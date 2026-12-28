#!/usr/bin/env python3
import csv, json, sys, re, io, zipfile, hashlib, math, statistics, urllib.request, datetime, os
from pathlib import Path
from decimal import Decimal
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/ftp_202412/10_Industry_Portfolios_CSV.zip"
H=[1,3,6,9,12]
NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
D=Path.cwd()
def save(p,v):
    with (D/p).open("x",encoding="utf-8") as f: json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")
def sha(x):return hashlib.sha256(x).hexdigest()
def month_range(a,b):
    z=a
    while z<=b:
        yield z
        z=(z//100+1)*100+1 if z%100==12 else z+1
def parse(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xs=z.infolist()
        if len(xs)!=1 or xs[0].file_size>10_000_000 or not xs[0].filename.lower().endswith(".csv"): raise ValueError("archive structure")
        text=z.read(xs[0]).decode("utf-8-sig")
    rows={};marker=False;header=False
    for line in text.splitlines():
        s=line.strip()
        if not marker:
            if re.search(r"average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly",s,re.I):marker=True
            continue
        v=[x.strip() for x in next(csv.reader([line]))]
        if not header:
            if len(v)==11 and [x.lower() for x in v[1:]]==NAMES:header=True
            else:
                if s and len(v)>1: raise ValueError("unexpected value-weight monthly header")
            continue
        if len(v)!=11 or not re.fullmatch(r"\d{6}",v[0]):
            if rows:break
            continue
        m=int(v[0])
        if m>201912:break
        if m in rows:raise ValueError("duplicate month")
        f=[Decimal(x) for x in v[1:]]
        if any(not x.is_finite() or x in (Decimal("-99.99"),Decimal("-999")) or x<=-100 for x in f):raise ValueError("missing/invalid return")
        rows[m]=[float(x/100) for x in f]
    if list(rows)!=list(month_range(192607,201912)):raise ValueError("monthly coverage mismatch")
    return rows
def scores(rows,t,method):
    idx=list(rows);i=idx.index(t)
    r=[]
    for a in range(10):
        vals=[math.prod(1+rows[m][a] for m in idx[i-h:i])-1 for h in H]
        if i<12:raise ValueError("insufficient signal warmup")
        r.append(sum(vals)/5 if method=="combo" else vals[H.index(method)])
    return r
def weights(sc,k):
    order=sorted(range(len(sc)),key=lambda j:(-sc[j],j))
    s=set(order[:k]);return [1/k if j in s else 0 for j in range(len(sc))]
def step(w,prev,ret,c,first=False):
    T=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,ret))
    if abs(sum(w)-1)>1e-12 or min(w)<0 or gross<=-1 or not 0<=T<=2+1e-12:raise ValueError("economic identity")
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,ret)]
    if abs(sum(drift)-1)>1e-12 or min(drift)<-1e-15:raise ValueError("drift")
    return (1-c*T)*(1+gross)-1,T,drift
def summarize(seq,turn,member,dates):
    wealth=peak=1.;dd=0.;years={}
    for m,v in zip(dates,seq):
        wealth*=1+v;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
        yr=m//100;years[yr]=years.get(yr,1.)*(1+v)
    vol=statistics.stdev(seq)*math.sqrt(12)
    cagr=wealth**(12/len(seq))-1
    return {"months":len(seq),"cagr":cagr,"ann_vol_sample":vol,"max_month_end_dd":dd,"ann_total_mean_vol_ratio":statistics.mean(seq)*12/vol if vol else None,"paper_style_sharpe_3_81":(cagr-.0381)/vol if vol else None,"annual_gross_drift_l1":12*statistics.mean(turn),"annual_membership_oneway":sum(member)*12/(len(seq)-1),"year_return":{str(k):v-1 for k,v in years.items()}}
def experiment(rows,start,end):
    dates=list(month_range(start,end)); output={}; checks=0; max_sum_err=0
    for h in H+["combo"]:
        rankings=[scores(rows,t,h) for t in dates]
        for k in range(1,11):
            path=[weights(s,k) for s in rankings];prev=[0.]*10;old=None;g=[];turn=[];member=[]
            for t,w in zip(dates,path):
                gross,T,prev=step(w,prev,rows[t],0,old is None)
                checks+=3
                max_sum_err=max(max_sum_err,abs(sum(w)-1),abs(sum(prev)-1))
                g.append(gross);turn.append(T)
                if old is not None:member.append(sum(abs(a-b) for a,b in zip(w,old))/2)
                old=w
            for c in [0,.001,.0025,.005]:
                seq=[(1-c*T)*(1+v)-1 for T,v in zip(turn,g)]
                assert all(1+x>0 for x in seq)
                out=summarize(seq,turn,member,dates)
                output[f"{h}:{k}:{c}"]=out
    for key,x in output.items():
        h,k,c=key.split(":"); base=output[f"{h}:10:{c}"]
        yr=x.pop("year_return")
        # preserve baseline calendar year results only until the comparison pass below
        x["_year"]=yr
    for key,x in output.items():
        h,k,c=key.split(":");base=output[f"{h}:10:{c}"]
        x["fraction_years_beat_ew"]=sum(x["_year"][yr]>base["_year"][yr]+1e-12 for yr in x["_year"])/len(x["_year"])
        x["best_year"]=max(x["_year"].values()); x["worst_year"]=min(x["_year"].values())
    for x in output.values():x.pop("_year")
    return {"weights_drift_identity_checks":checks,"max_weight_sum_abs_error":max_sum_err,"results":output}
def preflight():
    r={m:[0.]*10 for m in month_range(192701,192802)};r[192712]=[.1,.2,0,0,0,0,0,0,0,0];r[192801]=[.9,-.9,0,0,0,0,0,0,0,0]
    assert weights(scores(r,192801,1),1)==[0.,1.]+[0.]*8
    w=weights([1.]*10,3);assert w[:3]==[1/3]*3 and sum(w[3:])==0
    rr,T,dr=step([.5,.5],[.5,.5],[.2,0],0);assert abs(rr-.1)<1e-15 and T==0 and abs(dr[0]-6/11)<1e-15
    rr,T,_=step([.5,.5],dr,[0.,0.],.005);assert abs(T-1/11)<1e-15 and abs(rr+.005/11)<1e-15
    rr,T,_=step([.5,.5],[0.,0.],[0.,0.],.005,first=True);assert T==1 and abs(rr+.005)<1e-15
    assert len(list(month_range(192801,200912)))==984 and len(list(month_range(201001,201912)))==120
    # Synthetic strict parser: full fake archive, missing and duplicate negative controls.
    def synth(dup=False,bad=False):
        s="Average Value Weighted Returns -- Monthly\n,"+",".join(NAMES)+"\n"
        for m in month_range(192607,201912):
            line=str(m)+","+(",".join(["-99.99"]+["0"]*9) if bad and m==192607 else ",".join(["0"]*10))+"\n"
            s+=line
            if dup and m==192607:s+=line
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("x.csv",s)
        return b.getvalue()
    assert len(parse(synth()))==1122
    for kw in ({"dup":True},{"bad":True}):
        try:parse(synth(**kw))
        except ValueError:pass
        else:raise AssertionError("negative control")
    return {"specific_controls":10,"status":"PASS"}
if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "check"
    p=preflight()
    if mode=="check":print(json.dumps(p));sys.exit(0)
    if mode!="actual":raise ValueError("mode")
    if (D/"attempt.json").exists() or (D/"source.zip").exists() or (D/"receipt.json").exists():raise RuntimeError("existing attempt; stop")
    save("attempt.json",{"started_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"url":URL,"request_count":1,"purpose":"private academic aggregate backtest"})
    req=urllib.request.Request(URL,headers={"User-Agent":"DF-FR academic research (noncommercial)"})
    with urllib.request.urlopen(req,timeout=30) as f:
        if f.status!=200 or f.geturl()!=URL:raise ValueError("source status/redirect")
        raw=f.read(4_000_001)
        if not 0<len(raw)<=4_000_000:raise ValueError("source bytes")
        meta={"http_status":f.status,"bytes":len(raw),"sha256":sha(raw),"last_modified":f.headers.get("Last-Modified"),"received_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    with (D/"source.zip").open("xb") as w:w.write(raw)
    save("source-receipt.json",meta)
    rows=parse(raw)
    old=experiment(rows,192801,200912);fresh=experiment(rows,201001,201912)
    author_cagr=[16.13,14.87,13.75,13.08,12.68,12.47,12.19,11.47,10.78,10.28]
    author_vol=[21.74,19.16,18.45,18.17,18.14,18.22,18.30,18.18,18.31,18.38]
    diffs=[]
    for k in range(1,11):
        x=old["results"][f"combo:{k}:0"]
        diffs.append({"k":k,"cagr_diff_percentage_points":100*x["cagr"]-author_cagr[k-1],"vol_diff_percentage_points":100*x["ann_vol_sample"]-author_vol[k-1]})
    result={"status":"ACTUAL_HISTORICAL_METHOD_REPRODUCTION","source":meta,"archive_months_parsed":len(rows),"preflight":p,"paper_period":old,"later_exposed_window":fresh,"combo_exhibit_4_6_differences":diffs,"new_provider_get":1,"raw_redistributed":False,"real_orders":0}
    save("receipt.json",result)
    print(json.dumps({"status":result["status"],"source":meta,"archive_months_parsed":len(rows),"preflight":p,"paper_checks":old["weights_drift_identity_checks"],"later_checks":fresh["weights_drift_identity_checks"],"receipt_sha256":sha((D/"receipt.json").read_bytes()),"receipt_bytes":(D/"receipt.json").stat().st_size,"combo_diffs":diffs,"selected_aggregates":{window:{key:x["results"][key] for key in ["combo:1:0","combo:2:0","combo:3:0","combo:10:0","combo:3:0.005","combo:10:0.005"]} for window,x in [("paper",old),("later",fresh)]}}))
