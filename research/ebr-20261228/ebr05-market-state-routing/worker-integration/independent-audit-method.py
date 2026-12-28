"""Portable reconstruction of independent EBR05 audit method, not captured execution bytes.
Read only locally authorized sources and public aggregate. No output of source rows.
Usage: python independent-audit-method.py FF_ZIP FEDS_CSV ACTUAL_AGGREGATE_JSON
This archived reconstruction was not executed at archival time.
"""
import sys, csv, io, zipfile, hashlib, json, datetime, math, random
from fractions import Fraction as Q
from pathlib import Path

PINS = ("0b04328f5d25a6037281de3d7778ebd3932aebffba6fd4eb3fdfec44d4ba5a06",
        "4a4bcdf5694c254b2c372d9694a28a8581103a0dcdf10fc36b60231edee8984d")
NAMES = ("BMdec", "Mom12m", "GP", "CASH")
COSTS = (0, 10, 25, 50)

def sha(b): return hashlib.sha256(b).hexdigest()
def avg(v): return sum(v, Q(0))/len(v)
def dates(start, n): return [(start+i//12)*100+1+i%12 for i in range(n)]
def rows(ff, fed):
    assert len(ff)==12929 and len(fed)==3055917 and (sha(ff),sha(fed))==PINS
    with zipfile.ZipFile(io.BytesIO(ff)) as z:
        members=[x for x in z.infolist() if not x.is_dir()]
        assert len(members)==1 and members[0].file_size<=2000000
        m={}
        for row in csv.reader(io.StringIO(z.read(members[0]).decode("utf-8-sig"))):
            if len(row)==5 and row[0].strip().isdigit() and len(row[0].strip())==6:
                k=int(row[0]); assert k not in m; m[k]=Q(row[1].strip())
    f={}
    for row in csv.DictReader(io.StringIO(fed.decode("utf-8-sig"))):
        d=None
        for fmt in ("%Y-%m-%d","%m/%d/%Y","%Y%m%d"):
            try: d=datetime.datetime.strptime(row["date"].strip(),fmt); break
            except ValueError: pass
        assert d is not None
        k=d.year*100+d.month; assert k not in f
        f[k]=tuple(Q(row[x].strip()) for x in NAMES[:3]) if 200001<=k<=201912 else None
    assert len(m)==1177 and len(f)==1140
    assert sorted(f)==dates(1926,1140)
    assert sorted(m)==dates(1926,1183)[6:]
    keep=dates(2000,240)
    assert all(k in m and k in f for k in keep)
    return keep, [m[k] for k in keep], [f[k] for k in keep]

def variance(v):
    mu=avg(v)
    return sum((x-mu)**2 for x in v)/(len(v)-1)
def pct(v,p):
    a=sorted(v); q=Q(len(a)-1)*p; k=q.numerator//q.denominator
    return a[k]+(a[min(k+1,len(a)-1)]-a[k])*(q-k)
def summary(v):
    return {"mean":float(avg(v)),"sample_sd":math.sqrt(float(variance(v))),
            "negative_months":sum(x<0 for x in v),"min":float(min(v)),
            "max":float(max(v)),"q05":float(pct(v,Q(1,20)))}
def compare(got,want,checks):
    if isinstance(got,dict):
        assert set(got)==set(want)
        for k,v in got.items(): compare(v,want[k],checks)
    elif isinstance(got,(list,tuple)):
        assert len(got)==len(want)
        for a,b in zip(got,want): compare(a,b,checks)
    elif isinstance(got,float):
        gap=abs(got-want); assert gap<1e-10; checks.append(gap)
    else:
        assert got==want; checks.append(0)
def main():
    keys,mkt,fac=rows(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes())
    actual=json.loads(Path(sys.argv[3]).read_text())["science_result"]
    panel={"schema":"ebr05-market-state-panel-v1","source_sha256":dict(zip(("fama_french","feds2021"),PINS)),
           "months":[{"month":f"{k//100:04d}-{k%100:02d}","market_excess":float(m),"factor_returns":list(map(float,f))}
                     for k,m,f in zip(keys,mkt,fac)]}
    assert sha(json.dumps(panel,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii"))==actual["panel_sha256"]
    risk={i:variance(mkt[i-14:i-2]) for i in range(24,240)}
    tr=range(24,118); r=sorted(risk[i] for i in tr); med=(r[46]+r[47])/2
    groups=[[i for i in tr if (risk[i]>med)==b] for b in (False,True)]
    # Even-sized median classification is invariant under square root: only its
    # enclosing order-statistic gap matters for the actual training partition.
    # Evaluation cutoff uses the original mean of the two standard deviations.
    cutoff=(math.sqrt(float(r[46]))+math.sqrt(float(r[47])))/2
    mean3=lambda group:[avg([fac[i][j] for i in group]) for j in range(3)]
    low,high,overall=map(mean3,(*groups,tr))
    endpoint=lambda v: max(range(3),key=lambda j:(v[j],-j)) if max(v)>0 else 3
    a,b,c=map(endpoint,(low,high,overall))
    assert a!=b and min(map(len,groups))>=20
    checks=[]
    compare({"n":94,"low_n":len(groups[0]),"high_n":len(groups[1]),
             "low_means":list(map(float,low)),"high_means":list(map(float,high)),
             "overall_means":list(map(float,overall)),"low_endpoint":NAMES[a],
             "high_endpoint":NAMES[b],"overall_endpoint":NAMES[c]},actual["train"],checks)
    unit=lambda i:tuple(Q(j==i) for j in range(3))
    mix=lambda p:tuple((1-p)*x+p*y for x,y in zip(unit(a),unit(b)))
    prob=Q(len(groups[1]),94)
    plans={k:[] for k in actual["arms"]}
    hi=rhi=0
    for i in range(120,240):
        x=risk[i]; h=math.sqrt(float(x))>cutoff
        label=f"{keys[i]//100:04d}-{keys[i]%100:02d}"
        rh=int.from_bytes(hashlib.sha256(f"20261228051|{label}".encode()).digest()[:8],"big")*94<len(groups[1])*2**64
        hi+=h; rhi+=rh
        rank=Q(2*sum(y<x for y in r)+sum(y==x for y in r),188)
        weights={"HARD":unit(b if h else a),"SOFT_RANK":mix(rank),"STATIC_MIX":mix(prob),
                 "STATIC_BEST":unit(c),"EQUAL3":(Q(1,3),)*3,"RANDOM":unit(b if rh else a)}
        weights.update({n:unit(j) for j,n in enumerate(NAMES)})
        for k,w in weights.items(): plans[k].append(w)
    compare({"n":120,"high_n":hi,"low_n":120-hi,"random_high_n":rhi,"random_low_n":120-rhi},actual["evaluation"],checks)
    net={}
    for k,ws in plans.items():
        prior=unit(3); turnover=[]
        for w in ws:
            turnover.append(sum(abs(x-y) for x,y in zip(w,prior))); prior=w
        turnover[-1]+=sum(prior)
        gross=[sum(x*y for x,y in zip(w,f)) for w,f in zip(ws,fac[120:])]
        info={"l1_total":float(sum(turnover)),"target_changes_internal":sum(x!=y for x,y in zip(ws,ws[1:])),
              "mean_gross_exposure":float(avg([sum(w) for w in ws])),"zero_exposure_months":sum(sum(w)==0 for w in ws),
              "gross":summary(gross),"costs":{}}
        for cost in COSTS:
            fees=[x*Q(cost,100) for x in turnover]; v=[x-y for x,y in zip(gross,fees)]
            net[k,cost]=v
            info["costs"][str(cost)]={"total_cost_native":float(sum(fees)),"mean_cost_native":float(avg(fees)),"net":summary(v)}
        compare(info,actual["arms"][k],checks)
    diff={c:[a-b for a,b in zip(net["HARD",c],net["STATIC_MIX",c])] for c in COSTS}
    # Use block totals, independently rather than expand all sample rows.
    blocks={c:[sum(v[(s+i)%120] for i in range(12)) for s in range(120)] for c,v in diff.items()}
    rng=random.Random(2026122805); draws={c:[] for c in COSTS}
    for _ in range(2000):
        starts=[rng.randrange(120) for _ in range(10)]
        for c in COSTS: draws[c].append(sum(blocks[c][s] for s in starts)/120)
    contrasts={}
    for c,v in diff.items():
        contrasts[str(c)]={"mean":float(avg(v)),"negative_months":sum(x<0 for x in v),
                           "ci95":[float(pct(draws[c],Q(1,40))),float(pct(draws[c],Q(39,40)))]}
    compare(contrasts,actual["primary"]["all_costs"],checks)
    support=contrasts["25"]["mean"]>=.05 and contrasts["25"]["ci95"][0]>0 and contrasts["0"]["mean"]>0
    assert support==actual["primary"]["support"]
    print(json.dumps({"checks":len(checks),"max_abs_difference":max(checks),"support":support,
                      "raw_rows_public":0,"new_gets":0},sort_keys=True))
if __name__=="__main__":
    try: main()
    except Exception:
        print('{"status":"HOLD_LOCAL_AUDIT"}')
        sys.exit(2)
