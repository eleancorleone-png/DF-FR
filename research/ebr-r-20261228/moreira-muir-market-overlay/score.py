#!/usr/bin/env python3
"""Scoped Moreira-Muir historical market factor formula parity; no network or trading.
The NumPy reference fragments are adapted from ff-axi, Madalin-Stefan Titiriga
(commit c2b2ff336325782036f3f9d69bd12dc736d57fea, MIT; see LICENSE-ff-axi).
The independent implementation uses standard-library Fraction and fsum.
No individual daily/monthly observations or exposure paths are emitted.
"""
import argparse,csv,datetime,hashlib,io,json,math,re,statistics,sys,zipfile
from collections import defaultdict
from pathlib import Path
from fractions import Fraction
import numpy as np

def require(ok, reason):
    if not ok: raise ValueError(reason)
def sha(b): return hashlib.sha256(b).hexdigest()
def mid(s): return int(s[:4])*12+int(s[4:6])-1
LO,HI=mid("192607"),mid("201504")
def load(path,pin,daily):
    require(path.is_file() and not path.is_symlink(),"PRIVATE_SOURCE_REQUIRED")
    raw=path.read_bytes()
    require(sha(raw)==pin and 0<len(raw)<=8*1024*1024,"SOURCE_PIN")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        require(len(infos)==1 and not infos[0].is_dir() and 0<infos[0].file_size<=16*1024*1024,"ZIP_STRUCTURE")
        text=z.read(infos[0]).decode("ascii")
        member_sha=sha(text.encode("ascii"))
    rows=csv.reader(io.StringIO(text));out=defaultdict(list) if daily else {}
    header=False;seen=False;ended=False;previous=None;selected=0
    for row in rows:
        if not row or not any(x.strip() for x in row):
            if seen: ended=True
            continue
        col=[x.strip() for x in row]
        if col==["","Mkt-RF","SMB","HML","RF"]:
            if not header: header=True
            else: ended=True
            continue
        k=col[0]
        if not re.fullmatch(r"[0-9]{8}" if daily else r"[0-9]{6}",k):
            if seen: ended=True
            continue
        require(header and not ended and len(col)==5,"SOURCE_ROW_STRUCTURE")
        require(previous is None or k>previous,"SOURCE_DATE_ORDER")
        previous=k;seen=True
        try:
            if daily:datetime.date(int(k[:4]),int(k[4:6]),int(k[6:]))
            else:datetime.date(int(k[:4]),int(k[4:6]),1)
        except ValueError:raise ValueError("SOURCE_DATE") from None
        m=mid(k);v=Fraction(col[1])
        if LO<=m<=HI:
            require(v not in (Fraction("-99.99"),Fraction(-999)),"MISSING_MARKET_RETURN")
            if daily:out[m].append(v)
            else:out[m]=v
            selected+=1
    require(header and seen and sorted(out)==list(range(LO,HI+1)),"EXACT_MONTH_COVERAGE")
    if daily: require(all(2<=len(x)<=31 for x in out.values()),"DAILY_MONTH_COVERAGE")
    return out,{"sha256":pin,"bytes":len(raw),"member_sha256":member_sha,"selected_rows":selected,"selected_months":len(out)}
# Reference source fragments: ff-axi moreira_muir.py (MIT, pinned).
def reference_variance(daily,kind):
    x=np.array([float(v) for v in daily],dtype=np.float64)
    return float(((x-x.mean())**2).sum()) if kind=="paper_sum" else float(x.var(ddof=1))
def reference_scale(buy_hold,unscaled):
    return float(np.std(buy_hold,ddof=1)/np.std(unscaled,ddof=1))
def reference_managed(f,lagged_rv,c): return c / lagged_rv * f
# Independent exact daily variance; separate floating sample std with fsum.
def independent_variance(daily,kind):
    mu=sum(daily,Fraction(0))/len(daily)
    ss=sum(((x-mu)**2 for x in daily),Fraction(0))
    return ss if kind=="paper_sum" else ss/(len(daily)-1)
def sd(v):
    mu=math.fsum(v)/len(v)
    return math.sqrt(math.fsum((x-mu)**2 for x in v)/(len(v)-1))
def independent_scale(buy_hold,unscaled):return sd(buy_hold)/sd(unscaled)
def moments(x):
    avg=math.fsum(x)/len(x)
    sigma=sd(x)
    require(sigma>0,"ZERO_SAMPLE_STD")
    return {"mean_annualized_percent":avg*12,"vol_annualized_percent":sigma*math.sqrt(12),"sharpe_annualized":avg/sigma*math.sqrt(12)}
def alpha_beta(x,y):
    xm=math.fsum(x)/len(x);ym=math.fsum(y)/len(y)
    xx=math.fsum((i-xm)**2 for i in x)
    beta=math.fsum((i-xm)*(j-ym) for i,j in zip(x,y))/xx
    alpha=ym-beta*xm
    resid=[j-alpha-beta*i for i,j in zip(x,y)]
    return {"alpha_annualized_percent":12*alpha,"beta":beta,"r2":1-math.fsum(r*r for r in resid)/math.fsum((j-ym)**2 for j in y)}
def run(monthly,daily):
    n=0;maxdiff=0.
    def parity(x,y):
        nonlocal n,maxdiff
        require(math.isfinite(x) and math.isfinite(y),"NONFINITE")
        n+=1;maxdiff=max(maxdiff,abs(x-y))
        require(math.isclose(x,y,abs_tol=1e-10,rel_tol=1e-10),"A_B_PARITY")
    out={}
    months=list(range(LO+1,HI+1));require(len(months)==1065,"PAPER_SAMPLE_COUNT")
    fx=np.array([float(monthly[m]) for m in months]);f=[float(monthly[m]) for m in months]
    for kind in ("paper_sum","ff_axi_ddof1"):
        ar=np.array([reference_variance(daily[m-1],kind) for m in months])
        br=[independent_variance(daily[m-1],kind) for m in months]
        for x,y in zip(ar,br):
            require(x>0 and y>0,"NONPOSITIVE_VARIANCE");parity(float(x),float(y))
        raw=[float(monthly[m]/rv) for m,rv in zip(months,br)]
        aref=fx if kind=="paper_sum" else np.array([float(monthly[m]) for m in range(LO,HI+1)])
        bref=f if kind=="paper_sum" else [float(monthly[m]) for m in range(LO,HI+1)]
        ca=reference_scale(aref,fx/ar);cb=independent_scale(bref,raw);parity(ca,cb)
        aa=reference_managed(fx,ar,ca);bb=[cb*x for x in raw]
        for x,y in zip(aa,bb):parity(float(x),y)
        ma=moments([float(x) for x in aa]);mb=moments(bb)
        for k in ma:parity(ma[k],mb[k])
        ra=alpha_beta(f,[float(x) for x in aa]);rb=alpha_beta(f,bb)
        for k in ra:parity(ra[k],rb[k])
        out[kind]={"reference_months":len(bref),"scored_months":len(f),"c_ex_post":ca,"buy_hold":moments(f),"managed":ma,"regression":ra,"mean_exposure":math.fsum(ca/float(x) for x in ar)/len(ar),"gross_only":True}
    return {"status":"PASS_SCOPED_FORMULA_PARITY","independent_numeric_checks":n,"max_absolute_difference":maxdiff,"conventions":out,"paper_exact_replication":False,"later_transfer":"NOT_RUN","cost_turnover":"NOT_RUN","historical_first_availability":"UNKNOWN","source_redistribution":False}
def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    for k in ("daily","monthly"):p.add_argument("--"+k,type=Path,required=True);p.add_argument("--"+k+"-sha256",required=True)
    a=p.parse_args()
    try:
        require(np.__version__=="2.3.5","NUMPY_VERSION")
        mo,mp=load(a.monthly,a.monthly_sha256,False);da,dp=load(a.daily,a.daily_sha256,True)
        result=run(mo,da);require(sha(a.monthly.read_bytes())==mp["sha256"] and sha(a.daily.read_bytes())==dp["sha256"],"SOURCE_CHANGED")
        result["sources"]={"monthly":mp,"daily":dp};result["numpy"]=np.__version__
        print(json.dumps(result,sort_keys=True,allow_nan=False,separators=(",",":")))
        return 0
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,zipfile.BadZipFile,ArithmeticError):
        print('{"status":"HOLD_SOURCE_OR_PARITY_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())
