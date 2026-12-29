# Local-only fixed 1h/4h sampling comparison; no source parsing or network in this core.
from fractions import Fraction as F
import math
ARMS=("ST_4H_10_3","ST_1H_10_3","ST_1H_40_3","SMA_4H_20","DONCHIAN_4H_20","HOLD","CASH")
FEES=(0,5,25,50)
HOUR=3600000;BUCKET=4*HOUR
DEV=(1583020800000,1609459200000) # 2020-03-01 to 2021-01-01 exclusive
OBS=(1609459200000,1672531200000) # 2021-01-01 to 2023-01-01 exclusive
def require(x,code):
    if not x:raise ValueError(code)
def st(rows,n):
    """Same reference recurrence as fixed R2; n is prelocked 10 or 40."""
    p=a=u=l=None;direction=1;trs=[];out=[]
    require(n in (10,40),"PERIOD")
    for o,h,lo,c in rows:
        require(0<lo<=min(o,c)<=max(o,c)<=h,"OHLC")
        tr=h-lo if p is None else max(h-lo,abs(h-p),abs(lo-p));trs.append(tr)
        if len(trs)>=n:
            first=a is None;a=sum(trs[-n:])/n if first else (a*(n-1)+tr)/n
            bu=(h+lo)/2+3*a;bl=(h+lo)/2-3*a
            u=bu if first or bu<u or p>u else u
            l=bl if first or bl>l or p<l else l
            direction=1 if first else (-1 if c>u else 1) if direction==1 else (1 if c<l else -1)
            out.append(int(direction==-1))
        else:out.append(None)
        p=c
    return out
def segments(hourly,coarse,window):
    """hourly/coarse mapping UTC millisecond opening->exact OHLC Fraction tuple.
    Coarse rows must independently equal aggregation of four complete hours.
    Only complete adjacent buckets join; incomplete/missing buckets break.
    """
    a,b=window;require(a%BUCKET==b%BUCKET==0 and a<b,"WINDOW")
    out=[];cur=[];bad=0
    for t in range(a,b,BUCKET):
        hs=[hourly.get(t+i*HOUR) for i in range(4)]
        agg=coarse.get(t)
        if any(x is None for x in hs):
            require(agg is None,"PARTIAL_COARSE_PRESENT")
            if cur:out.append(cur);cur=[]
            bad+=1;continue
        derived=(hs[0][0],max(x[1] for x in hs),min(x[2] for x in hs),hs[-1][3])
        require(agg==derived,"COARSE_IDENTITY")
        cur.append((t,tuple(hs),agg))
    if cur:out.append(cur)
    return out,bad
def targets(segment,reference):
    coarse=[x[2] for x in segment];fine=[h for x in segment for h in x[1]]
    # Existing source reference computes ST10/SMA20/Donchian20.
    ref=reference(coarse)
    fine_ref=reference(fine)
    st40=st(fine,40)
    for j in range(2,len(segment)-1):
        i=j-2 # full four-hour lag beyond close at bucket i.
        t=segment[j][0];require(segment[j+1][0]==t+BUCKET,"CLOCK")
        values=(ref[i][0],fine_ref[4*i+3][0],st40[4*i+3],ref[i][1],ref[i][2],1,0)
        if any(x is None for x in values):continue
        require(all(x in (0,1) for x in values),"TARGET")
        ret=float(coarse[j+1][0]/coarse[j][0]-1)
        require(math.isfinite(ret) and ret>-1,"RETURN")
        yield t,values,ret
def score(hourly,coarse,window,reference,step):
    segs,bad=segments(hourly,coarse,window);intervals=0;with_score=0
    accum={a:{str(f):{"net_log":0.,"gross_l1":0.,"fee_rate_sum":0.,"long_intervals":0,"position_switches":0,"marked_terminal_risk_segment_count":0,"segment_count":0} for f in FEES} for a in ARMS}
    for seg in segs:
        obs=list(targets(seg,reference))
        if not obs:continue
        intervals+=len(obs);with_score+=1
        for k,arm in enumerate(ARMS):
            for bp in FEES:
                prev=[0.,1.];last=0;z=accum[arm][str(bp)]
                for _,v,r in obs:
                    target=v[k];net,turn,prev=step([float(target),float(1-target)],prev,[r,0.],bp/10000)
                    require(math.isfinite(net) and net>-1,"WEALTH")
                    z["net_log"]+=math.log1p(net);z["gross_l1"]+=turn;z["fee_rate_sum"]+=bp*turn/10000
                    z["long_intervals"]+=target;z["position_switches"]+=int(target!=last);last=target
                z["marked_terminal_risk_segment_count"]+=last;z["segment_count"]+=1
    require(intervals>0,"NO_COMMON_EVALUABLE_INTERVAL")
    return {"technical":{"segments":len(segs),"segments_scored":with_score,"missing_or_incomplete_buckets":bad,"common_intervals":intervals,"arms":len(ARMS),"fee_points":len(FEES)},"private_economics":accum}

import argparse,calendar,csv,datetime as dt,hashlib,importlib.util,io,json,os,pathlib,re,stat,sys,zipfile
REFERENCE_SHA="184fc436fd85bec4df2f558c044f74a6bb92cc24be43b41f11bfa4ee46727314"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
CAPTURE_REF="95f925b6287672ef4d6163846d33a5336206d785"
def h(b):return hashlib.sha256(b).hexdigest()
def pinned_module(path,sha,name):
    require(h(path.read_bytes())==sha,"LIBRARY_PIN")
    sp=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def validfile(p):
    require(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_FILE")
    return p.read_bytes()
def months(window):
    a,b=window
    d=dt.datetime.fromtimestamp(a//1000,dt.timezone.utc)
    while int(d.timestamp())*1000<b:
        yield d.year,d.month
        d=d.replace(year=d.year+(d.month==12),month=d.month%12+1)
def read_input(root,window):
    expected={"BTCUSDT-1h-%04d-%02d.zip"%p for p in months((DEV[0],OBS[1]))}
    records=[json.loads(x) for x in validfile(root/"sources.private.jsonl").splitlines()]
    require(len(records)==len(expected) and {x["slot"] for x in records}==expected,"SOURCE_ROSTER")
    notes={x["slot"]:x for x in records}
    hourly={};coarse={};skipped=0
    for y,m in months(window):
        name=f"BTCUSDT-1h-{y:04d}-{m:02d}.zip"
        raw=validfile(root/"raw"/name);checksum=validfile(root/"raw"/(name+".CHECKSUM"))
        require(0<len(raw)<=128000 and len(checksum)<=512,"SIZE")
        require(re.fullmatch(rb"([0-9a-fA-F]{64})[ \t]+\*?"+re.escape(name.encode())+rb"\r?\n?",checksum) and checksum[:64].decode().lower()==h(raw),"CHECKSUM")
        note=notes[name];require(note["zip_bytes"]==len(raw) and note["zip_sha256"]==h(raw) and note["checksum_verified"] is True,"SOURCE_IDENTITY")
        t0=int(dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp())*1000;tn=t0+calendar.monthrange(y,m)[1]*24*HOUR
        def rows(text,unit,output,drop):
            n=0;last=None;bad=0
            for r in csv.reader(io.StringIO(text),strict=True):
                require(len(r)==12 and re.fullmatch(r"\d{13}",r[0]) and re.fullmatch(r"\d{13}",r[6]),"ROW")
                t=int(r[0]);end=int(r[6]);require(t0<=t<tn and t%unit==0 and (last is None or last<t),"CLOCK")
                last=t
                if end!=t+unit-1:
                    require(drop,"COARSE_CLOSE");bad+=1;continue
                vals=tuple(F(r[i]) for i in (1,2,3,4))
                require(0<vals[2]<=min(vals[0],vals[3])<=max(vals[0],vals[3])<=vals[1] and t not in output,"OHLC")
                output[t]=vals;n+=1
            return n,bad
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            xs=z.infolist();require(len(xs)==1 and xs[0].filename==name[:-4]+".csv" and xs[0].file_size<=500000 and z.testzip() is None,"ZIP")
            n,bad=rows(z.read(xs[0]).decode("ascii"),HOUR,hourly,True)
        require(n==note["rows"],"HOUR_COUNT");skipped+=bad
        p=root/(name.replace("1h","4h")[:-4]+".private.csv")
        rows(validfile(p).decode("ascii"),BUCKET,coarse,False)
    return hourly,coarse,skipped
def controls(reference,step):
    checks=0;t=DEV[0];o=(F(100),F(101),F(99),F(100))
    fine={t+i*HOUR:o for i in range(32*4)};coarse={t+i*BUCKET:o for i in range(32)};scope=(t,t+32*BUCKET)
    ss,bad=segments(fine,coarse,scope);assert len(ss)==1 and bad==0;checks+=1
    assert st([o]*32,10)==[x[0] for x in reference([o]*32)];checks+=1
    scored=list(targets(ss[0],reference));assert len(scored)==9 and scored[0][0]==t+22*BUCKET and scored[-1][0]==t+30*BUCKET;checks+=1
    q=score(fine,coarse,scope,reference,step);assert q["technical"]["common_intervals"]==9 and q["private_economics"]["HOLD"]["25"]["gross_l1"]==2;checks+=1
    assert q["private_economics"]["CASH"]["25"]["gross_l1"]==0;checks+=1
    f2=dict(fine);f2.pop(t+15*BUCKET+HOUR);c2=dict(coarse);c2.pop(t+15*BUCKET)
    ss2,bad2=segments(f2,c2,scope);assert len(ss2)==2 and bad2==1 and not any(targets(s,reference) and list(targets(s,reference)) for s in ss2);checks+=1
    try:segments(f2,coarse,scope);raise AssertionError("partial bucket must reject")
    except ValueError as e:assert str(e)=="PARTIAL_COARSE_PRESENT";checks+=1
    corrupt=dict(coarse);corrupt[t]=(F(100),F(102),F(99),F(100))
    try:segments(fine,corrupt,scope);raise AssertionError("coarse mismatch must reject")
    except ValueError as e:assert str(e)=="COARSE_IDENTITY";checks+=1
    assert tuple(st([o]*39,40))==(None,)*39 and st([o]*40,40)[-1]==0;checks+=1
    print(json.dumps({"status":"PASS_ARTIFICIAL_ONLY","new_controls":checks,"market_reads":0,"economic_values_exported":0}))
def write_private(p,obj):
    with p.open("x") as f:json.dump(obj,f,allow_nan=False,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
def main():
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("controls","development","observation"))
    for k in ("reference","kernel","source","out","protocol","dev-receipt"):p.add_argument("--"+k,type=pathlib.Path)
    p.add_argument("--protocol-sha256");n=p.parse_args();sys.dont_write_bytecode=True;os.umask(0o077)
    ref=pinned_module(n.reference,REFERENCE_SHA,"fixed_r2").signal;step=pinned_module(n.kernel,KERNEL_SHA,"fixed_kernel").step
    if n.phase=="controls":controls(ref,step);return
    pb=n.protocol.read_bytes();require(h(pb)==n.protocol_sha256,"PROTOCOL_PIN")
    proto=json.loads(pb);require(proto["code_sha256"]==h(pathlib.Path(__file__).read_bytes()) and proto["capture_source_ref"]==CAPTURE_REF and proto["source_scope"]=="ORIGINAL_HOST_LOCAL_ONLY_APPROVED" and proto["economic_output"]=="PRIVATE_NO_MODEL_READ_OR_TRANSFER","PROTOCOL")
    if n.phase=="observation":
        dev=json.loads(validfile(n.dev_receipt));require(dev["status"]=="LOCAL_COMPLETE_PRIVATE_ONLY" and dev["phase"]=="development" and dev["protocol_sha256"]==n.protocol_sha256,"DEV_RECEIPT")
    scope=DEV if n.phase=="development" else OBS
    hourly,coarse,skipped=read_input(n.source,scope)
    r=score(hourly,coarse,scope,ref,step)
    n.out.mkdir(mode=0o700,exist_ok=False)
    write_private(n.out/"private-report.json",r)
    safe={"status":"LOCAL_COMPLETE_PRIVATE_ONLY","phase":n.phase,"protocol_sha256":n.protocol_sha256,"technical":r["technical"],"valid_hour_count":len(hourly),"complete_4h_count":len(coarse),"invalid_close_rows_excluded":skipped,"economic_values_exported":0}
    write_private(n.out/"technical-receipt.json",safe)
    print(json.dumps(safe,sort_keys=True))
if __name__=="__main__":
    try:main()
    except Exception:
        print(json.dumps({"status":"HOLD_LOCAL_SOURCE_OR_CONTRACT","economic_values_exported":0}));raise SystemExit(1)
