import json,hashlib,math
from fractions import Fraction as F
from collections import Counter
from importlib.metadata import version
import numpy as np
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint
METHODS=("holm","fdr_bh","fdr_by")
ALPHA=F(1,20)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def oracle(p,method):
    order=sorted(range(len(p)),key=lambda i:p[i]);n=len(p);a=[p[i] for i in order]
    if method=="holm":
        b=[max(a[j]*(n-j) for j in range(i+1)) for i in range(n)]
    else:
        h=sum((F(1,i) for i in range(1,n+1)),F(0)) if method=="fdr_by" else F(1)
        b=[min(a[j]*n*h/(j+1) for j in range(i,n)) for i in range(n)]
    out=[None]*n
    for i,v in zip(order,b):out[i]=min(F(1),v)
    return out
def library(p,method):
    r,a,_,_=multipletests([float(v) for v in p],alpha=float(ALPHA),method=method)
    o=oracle(p,method)
    need(all(abs(float(x)-float(y))<=1e-12 for x,y in zip(a,o,strict=True)),"ADJUSTED_PARITY")
    need(tuple(map(bool,r))==tuple(x<=ALPHA for x in o),"REJECT_PARITY")
    return [bool(x) for x in r]
def checked(rows,ids,pin):
    need(type(rows) is list and all(type(r) is dict and set(r)=={"id","p"} for r in rows),"SCHEMA")
    x=[r["id"] for r in rows]
    need(all(type(i) is str for i in x) and len(x)==len(set(x)) and set(x)==set(ids) and len(ids)==len(x),"FAMILY_MEMBERSHIP")
    need(all(type(r["p"]) is str for r in rows),"P_WIRE")
    try:p=[F(r["p"]) for r in rows]
    except (ValueError,ZeroDivisionError):raise ValueError("P_INVALID")
    need(all(0<=v<=1 for v in p),"P_RANGE")
    need(sha(canon(sorted(rows,key=lambda r:r["id"])))==pin,"FAMILY_PIN")
    return {m:dict(zip(x,library(p,m))) for m in METHODS}
def main():
    need(all(version(k)==v for k,v in {"statsmodels":"0.14.5","numpy":"2.3.5","scipy":"1.17.0","pandas":"2.2.3"}.items()),"VERSION")
    cases=[["0","1","0.025","0.025"],["0.05"],["0.01","0.025","0.05","0.2"],["0.004","0.02"]+["0.5"]*98,["0.0001","0.02"]+["0.5"]*98]
    exact=0
    for v in cases:
        for p in (v,list(reversed(v))):
            for m in METHODS:library(list(map(F,p)),m);exact+=1
    rows=[{"id":f"trial-{i:03d}","p":x} for i,x in enumerate(cases[3])]
    ids=[r["id"] for r in rows];pin=sha(canon(rows));full=checked(rows,ids,pin)
    full_counts={m:sum(r.values()) for m,r in full.items()}
    need(full_counts==dict.fromkeys(METHODS,0),"FULL_FIXTURE")
    need(checked(list(reversed(rows)),ids,pin)==full,"PERMUTE")
    truncated={m:sum(library(list(map(F,cases[3][:2])),m)) for m in METHODS}
    positive=[dict(r,p=x) for r,x in zip(rows,cases[4])]
    pos=checked(positive,ids,sha(canon(positive)))
    need({m:sum(r.values()) for m,r in pos.items()}=={"holm":1,"fdr_bh":1,"fdr_by":0},"POSITIVE")
    stronger=[dict(positive[0],p="0.00001")]+positive[1:]
    post=checked(stronger,ids,sha(canon(stronger)))
    need(all(sum(r.values())==1 for r in post.values()),"POST_FREEZE_POSITIVE")
    neg=[]
    for label,v,why in [
        ("truncated",rows[:2],"FAMILY_MEMBERSHIP"),("duplicate",rows[:-1]+[rows[0]],"FAMILY_MEMBERSHIP"),
        ("extra",rows+[{"id":"new","p":"0.5"}],"FAMILY_MEMBERSHIP"),
        ("float",[dict(rows[0],p=.004)]+rows[1:],"P_WIRE"),
        ("nan",[dict(rows[0],p="NaN")]+rows[1:],"P_INVALID"),
        ("range",[dict(rows[0],p="1.1")]+rows[1:],"P_RANGE"),
        ("mutated",[dict(rows[0],p="0.0001")]+rows[1:],"FAMILY_PIN"),
        ("missing_p",[{"id":rows[0]["id"]}]+rows[1:],"SCHEMA")]:
        try:checked(v,ids,pin)
        except ValueError as e:need(str(e)==why,label+str(e));neg.append(label)
        else:raise AssertionError(label)
    rng=np.random.Generator(np.random.PCG64(20261226));arms=[]
    for m in (20,100):
        for rho in (0.,.9):
            z=np.sqrt(rho)*rng.standard_normal((1000,1))+np.sqrt(1-rho)*rng.standard_normal((1000,m))
            ps=norm.sf(z)
            flags={"raw":np.any(ps<=.05,axis=1)}
            for method in METHODS:
                flags[method]=np.array([multipletests(r,alpha=.05,method=method)[0].any() for r in ps],dtype=bool)
            counts={k:int(v.sum()) for k,v in flags.items()}
            def interval(v):
                l,u=proportion_confint(v,1000,alpha=.05,method="wilson")
                return [round(float(l),6),round(float(u),6)]
            arms.append({"m":m,"rho":str(rho),"families":1000,"counts_any_false_rejection":counts,"wilson95":{k:interval(v) for k,v in counts.items()},"independent_raw_theory":round(1-.95**m,6) if rho==0 else None,"flags_sha256":{k:sha(np.packbits(v).tobytes()) for k,v in flags.items()},"p_values_sha256":sha(ps.astype("<f8").tobytes())})
    print(canon({"status":"PASS_SCOPED_SYNTHETIC_MULTIPLICITY","exact_vector_checks":exact,"negative":neg,"family_pin":pin,"family_count":100,"full_family_rejections":full_counts,"invalid_posthoc_truncated_rejections":truncated,"positive_counts":{m:sum(r.values()) for m,r in pos.items()},"post_freeze_stronger_counts":{m:sum(r.values()) for m,r in post.items()},"arms":arms,"seed":20261226,"formal_M9":"HOLD","real_requests":0,"real_orders":0}).decode())
if __name__=="__main__":main()
