"""FDIC retrospective funding exposure / quarterly deposit-stock contraction study.
Pure offline stdlib. No banking action, trading, credentials or real funds.
"""
import hashlib,json,os,stat,sys
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path
from urllib.parse import urlencode
DATES=("20220930","20221231","20230331")
OLD_FIELDS=("CERT","REPDTE","ASSET","DEPDOM","DEPUNINS","EQ")
LATER_FIELDS=("CERT","REPDTE","DEPDOM")
LIMIT=10000
CAP=2097152
HOST="https://api.fdic.gov/banks/financials"
def require(ok,code):
    if not ok:raise ValueError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def iso_date(date):return date[:4]+"-"+date[4:6]+"-"+date[6:]
def date_filter(date):return '(REPDTE:'+date+' OR REPDTE:"'+iso_date(date)+'")'
def query(date):
    require(date in DATES,"DATE_QUERY")
    fields=OLD_FIELDS if date==DATES[0] else LATER_FIELDS
    return HOST+"?"+urlencode({"filters":date_filter(date),"fields":",".join(fields),"sort_by":"CERT","sort_order":"ASC","limit":str(LIMIT),"offset":"0"})
def distinct(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
    return d
def int_money(v,negative=False):
    if v is None:return None
    require(type(v) in (int,Decimal),"NUMERIC_TYPE")
    z=Decimal(v);require(z.is_finite() and z==z.to_integral_value(),"NUMERIC_INTEGER")
    if not negative and z<0:return None
    return int(z)
def parse(raw,d):
    require(0<len(raw)<=CAP,"RESPONSE_SIZE")
    x=json.loads(raw,parse_float=Decimal,object_pairs_hook=distinct)
    require(type(x) is dict and type(x.get("meta")) is dict and type(x.get("data")) is list,"RESPONSE_SHAPE")
    m=x["meta"];rows=x["data"];count=m.get("total")
    require(type(count) is int and 0<count==len(rows)<LIMIT,"PAGINATION_OR_TOTAL")
    # Require echoed date query and field identity to match exactly, not current defaults.
    params=m.get("parameters")
    fields=OLD_FIELDS if d==DATES[0] else LATER_FIELDS
    if params is not None:
        require(type(params) is dict and ("filters" not in params or params["filters"]==date_filter(d)) and ("fields" not in params or params["fields"]==",".join(fields)),"SOURCE_QUERY_IDENTITY")
    out={}
    for wrap in rows:
        require(type(wrap) is dict,"ROW_WRAPPER")
        if "data" in wrap:
            require(type(wrap["data"]) is dict and set(wrap)<= {"data","score"},"ROW_WRAPPER");row=wrap["data"]
        else:row=wrap
        require(set(row)<=set(fields)|{"ID"} and {"CERT","REPDTE"}<=set(row),"ROW_FIELDS")
        c=row["CERT"];require(type(c) is int and c>0 and c not in out,"CERT_IDENTITY")
        require(row["REPDTE"] in (d,iso_date(d)),"REPORT_DATE")
        if "ID" in row:require(row["ID"] in (str(c)+"_"+d,str(c)+"_"+iso_date(d)),"COMPOSITE_ID")
        v={k:int_money(row.get(k),negative=k=="EQ") for k in fields if k not in ("CERT","REPDTE")}
        out[c]=v
    require(list(out)==sorted(out),"CERT_SORT")
    return out
def split_equal(ids,groups,key):
    xs=sorted(ids,key=lambda i:(key(i),i));n=len(xs)
    require(n>=groups,"STRATA_EMPTY")
    chunks=[xs[(i*n)//groups:((i+1)*n)//groups] for i in range(groups)]
    ties=sum(key(chunks[i][-1])==key(chunks[i+1][0]) for i in range(groups-1))
    return chunks,ties
def quantile(xs,p):
    # exact linear interpolation of rational values
    a=sorted(xs);h=F(len(a)-1)*p;i=h.numerator//h.denominator
    return a[i]+(h-i)*(a[min(i+1,len(a)-1)]-a[i])
def avg(x):
    require(bool(x),"EMPTY_MEAN");return sum(x,F(0))/len(x)
def initial_lock(q3):
    cohort={};counts={"initial_response":len(q3),"initial_asset_missing":0,"asset_below_scope":0,"initial_other_missing":0,"initial_deposit_nonpositive":0,"admitted":0}
    for c,r in q3.items():
        a=r["ASSET"];d=r["DEPDOM"];u=r["DEPUNINS"];e=r["EQ"]
        if a is None:counts["initial_asset_missing"]+=1;continue
        if a<1000000:counts["asset_below_scope"]+=1;continue
        if None in (d,u,e):counts["initial_other_missing"]+=1;continue
        if d<=0:counts["initial_deposit_nonpositive"]+=1;continue
        cohort[c]=(a,F(e,a),F(u,a),d);counts["admitted"]+=1
    require(sum(v for k,v in counts.items() if k!="initial_response")==len(q3),"INITIAL_PARTITION")
    require(len(cohort)>=100,"INITIAL_COVERAGE")
    size,size_ties=split_equal(list(cohort),3,lambda i:cohort[i][0])
    groups=[];capital_ties=0
    for j,ids in enumerate(size):
        caps,t=split_equal(ids,2,lambda i:cohort[i][1]);capital_ties+=t
        for k,g in enumerate(caps):
            ps=[cohort[i][2] for i in g]
            lo=quantile(ps,F(1,4));hi=quantile(ps,F(3,4))
            low=[i for i in g if cohort[i][2]<lo];high=[i for i in g if cohort[i][2]>hi]
            require(not set(low)&set(high),"TAIL_OVERLAP")
            groups.append({"size_rank":j+1,"capital_rank":k+1,"n_initial":len(g),"middle":len(g)-len(low)-len(high),"lower_boundary_ties":sum(p==lo for p in ps),"upper_boundary_ties":sum(p==hi for p in ps),"low":sorted(low),"high":sorted(high)})
    require(sum(g["n_initial"] for g in groups)==len(cohort),"STRATA_PARTITION")
    return cohort,groups,counts,size_ties,capital_ties
def sym(d0,d1):
    require(d0>0 and d1>0,"POSITIVE_DEPOSIT")
    return F(d0-d1,d0+d1)
def score_group(ids,cohort,q4,q1):
    n=len(ids);missing={"q4_absent":0,"q1_absent":0,"q4_invalid_deposit":0,"q1_invalid_deposit":0,"any_missing":0}
    outcomes=[]
    for i in ids:
        a=cohort[i][3];r4=q4.get(i);r1=q1.get(i)
        b=None if r4 is None else r4["DEPDOM"];c=None if r1 is None else r1["DEPDOM"]
        missing["q4_absent"]+=r4 is None;missing["q1_absent"]+=r1 is None
        missing["q4_invalid_deposit"]+=r4 is not None and (b is None or b<=0)
        missing["q1_invalid_deposit"]+=r1 is not None and (c is None or c<=0)
        if b is None or c is None or b<=0 or c<=0:missing["any_missing"]+=1;continue
        ordinary=int(b<a);stress=int(c<b)
        outcomes.append((ordinary,stress,stress-ordinary,sym(a,b),sym(b,c),F(b-a,a),F(c-b,b)))
    k=len(outcomes);m=n-k
    require(m==missing["any_missing"],"MISSING_PARTITION")
    ys=[x[2] for x in outcomes];ss=[x[4]-x[3] for x in outcomes]
    return {"n_initial":n,"n_complete":k,"missing":missing,"coverage":F(k,n) if n else None,
            "ordinary_decline_rate":avg([x[0] for x in outcomes]) if k else None,
            "stress_decline_rate":avg([x[1] for x in outcomes]) if k else None,
            "decline_rate_change":avg(ys) if k else None,
            "decline_rate_change_missing_bound":[F(sum(ys)-m,n),F(sum(ys)+m,n)] if n else None,
            "symmetric_ordinary_mean":avg([x[3] for x in outcomes]) if k else None,
            "symmetric_stress_mean":avg([x[4] for x in outcomes]) if k else None,
            "symmetric_change_mean":avg(ss) if k else None,
            "symmetric_change_missing_bound":[(sum(ss,F(0))-2*m)/n,(sum(ss,F(0))+2*m)/n] if n else None,
            "ordinary_stock_growth_median":quantile([x[5] for x in outcomes],F(1,2)) if k else None,
            "stress_stock_growth_median":quantile([x[6] for x in outcomes],F(1,2)) if k else None}
def eligible(g):
    return (g["n_complete"]>=5 and g["coverage"] is not None and g["coverage"]>=F(4,5))
def compute_locked(cohort,groups,counts,size_ties,capital_ties,q4,q1):
    result=[];bad=[];n=len(cohort)
    for g in groups:
        item={k:v for k,v in g.items() if k not in ("high","low")}
        item["weight"]=F(g["n_initial"],n)
        l=score_group(g["low"],cohort,q4,q1);h=score_group(g["high"],cohort,q4,q1)
        item["low"]=l;item["high"]=h
        if eligible(l) and eligible(h):
            item["contrast"]=h["decline_rate_change"]-l["decline_rate_change"]
            item["missing_bound"]=[h["decline_rate_change_missing_bound"][0]-l["decline_rate_change_missing_bound"][1],h["decline_rate_change_missing_bound"][1]-l["decline_rate_change_missing_bound"][0]]
            item["symmetric_contrast"]=h["symmetric_change_mean"]-l["symmetric_change_mean"]
            item["symmetric_missing_bound"]=[h["symmetric_change_missing_bound"][0]-l["symmetric_change_missing_bound"][1],h["symmetric_change_missing_bound"][1]-l["symmetric_change_missing_bound"][0]]
        else:
            bad.append([g["size_rank"],g["capital_rank"]])
            item["contrast"]=None;item["missing_bound"]=None;item["symmetric_contrast"]=None;item["symmetric_missing_bound"]=None
        result.append(item)
    require(sum(g["weight"] for g in result)==1,"WEIGHT")
    out={"scope":"Historical quarterly domestic deposit-stock contraction occurrence, not bank runs/causality/financial returns","source":"Federal Deposit Insurance Corporation (FDIC), Research Information System (RIS) BankFind financials; DF-FR derived aggregate","cohort":counts,"layer_count":len(groups),"boundary_ties":{"asset_rank":size_ties,"capital_rank":capital_ties},"strata":result,"invalid_strata":bad,"primary":None,"status":"HOLD_TAIL_COVERAGE" if bad else None,"first_historical_availability":"UNKNOWN","source_revisions":"UNKNOWN","no_real_orders":True,"no_ESA":True,"raw_rows_public":0}
    if not bad:
        wy=lambda key:sum((g["weight"]*g[key] for g in result),F(0))
        bound=lambda key:[sum((g["weight"]*g[key][j] for g in result),F(0)) for j in (0,1)]
        effect=wy("contrast");positive=sum(g["contrast"]>0 for g in result);mb=bound("missing_bound")
        material=effect>=F(1,10) and positive>=4
        out["primary"]={"unit":"fraction of banks; multiply by 100 for percentage points, not percentage loss of balances","point":effect,"positive_strata":positive,"material_threshold":F(1,10),"material_descriptive":material,"missing_bound":mb,"missing_robust_direction":mb[0]>0,"symmetric_contrast_diagnostic":wy("symmetric_contrast"),"symmetric_missing_bound_diagnostic":bound("symmetric_missing_bound")}
        out["status"]="MATERIAL_DESCRIPTIVE_AND_MISSING_ROBUST" if material and mb[0]>0 else "MATERIAL_DESCRIPTIVE_MISSING_SENSITIVE" if material else "NOT_SUPPORTED_MATERIAL_DESCRIPTIVE"
    return out
def public(x):
    if isinstance(x,F):return float(x)
    if isinstance(x,list):return [public(v) for v in x]
    if isinstance(x,dict):return {k:public(v) for k,v in x.items()}
    return x
def private_dir(p):
    require(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700 and not any(p.iterdir()),"PRIVATE_EMPTY_REQUIRED")
def writeonce(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    require(p.read_bytes()==b,"PRIVATE_READBACK")
def pin_read(p,h):
    require(len(h)==64 and all(c in "0123456789abcdef" for c in h),"HASH_SPEC")
    require(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_INPUT")
    b=p.read_bytes();require(sha(b)==h and len(b)<=CAP,"SOURCE_PIN")
    return b
def run(paths,hashes,out):
    private_dir(out)
    result=None
    try:
        q3=parse(pin_read(paths[0],hashes[0]),DATES[0])
        cohort,groups,counts,st,ct=initial_lock(q3)
        # Private identity lock is committed before parsing either subsequent report.
        lock={"source_q3_sha256":hashes[0],"groups":groups,"counts":counts,"size_ties":st,"capital_ties":ct}
        lockbytes=encode(lock);writeonce(out/"initial-cohort-lock.private.json",lockbytes)
        q4=parse(pin_read(paths[1],hashes[1]),DATES[1]);q1=parse(pin_read(paths[2],hashes[2]),DATES[2])
        require((out/"initial-cohort-lock.private.json").read_bytes()==lockbytes,"INITIAL_LOCK")
        result=public(compute_locked(cohort,groups,counts,st,ct,q4,q1))
        result["source_counts"]={DATES[0]:len(q3),DATES[1]:len(q4),DATES[2]:len(q1)}
        result["source_sha256"]=dict(zip(DATES,hashes))
        result["initial_lock_sha256"]=sha(lockbytes)
    except Exception as e:
        result={"status":"HOLD_ANALYSIS_NO_RETRY","error_type":type(e).__name__,"reason":str(e) if isinstance(e,ValueError) and str(e).isupper() else "VALIDATION_FAILURE","raw_rows_public":0}
    writeonce(out/"aggregate.json",encode(result));print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 2 if result["status"].startswith("HOLD") else 0
def controls():
    dates=DATES;d=dates[0];f=OLD_FIELDS
    row={"CERT":1,"REPDTE":d,"ID":"1_"+d,"ASSET":1000000,"DEPDOM":100,"DEPUNINS":None,"EQ":-1}
    def payload(rows,total=None):
        return encode({"meta":{"total":len(rows) if total is None else total,"parameters":{"fields":",".join(f),"filters":date_filter(d)}},"data":[{"data":r,"score":0} for r in rows]})
    assert parse(payload([row]),d)[1]=={"ASSET":1000000,"DEPDOM":100,"DEPUNINS":None,"EQ":-1}
    direct=encode({"meta":{"total":1},"data":[dict(row,REPDTE=iso_date(d),ID="1_"+iso_date(d))]})
    assert parse(direct,d)==parse(payload([row]),d)
    for rows,total in [([row,row],None),([dict(row,REPDTE=dates[1])],None),([row],2)]:
        try:parse(payload(rows,total),d)
        except ValueError:pass
        else:raise AssertionError("SOURCE_REFUSAL")
    chunks,t=split_equal([3,2,1,4,5,6],3,lambda i:1);assert chunks==[[1,2],[3,4],[5,6]] and t==2
    assert quantile([F(1),F(2),F(3),F(4)],F(1,4))==F(7,4)
    a={i:{"ASSET":1000000+i,"DEPDOM":100,"DEPUNINS":i*1000,"EQ":100000+i} for i in range(1,247)}
    c,g,ct,st,et=initial_lock(a);assert len(g)==6 and sum(x["n_initial"] for x in g)==246 and all(len(x["high"])>=10 and len(x["low"])>=10 for x in g)
    high={i for x in g for i in x["high"]};b={i:{"DEPDOM":100} for i in a};q={i:{"DEPDOM":99 if i in high else 101} for i in a}
    r=compute_locked(c,g,ct,st,et,b,q);assert r["primary"]["point"]==1 and r["status"]=="MATERIAL_DESCRIPTIVE_AND_MISSING_ROBUST"
    assert sym(100,300)==F(-1,2) and sym(300,100)==F(1,2)
    # Missing outcome bound is on binary occurrence, not ordinary balance growth.
    t=score_group([1,2],c,{1:{"DEPDOM":100}}, {1:{"DEPDOM":99}})
    assert t["decline_rate_change"]==1 and t["decline_rate_change_missing_bound"]==[0,1] and t["missing"]["any_missing"]==1
    assert all(0<=len(query(d))<1000 and "limit=10000" in query(d) for d in dates)
    return {"status":"PASS_ARTIFICIAL_CONTROLS","checks":12,"network_requests":0}
if __name__=="__main__":
    if sys.argv[1:]==["--controls"]:print(json.dumps(controls(),sort_keys=True))
    elif sys.argv[1:]==["--print-fixed-queries"]:print(json.dumps(dict((d,query(d)) for d in DATES),sort_keys=True))
    elif len(sys.argv)==9 and sys.argv[1]=="--execute-approved-offline":sys.exit(run([Path(x) for x in sys.argv[2:5]],sys.argv[5:8],Path(sys.argv[8])))
    else:sys.exit("USAGE")
