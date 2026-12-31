"""PFR01 synthetic distribution->reference policy, no interfaces to markets or accounts."""
from pathlib import Path
import sys, json, gzip, hashlib, random, math, statistics, os, copy
import _faber
ROOT=Path(__file__).resolve().parent
PLAN_SHA="f84aad8fd51502821f416b432e39dedbf88792cbf578fe5b7b63604c5de718b9"
FABER_SHA="77a0ca5cb7907df779dc5b89fef6d849c7af969ddb0171d44a89da98b8cf72f6"
CASH=[0.,1.]
LONG=[1.,0.]
def need(x,msg):
    if not x: raise ValueError(msg)
def dig(b): return hashlib.sha256(b).hexdigest()
def h(p): return dig(Path(p).read_bytes())
def pack(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def write(name,v,compressed=False):
    b=pack(v)
    with (ROOT/name).open("xb") as out:
        if compressed:
            with gzip.GzipFile(filename="",fileobj=out,mode="wb",mtime=0) as g:g.write(b)
        else:out.write(b+b"\n")
        out.flush();os.fsync(out.fileno())
    return h(ROOT/name)
def read(name,compressed=False):
    b=(ROOT/name).read_bytes()
    return json.loads(gzip.decompress(b) if compressed else b)
def plan():
    need(h(ROOT/"plan.json")==PLAN_SHA and h(ROOT/"_faber.py")==FABER_SHA,"PLAN_OR_KERNEL_PIN")
    p=read("plan.json");need(p["scope"]=="RESEARCH_ONLY_SYNTHETIC_NO_ESA","SCOPE")
    need(p["contexts"]==["A","B","C"] and p["support_bp"]==[-30,-5,5,30],"CONTRACT")
    return p
def pin_identity(p):
    return {"plan_sha":PLAN_SHA,"source_sha":h(__file__),"kernel_sha":FABER_SHA}
def context_sequence(seed,n):
    rng=random.Random(seed);return [rng.randrange(3) for _ in range(n)]
def outcomes(seed, xs, law):
    rng=random.Random(seed+97)
    return [rng.choices(range(4),weights=law[x],k=1)[0] for x in xs]
def tick(j):return {"index":j,"feature_available":4*j,"decision":4*j+1,"label_available":4*j+2}
def check_row(row,cut=None):
    j=row["index"];need(type(j)is int and j>=0,"INDEX")
    need(all(type(row[x]) is int for x in ("feature_available","decision","label_available")),"CLOCK_TYPE")
    need(row["feature_available"]<row["decision"]<row["label_available"]==4*j+2 and row["feature_available"]==4*j and row["decision"]==4*j+1,"CLOCK")
    need(type(row["context"])is int and 0<=row["context"]<3,"CONTEXT")
    if cut is not None:
        need(row["label_available"]<cut,"LABEL_NOT_MATURE")
        need(type(row["outcome"]) is int and 0<=row["outcome"]<4,"OUTCOME")
def fit(rows,cut,alpha):
    counts=[[0]*4 for _ in range(3)]
    need(type(cut)is int and cut>0 and alpha==1,"FIT_CONTRACT")
    last=-1
    for r in rows:
        check_row(r,cut);need(r["index"]>last,"DUPLICATE_OR_OUT_OF_ORDER"); last=r["index"]
        counts[r["context"]][r["outcome"]]+=1
    need(sum(sum(x) for x in counts)==len(rows),"COUNT_ID")
    totals=[sum(c[k] for c in counts) for k in range(4)]
    def sm(c):return [(x+alpha)/(sum(c)+len(c)*alpha) for x in c]
    return {"counts":counts,"conditional":[sm(c) for c in counts],"unconditional":sm(totals),"cut":cut,"dev_n":len(rows)}
def probs(m,ctx):
    need(type(ctx)is int and 0<=ctx<3,"CONTEXT")
    d=m["conditional"][ctx];u=m["unconditional"];p=sum(d[2:])
    # Shared P(up), but market-independent severity by sign for baseline.
    s=[(1-p)*u[k]/sum(u[:2]) if k<2 else p*u[k]/sum(u[2:]) for k in range(4)]
    need(abs(sum(s)-1)<1e-12 and abs(sum(s[2:])-p)<1e-12,"SIGN_PARITY")
    return {"conditional_distribution":d,"conditional_sign_global_severity":s,"unconditional":u}
def wealth_net(action,r,c):
    w=LONG if action else CASH
    first,t1,drift=_faber.step(w,CASH,[r,0.],c,first=False)
    last,t2,end=_faber.step(CASH,drift,[0.,0.],c,first=False)
    net=(1+first)*(1+last)-1
    analytic=((1-2*c)**2*(1+r)-1) if action else 0.
    need(abs(net-analytic)<1e-12 and end==CASH,"KERNEL_MISMATCH")
    return net,t1+t2
def expected(p,support,c):
    # expectation of net long vs cash across all support, not marginal sign.
    return sum(q*wealth_net(1,x/10000,c)[0] for q,x in zip(p,support))
def forecast(m,r,c,support):
    check_row(r);need(r["decision"]>m["cut"],"FIT_CLOCK")
    # refuse any supplied future outcome during forecast.
    need("outcome" not in r,"FUTURE_OUTCOME")
    ps=probs(m,r["context"])
    e={k:expected(v,support,c) for k,v in ps.items()}
    actions={k:int(v>0.) for k,v in e.items()}
    actions.update(fixed_long=1,cash=0)
    return {"feature":r,"probabilities":ps,"expected_net":e,"actions":actions}
def check_keys(p,rows,seed_base=None):
    expected=[(s["id"],j) for s in p["scenes"] for j in range(p["paths"])]
    need(type(rows)is list and len(rows)==len(expected),"PLAN_TUPLE_COUNT")
    actual=[]
    for x in rows:
        need(type(x)is dict and type(x.get("scene"))is str and type(x.get("path"))is int,"PLAN_TUPLE_TYPE")
        actual.append((x["scene"],x["path"]))
        if seed_base is not None:
            need(type(x.get("seed"))is int and x["seed"]==seed_base+x["path"],"PLAN_SEED")
    need(actual==expected,"PLAN_TUPLES")
def fit_cli(p):
    models=[];raw=[]; n=p["dev_n"]; cut=4*n
    for scene in p["scenes"]:
        for path in range(p["paths"]):
            seed=p["dev_seed_base"]+path
            xs=context_sequence(seed,n);ys=outcomes(seed,xs,scene["distribution"])
            rows=[{**tick(j),"context":x,"outcome":y} for j,(x,y) in enumerate(zip(xs,ys))]
            md=fit(rows,cut,p["dirichlet_alpha"])
            models.append({"scene":scene["id"],"path":path,"model":md})
            raw.append({"scene":scene["id"],"path":path,"seed":seed,"rows":rows})
    raw_sha=write("dev-raw.json.gz",raw,True)
    return write("models.json",{"identity":pin_identity(p),"dev_raw_sha":raw_sha,"models":models})
def lock_cli(p):
    md=read("models.json");need(md["identity"]==pin_identity(p) and md["dev_raw_sha"]==h(ROOT/"dev-raw.json.gz"),"MODEL_ID")
    check_keys(p,md["models"])
    models={(x["scene"],x["path"]):x["model"] for x in md["models"]}
    allf=[];n=p["validation_n"]
    for scene in p["scenes"]:
        c=scene["fee_per_l1_bp"]/10000.
        for path in range(p["paths"]):
            seed=p["validation_seed_base"]+path
            xs=context_sequence(seed,n) # no label RNG / outcome called here
            model=models[(scene["id"],path)]
            rows=[forecast(model,{**tick(j+p["dev_n"]),"context":x},c,p["support_bp"]) for j,x in enumerate(xs)]
            allf.append({"scene":scene["id"],"path":path,"seed":seed,"model_hash":dig(pack(model)),"rows":rows})
    return write("forecast-lock.json.gz",{"identity":pin_identity(p),"model_sha":h(ROOT/"models.json"),"paths":allf},True)
def score_probability(p,y):
    need(len(p)==4 and all(0<v<1 for v in p) and abs(sum(p)-1)<1e-12,"BAD_PROBABILITY")
    u=sum(p[2:]);up=int(y>=2)
    return {"logloss":-math.log(p[y]),"brier":sum((v-int(k==y))**2 for k,v in enumerate(p)),
            "sign_logloss":-math.log(u if up else 1-u),"sign_brier":(u-up)**2}
def mean(x):return statistics.fmean(x)
def score_path(p,scene,locked,model):
    need(locked["scene"]==scene["id"] and type(locked["path"])is int and 0<=locked["path"]<p["paths"] and type(locked["seed"])is int and locked["seed"]==p["validation_seed_base"]+locked["path"],"PLAN_SEED")
    c=scene["fee_per_l1_bp"]/10000.;support=p["support_bp"]; rows=locked["rows"]
    need(locked["model_hash"]==dig(pack(model)),"MODEL_LOCK")
    xs=[v["feature"]["context"] for v in rows]
    need(xs==context_sequence(locked["seed"],p["validation_n"]),"CONTEXT_SEQUENCE")
    ys=outcomes(locked["seed"],xs,scene["distribution"])
    metrics={k:{"net":[],"turn":[],"active":[],"scores":[],"cal_bins":[[] for _ in range(5)],"wealth":1.,"peak":1.,"drawdown":0.} for k in p["arms"]}
    raw=[]
    for jj,(f,y) in enumerate(zip(rows,ys)):
        r=f["feature"];need(r["index"]==jj+p["dev_n"],"NON_OVERLAP")
        need(forecast(model,r,c,support)==f,"LOCKED_FORECAST_OR_ACTION_CHANGED")
        r_bp=support[y];actual={}
        for k,a in f["actions"].items():
            m=metrics[k];n,t=wealth_net(a,r_bp/10000.,c)
            m["net"].append(n);m["turn"].append(t);m["active"].append(a)
            m["wealth"]*=1+n;m["peak"]=max(m["peak"],m["wealth"]);m["drawdown"]=max(m["drawdown"],1-m["wealth"]/m["peak"])
            actual[k]={"net_bp":n*10000,"turnover_l1":t}
            if k in f["probabilities"]:
                pr=f["probabilities"][k];s=score_probability(pr,y);m["scores"].append(s)
                pu=sum(pr[2:]);m["cal_bins"][min(4,int(pu*5))].append((pu,int(y>=2)))
        raw.append({"index":r["index"],"label_available":r["label_available"],"outcome":y,"return_bp":r_bp,"settled":actual})
    report={}
    for k,m in metrics.items():
        report[k]={"mean_net_bp":mean(m["net"])*10000,"active":mean(m["active"]),"turnover_l1":mean(m["turn"]),"terminal_wealth":m["wealth"],"max_drawdown":m["drawdown"]}
        if m["scores"]:
            report[k].update({s:mean([u[s] for u in m["scores"]]) for s in m["scores"][0]})
            report[k]["sign_calibration_bins"]=[{"n":len(b),"p":mean([v[0] for v in b]),"rate":mean([v[1] for v in b])} if b else {"n":0,"p":None,"rate":None} for b in m["cal_bins"]]
    return report,raw
def score_cli(p,expected_lock_sha):
    need(type(expected_lock_sha)is str and len(expected_lock_sha)==64 and all(c in "0123456789abcdef" for c in expected_lock_sha),"EXPECTED_LOCK_PIN_REQUIRED")
    lock_bytes=(ROOT/"forecast-lock.json.gz").read_bytes()
    need(dig(lock_bytes)==expected_lock_sha,"EXTERNAL_LOCK_MISMATCH")
    locked=json.loads(gzip.decompress(lock_bytes))
    model_bytes=(ROOT/"models.json").read_bytes();md=json.loads(model_bytes)
    check_keys(p,md["models"])
    check_keys(p,locked["paths"],p["validation_seed_base"])
    need(locked["identity"]==md["identity"]==pin_identity(p) and locked["model_sha"]==dig(model_bytes),"FORECAST_LOCK")
    need(md["dev_raw_sha"]==h(ROOT/"dev-raw.json.gz"),"DEV_LOCK")
    models={(x["scene"],x["path"]):x["model"] for x in md["models"]}
    scenes={x["id"]:x for x in p["scenes"]};allr=[];raw=[]
    for x in locked["paths"]:
        k=(x["scene"],x["path"])
        result,rows=score_path(p,scenes[x["scene"]],x,models[k])
        allr.append({"scene":x["scene"],"path":x["path"],"result":result})
        raw.append({"scene":x["scene"],"path":x["path"],"rows":rows})
    raw_sha=write("settlement-raw.json.gz",raw,True)
    agg={}
    for scene in p["scenes"]:
        sid=scene["id"]; rs=[x["result"] for x in allr if x["scene"]==sid]
        need(len(rs)==p["paths"],"PATH_COUNT")
        agg[sid]={}
        for a in p["arms"]:
            ag={k:mean([x[a][k] for x in rs]) for k,v in rs[0][a].items() if type(v) in (int,float)}
            ag["mean_path_net_mcse"]=statistics.stdev([x[a]["mean_net_bp"] for x in rs])/math.sqrt(len(rs))
            agg[sid][a]=ag
        agg[sid]["paired_conditional_minus_sign"]={}
        for k in ("mean_net_bp","sign_brier","sign_logloss","brier","logloss"):
            d=[x["conditional_distribution"][k]-x["conditional_sign_global_severity"][k] for x in rs]
            agg[sid]["paired_conditional_minus_sign"][k]={"mean":mean(d),"mcse":statistics.stdev(d)/math.sqrt(len(d))}
        agg[sid]["oracle_expected_net_by_context"]=[expected(q,p["support_bp"],scene["fee_per_l1_bp"]/10000.)*10000 for q in scene["distribution"]]
    return write("results.json",{"identity":pin_identity(p),"forecast_sha":expected_lock_sha,"prospective_inference":"UNKNOWN","lock_pin_status":"CALLER_SUPPLIED_MATCH_NOT_AUTHORITY","settlement_sha":raw_sha,"path_results":allr,"aggregate":agg,"n_unique_per_scene":p["paths"]*p["validation_n"],"paired_scenarios":"shared context and random seeds across scenes; not independent scenario replication","scope":"SYNTHETIC_ONLY_NO_ESA_NOT_PROSPECTIVE_MARKET"})
def main():
    p=plan();need(len(sys.argv) in (2,3),"CLI")
    command=sys.argv[1]
    if command=="fit" and len(sys.argv)==2:print("model",fit_cli(p))
    elif command=="lock" and len(sys.argv)==2:print("lock",lock_cli(p))
    elif command=="score" and len(sys.argv)==3:print("score",score_cli(p,sys.argv[2]))
    else:raise ValueError("CLI")
if __name__=="__main__":main()
