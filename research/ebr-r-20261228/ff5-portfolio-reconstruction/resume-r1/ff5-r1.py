#!/usr/bin/env python3
"""EBR-R FF5 portfolio-layer replication; stdout contains aggregate statistics only."""
import argparse, csv, hashlib, io, json, os, pathlib, re, stat, sys, urllib.request, zipfile
from fractions import Fraction as F
from datetime import datetime, timezone

ROOT = "https://mba.tuck.dartmouth.edu/"
SOURCES = {
    "A": ("pages/faculty/ken.french/Data_Library/Historical_Archives/08%202024%20Update/ftp/", "F-F_Research_Data_5_Factors_2x3_CSV.zip"),
    "BM": ("pages/faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/", "6_Portfolios_2x3_CSV.zip"),
    "OP": ("pages/faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/", "6_Portfolios_ME_OP_2x3_CSV.zip"),
    "INV": ("Pages/Faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/", "6_Portfolios_ME_INV_2x3_CSV.zip"),
}
FACTORS = ("SMB", "HML", "RMW", "CMA")
HEADERS = {"A": ("MKT-RF", "SMB", "HML", "RMW", "CMA", "RF")}
for k in ("BM", "OP", "INV"):
    HEADERS[k] = ("SMALL LO"+k, "ME1 "+k+"2", "SMALL HI"+k,
                  "BIG LO"+k, "ME2 "+k+"2", "BIG HI"+k)
CAP=2_000_000
RAW_CAP=8_000_000
TOL=F(15,1000)
END = 201912
VINTAGE_END=202407

def months(start,end):
    y,m=divmod(start,100); o=[]
    while y*100+m<=end:
        o.append(y*100+m)
        y,m=(y+1,1) if m==12 else (y,m+1)
    return o
MONTHS=months(196307,END)
assert len(MONTHS)==678

class Hold(Exception): pass
def need(ok,reason):
    if not ok: raise Hold(reason)
def sha(b): return hashlib.sha256(b).hexdigest()
def canon(obj): return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def write_new(p,b):
    with open(p,"xb") as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
def now(): return datetime.now(timezone.utc).isoformat()
def norm(x): return " ".join(x.strip().upper().split())
def fields(line): return next(csv.reader([line]))

def parse(key, filetext):
    lines=filetext.splitlines()
    # A is the first factor monthly header. Constituents must explicitly be the first
    # value-weighted monthly block, not equal-weighted, annual, number or firm sorts.
    if key=="A":
        idx=[i for i,l in enumerate(lines) if tuple(map(norm,fields(l)))==("",)+HEADERS[key]]
        need(bool(idx),"A_HEADER")
        at=idx[0]
        need(not any(re.match(r"^\s*\d{6}\s*,",l) for l in lines[:at]),"A_PRIOR_MONTHLY")
    else:
        mark=[i for i,l in enumerate(lines) if norm(l)=="AVERAGE VALUE WEIGHTED RETURNS -- MONTHLY"]
        need(len(mark)==1,"VW_MONTHLY_MARKER")
        at=mark[0]+1
        while at<len(lines) and not lines[at].strip(): at+=1
        need(at<len(lines) and tuple(map(norm,fields(lines[at])))==("",)+HEADERS[key],"VW_HEADER")
        need(not any(re.match(r"^\s*\d{6}\s*,",l) for l in lines[:mark[0]]),"PRIOR_MONTHLY")
    dates=[]; selected={}
    for l in lines[at+1:]:
        if not l.strip(): 
            if dates: break
            continue
        row=fields(l)
        need(len(row)==7 and re.fullmatch(r"\d{6}",row[0].strip()) is not None,"MONTHLY_SHAPE")
        d=int(row[0].strip()); dates.append(d)
        need(1<=d%100<=12 and d<=VINTAGE_END,"VINTAGE_OR_DATE")
        if d not in MONTHS: continue
        need(d not in selected,"DUPLICATE_MONTH")
        values=[]
        # Factor A market and RF are not in the tested contrast; ignore their numeric values.
        for v in (row[2:6] if key=="A" else row[1:]):
            s=v.strip()
            need(re.fullmatch(r"[-+]?\d+\.\d{1,2}" if key=="A" else r"[-+]?\d+\.\d{1,4}",s) is not None,"PRINT_PRECISION")
            x=F(s)
            need(x not in (F(-99,1),F("-99.99"),F(-999,1),F("-999.99")),"MISSING_SENTINEL")
            need(x>=-100 if key!="A" else True,"PORTFOLIO_RETURN_BOUND")
            values.append(x)
        selected[d]=tuple(values)
    need(bool(dates) and dates==months(dates[0],VINTAGE_END),"MONTH_COVERAGE_OR_VINTAGE")
    need(list(selected)==MONTHS,"SAMPLE_COVERAGE")
    return selected

def unzip(key,b):
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as f:
            infos=f.infolist()
            need(len(infos)==1,"ZIP_MEMBER_COUNT")
            i=infos[0]
            expected=SOURCES[key][1].replace("_CSV.zip",".CSV").lower()
            need(i.filename.lower()==expected and not i.is_dir() and i.file_size<=RAW_CAP and not i.flag_bits&1,"ZIP_MEMBER_CONTRACT")
            raw=f.read(i)
            need(len(raw)==i.file_size,"ZIP_SIZE")
            return raw.decode("cp1252"), sha(raw),len(raw)
    except (zipfile.BadZipFile,UnicodeError,RuntimeError): raise Hold("ZIP_OR_TEXT")

def build(bm,op,inv):
    # Column order strictly label checked. LoBM=Growth, LoOP=Weak, LoINV=Conservative.
    smb=sum((sum(x[:3])-sum(x[3:]) for x in (bm,op,inv)),F(0))/9
    hi_minus_lo=lambda x:(x[2]+x[5]-x[0]-x[3])/2
    return smb,hi_minus_lo(bm),hi_minus_lo(op),-hi_minus_lo(inv)

def stats(xs):
    avg=sum(xs,F(0))/len(xs)
    var=sum(((x-avg)**2 for x in xs),F(0))/(len(xs)-1)
    return {"n":len(xs),"mean_pp":round(float(avg),8),"sample_sd_pp":round(float(var)**.5,8),"positive_months":sum(x>0 for x in xs)}

def compare(tables):
    bs={d:build(*(tables[k][d] for k in ("BM","OP","INV"))) for d in MONTHS}
    periods=[("full",196307,201912),("early",196307,198912),("middle",199001,200412),("late",200501,201912)]
    out={}
    for i,name in enumerate(FACTORS):
        ds=[abs(bs[d][i]-tables["A"][d][i]) for d in MONTHS]
        out[name]={"checks":len(ds),"violations":sum(x>TOL for x in ds),"max_abs_pp":round(float(max(ds)),9),"mae_pp":round(float(sum(ds,F(0))/len(ds)),9),"periods":{}}
        for label,lo,hi in periods:
            sub=[d for d in MONTHS if lo<=d<=hi]
            out[name]["periods"][label]={"A":stats([tables["A"][d][i] for d in sub]),"B":stats([bs[d][i] for d in sub])}
    return out

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

PRIOR_PINS = {
    "A.zip": "1fe2f152df67c30146bbf6ebcc9c81d09f67ce403f2e99dfd736817150e10b14",
    "BM.zip": "7623f260cb4719d660c4ab000fd83d7fe9bc06d5cbe30d28adf888ea54df2494",
    "A.receipt.json": "b9f1f67522d6389c4d6e875bfb0d7d2a5ab86f4c9a3c2d00cd32cf6ac38ab615",
    "BM.receipt.json": "20710f6de3f90f92272d23ba5ca6276c35e8c3be3ace8dac88112288e9653037",
    "hold.json": "65ffcdc967791dc195b91a61feaba912f87694d853632ec98a5f4348383693da",
}
PRIOR_FILES=set(PRIOR_PINS)|{"A.attempt.json","BM.attempt.json"}

def verify_prior(prior,p):
    need(prior is not None and prior.is_dir() and not prior.is_symlink() and stat.S_IMODE(prior.stat().st_mode)==0o700,"PRIOR_DIR")
    need(prior.resolve()!=p.resolve() and prior.resolve() not in p.resolve().parents and p.resolve() not in prior.resolve().parents,"PRIOR_SEPARATION")
    need({x.name for x in prior.iterdir()}==PRIOR_FILES,"PRIOR_FILESET")
    for name,h in PRIOR_PINS.items():
        f=prior/name
        need(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600 and sha(f.read_bytes())==h,"PRIOR_PIN")
    for k in ("A","BM"):
        f=prior/(k+".attempt.json")
        need(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600,"PRIOR_ATTEMPT")
        j=json.loads(f.read_bytes())
        prefix,filename=SOURCES[k]
        need(j.get("attempt")==1 and j.get("url")==ROOT+prefix+filename,"PRIOR_ATTEMPT")
    j=json.loads((prior/"hold.json").read_bytes())
    need(j.get("status")=="HOLD" and j.get("reason")=="PRINT_PRECISION","PRIOR_HOLD")

def acquire(p,prior):
    need(not urllib.request.getproxies(),"PROXY_ACTIVE")
    op=urllib.request.build_opener(NoRedirect())
    tables={}; receipt={}
    verify_prior(prior,p)
    for key in ("A","BM"):
        b=(prior/(key+".zip")).read_bytes()
        h=json.loads((prior/(key+".receipt.json")).read_bytes())
        need(h.get("status")==200 and h.get("sha256")==sha(b) and h.get("bytes")==len(b),"PRIOR_RECEIPT")
        t,member_sha,member_bytes=unzip(key,b)
        tables[key]=parse(key,t)
        receipt[key]={**h,"member_sha256":member_sha,"member_bytes":member_bytes,"reused":True}
    for key in ("OP","INV"):
        prefix,filename=SOURCES[key]
        url=ROOT+prefix+filename
        # Durable admission records the sole attempt before actual network call.
        write_new(p/(key+".attempt.json"),canon({"url":url,"started_utc":now(),"attempt":1}))
        with op.open(urllib.request.Request(url,headers={"User-Agent":"DF-FR academic research; single fixed historical archive"}),timeout=60) as r:
            need(r.status==200 and r.geturl()==url,"HTTP_OR_REDIRECT")
            length=r.headers.get("Content-Length")
            need(length is None or 0<int(length)<=CAP,"HTTP_LENGTH")
            b=r.read(CAP+1)
            need(0<len(b)<=CAP and (length is None or int(length)==len(b)),"BODY_LENGTH")
            h={"status":r.status,"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag"),"bytes":len(b),"sha256":sha(b),"received_utc":now()}
        write_new(p/(key+".zip"),b)
        write_new(p/(key+".receipt.json"),canon(h))
        # SHA-256 here is local custody, not asserted publisher-signed provenance.
        t,member_sha,member_bytes=unzip(key,b)
        receipt[key]={**h,"member_sha256":member_sha,"member_bytes":member_bytes,"reused":False}
        tables[key]=parse(key,t)
    verify_prior(prior,p)
    o=compare(tables)
    accepted=all(v["violations"]==0 for v in o.values())
    result={"status":"PASS_SCOPED_PORTFOLIO_RECONSTRUCTION" if accepted else "NOT_SUPPORTED_ROUNDING_CONTRACT",
            "scope":"published gross portfolio-layer arithmetic only; no stock-level replication",
            "vintage":"July 2024 / released August 2024",
            "sample_months":len(MONTHS),"factor_month_checks":len(MONTHS)*4,
            "tolerance_pp":0.015,"checks":o,"receipts":receipt,"market_factor":"NOT_RECONSTRUCTED",
            "borrow_turnover_fees_and_actual_execution":"UNKNOWN","formal_qualification":"NONE"}
    # Only aggregate summary permitted by the data author; no row-level output.
    write_new(p/"aggregate.json",canon(result))
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 0 if accepted else 3

def control():
    c=0
    x=tuple(map(F,[1,2,3,4,5,6]))
    y=tuple(map(F,[0,2,4,6,8,10]))
    z=tuple(map(F,[2,0,8,3,9,10]))
    assert build(x,y,z)==(F(-13,3),F(2),F(4),F(-13,2));c+=1
    assert abs(TOL)<=TOL and F("0.01501")>TOL;c+=1
    def make(k):
        head=","+",".join(HEADERS[k])
        txt="" if k=="A" else "Average Value Weighted Returns -- Monthly\n"
        return txt+head+"\n"+"\n".join(str(d)+",1.00,2.00,3.00,4.00,5.00,6.00" for d in months(196307,VINTAGE_END))+"\n\n annual block"
    for k in SOURCES:
        v=parse(k,make(k));assert list(v)==MONTHS and len(v)==678;c+=1
    for k,change,reason in (("BM",lambda t:t.replace("Value Weighted","Equal Weighted"),"VW_MONTHLY_MARKER"),("BM",lambda t:t.replace("SMALL HIBM","SMALL LOXX"),"VW_HEADER"),("A",lambda t:t.replace("196308,","196307,"),"DUPLICATE_MONTH"),("A",lambda t:t.replace("196307,1.00,2.00","196307,1.00,-99.99"),"MISSING_SENTINEL"),("INV",lambda t:t.replace("202407,","202408,"),"VINTAGE_OR_DATE")):
        try: parse(k,change(make(k)));raise AssertionError("not rejected")
        except Hold as e: assert str(e)==reason;c+=1
    for k in SOURCES:
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as f:f.writestr(SOURCES[k][1].replace("_CSV.zip",".csv"),make(k))
        assert len(parse(k,unzip(k,b.getvalue())[0]))==678;c+=1
    # Only format contract expanded; exact arithmetic is preserved. 
    for k in ("BM","OP","INV"):
        assert len(parse(k,make(k).replace("1.00,","1.0000,")))==678;c+=1
    for k,precision in (("A","1.000"),("BM","1.00000")):
        txt=make(k)
        # A ignores market column: use second printed field (SMB).
        txt=txt.replace(",1.00,2.00,",",1.00,"+precision+",")
        try:parse(k,txt);raise AssertionError("precision not rejected")
        except Hold as e:assert str(e)=="PRINT_PRECISION";c+=1
    print(json.dumps({"controls":c,"network_get":0,"status":"PASS_SYNTHETIC"}))
    return 0

def main():
    a=argparse.ArgumentParser(); g=a.add_mutually_exclusive_group(required=True)
    g.add_argument("--control",action="store_true");g.add_argument("--execute-approved-local",action="store_true")
    a.add_argument("--private-dir",type=pathlib.Path);a.add_argument("--prior-private-dir",type=pathlib.Path);args=a.parse_args()
    os.umask(0o077)
    if args.control:return control()
    p=args.private_dir
    if p is None or not p.is_dir() or p.is_symlink() or any(p.iterdir()) or stat.S_IMODE(p.stat().st_mode)!=0o700 or os.geteuid()==0:
        print(json.dumps({"status":"HOLD_PRIVATE_DIR"}));return 2
    try:return acquire(p,args.prior_private_dir)
    except Hold as e: reason=str(e)
    except Exception as e: reason=type(e).__name__
    write_new(p/"hold.json",canon({"status":"HOLD","reason":reason,"time":now()}))
    print(json.dumps({"status":"HOLD","reason":reason}));return 2
if __name__=="__main__":sys.exit(main())
