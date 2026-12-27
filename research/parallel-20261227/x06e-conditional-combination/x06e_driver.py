"""X06e one-shot exploratory conditional combination, only prior-pinned private references."""
import argparse,datetime as dt,hashlib,importlib,itertools,json,math,os,stat,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROTOCOL_SHA="83f3b950e2fa25f7d6f253b06c503e5272db15033da5b5ccb2f836297ad90f93"
OLD="534b3bdc89deb9a6ccc85c48484fbd9008fa4f38e480887cb288bc15bc524975"
TYPED="a9e68e20c1cbefdd543413001b393860442b72b336ced94b684dd0579669fd25"
READER="e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"
LEDGER="fe8229bed795a3c652245df41c477178ace1bcae0a2528dbcccfa847525208a0"
SOURCE={"BTC":"06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3","ETH":"46b18f3df967405374b1f6ee8a3d11ee1b7a5b176ac9fb4342caf6bf8648f2cc"}
ARMS=("STATIC","MATCHED","SWAPPED","RANDOM"); OLD_ARMS=("UNIFORM","KNOWLEDGE","FEATURE_PERMUTED")
ASSETS=("BTC","ETH"); COSTS=(.0005,.001,.0025); DAY=dt.timedelta(days=1)
CASH="CASH"; DEV=range(2018,2023); COMP=range(2023,2026)
class Hold(Exception):pass
def need(ok,reason):
    if not ok: raise Hold(reason)
def sh(b): return hashlib.sha256(b).hexdigest()
def canonical(o): return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def pin(p,digest,private=False):
    need(p.is_file() and not p.is_symlink(),"FILE_REQUIRED")
    if private: need(stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_MODE")
    b=p.read_bytes();need(sh(b)==digest,"PIN_MISMATCH");return b
def write(p,o):
    b=json.dumps(o,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n"
    with p.open("xb") as f: f.write(b);f.flush();os.fsync(f.fileno())
    return {"sha256":sh(b),"bytes":len(b)}
def dates(year):
    d=dt.date(year,1,1);return [d+i*DAY for i in range((dt.date(year+1,1,1)-d).days)]
def stateval(ret,t): return math.fsum(abs(ret[t-i*DAY]) for i in range(2,22))/20
def statecal(ret):
    d=[t for t in dates(2017) if t>=dt.date(2017,1,23)]
    v=[stateval(ret,t) for t in d];need(len(v)==343 and all(math.isfinite(z) for z in v),"STATE_CAL")
    m=statistics.median(v);return m,sum(z>=m for z in v),len(v)
def random_state(t,k,n):
    block=(t-dt.date(t.year,1,1)).days//20
    v=int(sh(f"X06E-RANDOM-20261227|{t.year}|{block}".encode()),16)
    return v*n < k*(1<<256)
def pairs(ids):
    ids=sorted(ids);need(len(ids)==len(set(ids)),"DUP_ID")
    items=sorted((sh(("X06E-PAIR-20261227|"+a+"|"+b).encode()),a,b) for a,b in itertools.combinations(ids,2))
    need(len(items)>=64,"PAIR_SPACE")
    return [(u,v) for _,a,b in items[:64] for u,v in ((a,b),(b,a))]
def cohort(x,old):
    ledger=old["attempt_ledger"];need(set(ledger)==set(OLD_ARMS),"OLD_ARMS")
    c={CASH:None};origins={CASH:[]};counts={}
    for arm,n in zip(OLD_ARMS,(22,34,36)):
        rs=ledger[arm];need(len(rs)==64 and [r["attempt"] for r in rs]==list(range(64)),"OLD_COUNT")
        keep=[r for r in rs if r["status"]=="UNIQUE_SCREENED"]
        need(len(keep)==n and all(r["disposition"]=="WORST_NONPOSITIVE" for r in keep),"OLD_SCOPE")
        counts[arm]=n
        for r in keep:
            a=r["ast"];cid=x.digest(a);need(cid==r["ast_id"] and x.validate(a)==r["nodes"],"AST_PIN")
            if cid in c: need(c[cid]==a,"AST_CONFLICT")
            c[cid]=a
    for arm in OLD_ARMS:
        for r in ledger[arm]:
            cid=r["ast_id"];need(x.digest(r["ast"])==cid,"OLD_ID")
            if cid in c: origins.setdefault(cid,[]).append({"arm":arm,"attempt":r["attempt"],"status":r["status"]})
    return c,origins,counts
def panel(np,old,returns,scales,cal,years):
    out={}
    for a in ASSETS:
        pp=old.panel(np,returns[a],scales[a],years);m,k,n=cal[a]
        for yr,(f,y) in pp.items():
            ds=dates(yr);s=np.asarray([stateval(returns[a],t)>=m for t in ds],dtype=bool)
            rnd=np.asarray([random_state(t,k,n) for t in ds],dtype=bool)
            out[a,yr]=(f,y,s,rnd)
    return out
def exposure_cache(np,x,c,p):
    out={}
    for key,(f,y,s,rnd) in p.items():
        out[key]={}
        for cid,ast in c.items():
            z=np.zeros(len(y),dtype=np.int64) if cid==CASH else x.interpret(ast,f).astype(np.int64)
            need(z.shape==y.shape and np.isin(z,(0,1)).all(),"TYPED_EXPOSURE")
            out[key][cid]=z
    return out
def rule(np,arm,a,b,s,rnd):
    if arm=="STATIC":return a+b
    if arm=="MATCHED":return 2*np.where(s,a,b)
    if arm=="SWAPPED":return 2*np.where(s,b,a)
    if arm=="RANDOM":return 2*np.where(rnd,a,b)
    raise Hold("ARM")
def score(np,h,y,s,cost):
    h=np.asarray(h,dtype=np.int64);need(h.shape==y.shape==s.shape and len(h)>0 and np.isin(h,(0,1,2)).all(),"HALF_EXPOSURE")
    t=np.abs(np.diff(np.r_[0,h,0]));gross=.5*h*y
    costs=.5*cost*t[:-1].astype(float);costs[-1]+=.5*cost*t[-1]
    net=gross-costs;cum=np.r_[0.,np.cumsum(net)];peak=np.maximum.accumulate(cum)
    out={"gross":float(gross.sum()),"net":float(net.sum()),"cost":float(costs.sum()),"turnover_half_units":int(t.sum()),"exposure":float(h.mean()/2),"dd":float(-np.expm1(np.min(cum-peak))),"min_day":float(net.min()),"days":len(h)}
    out["state"]={}
    for label,mask in (("HIGH",s),("LOW",~s)):
        n=int(mask.sum())
        out["state"][label]={"days":n,"gross":float(gross[mask].sum()) if n else None,"cost":float(costs[mask].sum()) if n else None,"net":float(net[mask].sum()) if n else None}
    need(abs(out["gross"]-out["cost"]-out["net"])<=1e-12,"COST_IDENTITY")
    return out
def evalpolicy(np,arm,pair,p,cache):
    a,b=pair;ys=[]
    for (asset,yr),(f,y,s,rnd) in p.items():
        h=rule(np,arm,cache[asset,yr][a],cache[asset,yr][b],s,rnd)
        ys.append({"asset":asset,"year":yr,"costs":{str(c):score(np,h,y,s,c) for c in COSTS}})
    summaries={}
    for c in COSTS:
        rows=[r["costs"][str(c)] for r in ys];net=[r["net"] for r in rows]
        summaries[str(c)]={"mean_net":math.fsum(net)/len(net),"worst_net":min(net),"max_dd":max(r["dd"] for r in rows),"total_cost":math.fsum(r["cost"] for r in rows),"total_turnover_half_units":sum(r["turnover_half_units"] for r in rows),"mean_exposure":math.fsum(r["exposure"] for r in rows)/len(rows)}
    return {"pair":list(pair),"years":ys,"summary":summaries}
def criterion(r):
    s=r["summary"]["0.0025"]
    return "RISK_FAIL" if s["max_dd"]>.50 else ("NONPOSITIVE" if s["mean_net"]<=0 else "ELIGIBLE")
def choose(rows):
    ok=[r for r in rows if criterion(r)=="ELIGIBLE"]
    if not ok:return (CASH,CASH)
    def k(r):
        s=r["summary"]["0.0025"];return (-s["mean_net"],s["max_dd"],s["total_turnover_half_units"],tuple(r["pair"]))
    return tuple(min(ok,key=k)["pair"])
def coverage(p):
    return {a:{"HIGH":sum(int(s.sum()) for (aa,yr),(_,_,s,_) in p.items() if aa==a),"LOW":sum(int((~s).sum()) for (aa,yr),(_,_,s,_) in p.items() if aa==a)} for a in ASSETS}
def cover_ok(c):
    return all(min(d.values())>=100 and min(d.values())*10>=sum(d.values()) for d in c.values())
def controls(np):
    y=np.array([.03,-.01,.02]);s=np.array([True,False,True]);r=np.array([False,True,True])
    z=np.array([0,1,1]);w=np.array([1,1,0]);h=rule(np,"STATIC",z,w,s,r);need(h.tolist()==[1,2,1],"STATIC")
    need(rule(np,"MATCHED",z,w,s,r).tolist()==[0,2,2],"MATCHED")
    need(np.array_equal(rule(np,"SWAPPED",z,w,s,r),rule(np,"MATCHED",w,z,s,r)),"SWAP")
    need(rule(np,"RANDOM",z,w,s,r).tolist()==[2,2,2],"RANDOM")
    m=score(np,h,y,s,.0025);need(m["turnover_half_units"]==4 and abs(m["net"]-(.5*.03-.01+.5*.02-.005))<1e-12,"FRACTION_COST")
    need(abs(sum(v["net"] for v in m["state"].values())-m["net"])<1e-12,"PARTITION")
    need(score(np,np.zeros(3,dtype=int),y,s,.0025)["net"]==0,"CASH")
    need(abs(score(np,np.full(3,2),y,s,.0025)["net"]-(sum(y)-.005))<1e-12,"HOLD")
    day=dt.date(2000,2,1);ret={day-i*DAY:float(i) for i in range(22)};v=stateval(ret,day)
    ret[day]=1e6;ret[day-DAY]=-1e6;need(stateval(ret,day)==v,"LAG")
    need(random_state(day,1,2)==random_state(day,1,2),"RANDOM_FIXED")
    ps=pairs([f"id{i}" for i in range(13)]);need(len(ps)==128 and len(set(ps))==128 and all(ps[i]==ps[i+1][::-1] for i in range(0,128,2)),"PAIR_BUDGET")
    return {"status":"PASS_SCOPED_NO_MARKET_TOY","half_turnover":4,"scalar_cost":True,"cash_hold":True,"state_partition":True,"causal_prefix":True,"fixed_random":True,"swap_identity":True,"pair_slots":128,"historical_input_read":False}
def dependencies():
    pin(ROOT/"preregistered-protocol.json",PROTOCOL_SHA);pin(ROOT/"x06d_driver.py",OLD);pin(ROOT/"x06a.py",TYPED);pin(ROOT/"x07a.py",READER)
    sys.path.insert(0,str(ROOT))
    import numpy as np
    need(np.__version__=="2.3.5","NUMPY_VERSION")
    old=importlib.import_module("x06d_driver");x=importlib.import_module("x06a")
    need(Path(old.__file__).resolve()==ROOT/"x06d_driver.py" and Path(x.__file__).resolve()==ROOT/"x06a.py","MODULE_ORIGIN")
    return np,old,x
def run(np,old,x,input_dir,ledger_path,out):
    need(not out.exists(),"OUTPUT_EXISTS");need(input_dir.is_dir() and not input_dir.is_symlink() and stat.S_IMODE(input_dir.stat().st_mode)==0o700,"PRIVATE_DIR")
    b=pin(ledger_path,LEDGER,True);need(len(b)==3109861,"LEDGER_BYTES")
    c,origins,counts=cohort(x,json.loads(b))
    raw={a:pin(input_dir/(a.lower()+".csv"),SOURCE[a],True) for a in ASSETS}
    out.mkdir(mode=0o700);start=time.perf_counter()
    returns={a:old.parse_range(raw[a],dt.date(2017,1,1),dt.date(2022,12,31))[0] for a in ASSETS}
    scales={a:statistics.median(abs(v) for d,v in returns[a].items() if d.year==2017) for a in ASSETS}
    need(all(sum(d.year==2017 for d in returns[a])==364 and scales[a]>0 for a in ASSETS),"FEATURE_SCALE")
    cal={a:statecal(returns[a]) for a in ASSETS};p=panel(np,old,returns,scales,cal,DEV);cov=coverage(p)
    need(cover_ok(cov),"INSUFFICIENT_DEV_STATE_COVERAGE")
    cache=exposure_cache(np,x,c,p);slots=pairs(c);rows={arm:[evalpolicy(np,arm,pair,p,cache) for pair in slots] for arm in ARMS}
    for i in range(128):
        a=rows["SWAPPED"][i];m=rows["MATCHED"][i^1];need(a["years"]==m["years"] and a["summary"]==m["summary"],"SWAP_METRIC_IDENTITY")
        need(rows["STATIC"][i]["years"]==rows["STATIC"][i^1]["years"],"STATIC_DOUBLE_IDENTITY")
    single_rows=[evalpolicy(np,"STATIC",(cid,cid),p,cache) for cid in sorted(c)]
    selected={arm:choose(rows[arm]) for arm in ("STATIC","MATCHED","RANDOM")}
    reversal=selected["MATCHED"];reverse_row=evalpolicy(np,"SWAPPED",reversal,p,cache) if reversal==(CASH,CASH) else rows["SWAPPED"][slots.index(reversal)]
    reverse_status=criterion(reverse_row);selected["SWAPPED"]=reversal if reverse_status=="ELIGIBLE" else (CASH,CASH)
    selected["SINGLE"]=choose(single_rows)
    counts_score={arm:{k:sum(criterion(r)==k for r in rows[arm]) for k in ("RISK_FAIL","NONPOSITIVE","ELIGIBLE")} for arm in ARMS}
    l=write(out/"development-ledger.json",{"source_ledger_sha256":LEDGER,"cohort_origins":origins,"slots":slots,"arms":rows,"single":single_rows})
    sel=write(out/"selection.json",{"development_sha256":l["sha256"],"selected":selected,"swapped_fixed_pair":reversal,"swapped_guard":reverse_status,"dev_only":True})
    # Comparison parsing happens only after exclusive durable files. Source bytes already pinned in memory.
    returns={a:old.parse_range(raw[a],dt.date(2022,12,1),dt.date(2025,12,31))[0] for a in ASSETS}
    comp=panel(np,old,returns,scales,cal,COMP);wanted={CASH:None}
    for pair in list(selected.values())+[reversal]:
        for cid in pair:wanted[cid]=c[cid]
    cc=exposure_cache(np,x,wanted,comp)
    outrows={arm:evalpolicy(np,"STATIC" if arm=="SINGLE" else arm,pair,comp,cc) for arm,pair in selected.items()}
    outrows["SWAPPED_FIXED_DIAGNOSTIC"]=evalpolicy(np,"SWAPPED",reversal,comp,cc)
    outrows["CASH"]=evalpolicy(np,"STATIC",(CASH,CASH),comp,cc)
    # HOLD is descriptive, separately injected deterministic vector (not a candidate).
    for key,(_,y,s,rnd) in comp.items():cc[key]["HOLD"]=np.ones(len(y),dtype=np.int64)
    outrows["HOLD"]=evalpolicy(np,"STATIC",("HOLD","HOLD"),comp,cc)
    cr=write(out/"comparison-ledger.json",{"selection_sha256":sel["sha256"],"results":outrows,"scope":"Already exposed historical comparison, not independent OOS"})
    m=outrows["MATCHED"]["summary"]["0.0025"];s=outrows["STATIC"]["summary"]["0.0025"];delta=m["mean_net"]-s["mean_net"];dd=m["max_dd"]-s["max_dd"]
    status="NO_ACTIVE_COMPARISON" if selected["MATCHED"]==selected["STATIC"]==(CASH,CASH) else ("SUPPORTED_SCOPED" if delta>=.01 and dd<=.05 else "NOT_SUPPORTED")
    # Public output excludes candidate ASTs, identity selections, thresholds, daily labels, raw values.
    public={k:{"cash":selected.get(k)==(CASH,CASH) if k in selected else None,"summary":v["summary"],"years":[{"asset":r["asset"],"year":r["year"],"costs":r["costs"]} for r in v["years"]]} for k,v in outrows.items()}
    return {"status":"COMPLETED_EXPLORATORY","primary":status,"primary_delta_mean_net":delta,"primary_delta_max_dd":dd,"candidate_origin_counts":counts,"unique_ast_plus_cash":len(c),"slots_per_arm":len(slots),"score_slots_by_arm":{a:len(rows[a]) for a in ARMS},"single_separate_slots":len(single_rows),"static_symmetry_checks":128,"swap_symmetry_checks":128,"development_dispositions":counts_score,"dev_coverage":cov,"comparison_coverage":coverage(comp),"swapped_fixed_guard":reverse_status,"comparison":public,"receipts":{"development":l,"selection":sel,"comparison":cr},"elapsed_seconds":time.perf_counter()-start,"source_sha256":SOURCE,"source_ledger_sha256":LEDGER,"protocol_sha256":PROTOCOL_SHA,"driver_sha256":sh(Path(__file__).read_bytes()),"prior_driver_sha256":OLD,"typed_sha256":TYPED,"reader_sha256":READER,"attribution":"Coin Metrics, Inc., CC BY-NC 4.0; modified reference prices to aggregated log proxy and hypothetical costs. No endorsement.","raw_rows_exported":0,"new_market_requests":0,"real_orders":0,"esa_granted":False,"scope":"Historical already seen reference proxies only; availability UNKNOWN; no independent OOS or formal strategy qualification."}
def main():
    os.umask(0o077);p=argparse.ArgumentParser();p.add_argument("action",choices=("control","execute"));p.add_argument("--private-input",type=Path);p.add_argument("--prior-ledger",type=Path);p.add_argument("--output-dir",type=Path);n=p.parse_args()
    try:
        np,old,x=dependencies()
        if n.action=="control":
            result=controls(np);write(ROOT/"x06e-toy-control.json",result)
        else:
            need(all(q is not None for q in (n.private_input,n.prior_ledger,n.output_dir)),"PATHS_REQUIRED")
            q=ROOT/"x06e-toy-control.json";need(q.is_file() and json.loads(q.read_bytes())==controls(np),"CONTROL_REQUIRED")
            result=run(np,old,x,n.private_input,n.prior_ledger,n.output_dir)
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False));return 0
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__,"raw_rows_exported":0,"real_orders":0},sort_keys=True));return 2
if __name__=="__main__":raise SystemExit(main())
