"""SD-RCA-E1: fixed exploratory GP objective counterfactual; no market IO."""
import argparse,copy,hashlib,inspect,json,math,os,random,resource,statistics,time
from collections import Counter
from fractions import Fraction
from pathlib import Path
from importlib.metadata import version
from df_fr_runtime import typed_rank_generator as G, typed_rank_fast_kernel as F, typed_rank_contract as C, typed_rank_compute as V
from df_fr_runtime.legacy import fr032_native as N
WORLD=("trend","reversal","null")
ARM=("ACTIVITY","ECONOMIC","RANDOM")
SEG=("generation","dev1","dev2","validation1","validation2")
NSEED=16; BARS=120; ATTEMPTS=48; START=G.START
PINS={"typed_rank_generator.py":"6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed","typed_rank_fast_kernel.py":"9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3","typed_rank_contract.py":"8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa","typed_rank_compute.py":"7ff5443d7c628fc6e39b5a748e1d4d2698a3a53bfbe7f83630ab845357569878","legacy/fr032_native.py":"c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61"}
def need(ok,why):
    if not ok:raise ValueError(why)
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(enc(x))
def put(path,x):
    with path.open("xb") as f:f.write(enc(x)+b"\n");f.flush();os.fsync(f.fileno())
def pins():
    need(version("df-fr-runtime")=="0.5.14.post3" and version("numpy")=="2.3.5" and version("deap")=="1.4.3","DEPENDENCIES")
    p=Path(G.__file__).resolve().parent
    for n,h in PINS.items():need(sha((p/n).read_bytes())==h,"SOURCE_PIN:"+n)
    need(Path(F.__file__).resolve().parent==p and Path(C.__file__).resolve().parent==p and Path(V.__file__).resolve().parent==p and Path(N.__file__).resolve().parent==p/"legacy","SOURCE_ORIGIN")
def gpseed(slot):return 8400+slot
def seed(world,slot,segment):return 2026122900+WORLD.index(world)*10000+slot*10+SEG.index(segment)
def dgp(world,slot,segment):
    # Every path restarts artificial p=1000, not a historical quote.
    rng=random.Random(seed(world,slot,segment)); increments=[]
    if world=="trend":
        # Alternating persistent runs; exact opposite return leg keeps paths bounded.
        while len(increments)<BARS-1:
            sign=rng.choice((-1,1)); k=rng.randint(4,9); v=rng.randint(2,3)
            increments.extend([sign*v]*k+[-sign*v]*k)
    elif world=="reversal":
        # Negative persistence over two steps, directions random between pairs.
        while len(increments)<BARS-1:
            sign=rng.choice((-1,1));v=rng.randint(2,3);increments.extend([sign*v,-sign*v])
    else:
        # Independent symmetric bounded increments, zero conditional mean;
        # no clipping, reflecting barrier, or seed replacement.
        increments=[rng.choice((-1,1))*rng.randint(2,3) for _ in range(BARS-1)]
    closes=[1000]
    for v in increments[:BARS-1]:closes.append(closes[-1]+v)
    rows=[]
    for i,c in enumerate(closes):
        o=closes[max(0,i-1)];t=START+i*60000
        rows.append([t,t+59999,t+60000,o,max(o,c)+1,min(o,c)-1,c,3125])
    C.domain(rows);return rows
def domain_control():
    pins();res=[]
    for world in WORLD:
        for slot in range(NSEED):
            for seg in SEG:
                rows=dgp(world,slot,seg)
                res.append({"world":world,"slot":slot,"segment":seg,"seed":seed(world,slot,seg),"rows_sha256":digest(rows),"min":min(x[6] for x in rows),"max":max(x[6] for x in rows)})
    need(len({x["seed"] for x in res})==len({x["rows_sha256"] for x in res})==240,"DGP_SEPARATION")
    source=inspect.getsource(G.execute)
    need(source.count("tree.fitness.values=(n,r['true_count']);")==1 and source.count("for i in range(16):")==1 and source.count("for g in (1,2):")==1,"EXACT_GENERATOR_SPLICE")
    return {"status":"PASS_DOMAIN_AND_SOURCE_ONLY","rows":res,"candidate_attempts":0,"metric_calls":0,"native_cases":0}
def run_metric(rows,seq):
    ledger=V.fast(rows,seq);m=C.metric(ledger,rows)
    final=Fraction(m["return_exact"]); fee=m["fee8"]
    spread=sum(abs(x[7]-r[6]*100)*x[6]*1000 for x,r in zip(ledger,rows))
    gross=final+Fraction(fee+spread,10**13)
    candidates=[x for x in ledger if x[2]!=0];filled=[x for x in candidates if x[6]>0]
    known=sum(v is not None for v in seq)
    m.update({"gross_mid_return_exact":str(gross),"spread8":spread,"fee_and_spread_return_exact":str(Fraction(fee+spread,10**13)),
              "filled_order_count":len(filled),"zero_fill_count":sum(x[6]==0 for x in candidates),"partial_fill_count":sum(x[6]>0 and x[9]>0 for x in candidates),
              "requested_lot":sum(x[5] for x in candidates),"filled_lot":sum(x[6] for x in candidates),
              "intent_coverage_exact":str(Fraction(sum(v is True for v in seq),known)) if known else None,
              "intent_inventory_mismatch_rows":sum(v is not None and v!=(x[13]>0) for v,x in zip(seq,ledger)),
              "exposure_rows":sum(x[13]>0 for x in ledger)})
    need(m["order_count"]==m["filled_order_count"]+m["zero_fill_count"],"FILL_COUNT")
    need(gross-Fraction(fee+spread,10**13)==final,"COST_IDENTITY")
    return m
def score(dev,ast):
    seq=[V.sequence(ast,r) for r in dev];metrics=[run_metric(r,s) for r,s in zip(dev,seq)]
    d=[Fraction(x["return_exact"]) for x in metrics];dd=[Fraction(x["drawdown_exact"]) for x in metrics]
    q=min(d)-max(dd)
    return {"behavior_sha256":digest(seq),"metrics":metrics,"objective_exact":str(q),"eligible_economic":min(d)>0 and q>0,
            "dynamic":any(True in s and False in s for s in seq)}
def prepare(world,slot,arm):
    dev=[dgp(world,slot,k) for k in ("dev1","dev2")];gen=dgp(world,slot,"generation")
    side={};times=time.monotonic();cpu=time.process_time()
    def fitness(ast,cid,true_count):
        # All structurally admitted ASTs get both identical dev cost computations,
        # even if later behavior-deduplicated. No random draws here.
        try:m=score(dev,ast)
        except Exception as e:raise RuntimeError("METRIC_HOLD:"+type(e).__name__+":"+str(e)) from e
        need(cid not in side,"SIDE_DUPLICATE");side[cid]=m
        return float(Fraction(m["objective_exact"])) if arm=="ECONOMIC" else true_count
    src=inspect.getsource(G.execute);anchor="tree.fitness.values=(n,r['true_count']);"
    need(src.count(anchor)==1,"OBJECTIVE_SPLICE")
    src=src.replace(anchor,"tree.fitness.values=(n,_e1_score(ast,cid,r['true_count']));",1)
    if arm=="RANDOM":
        # 48 independent depth-1–2 genHalfAndHalf attempts; no crossover/mutation selection.
        src=src.replace("for i in range(16):","for i in range(48):",1).replace("for g in (1,2):","for g in ():",1)
    globals_copy=dict(G.__dict__,SEED=gpseed(slot),_e1_score=fitness)
    exec(compile(src,"<fixed-e1-execute-splice>","exec"),globals_copy)
    result=globals_copy["execute"](gen);need(len(result["attempts"])==ATTEMPTS,"ATTEMPT_LIMIT")
    seen={};out=[];eligible=[]
    for a in result["attempts"]:
        q={"attempt":a["attempt"],"generation_outcome":a["outcome"]}
        if a["outcome"]!="ACCEPTED":q["status"]="GENERATION_"+a["outcome"];out.append(q);continue
        cid=a["id"];m=side[cid];q.update(id=cid,ast=a["ast"],**m)
        if m["behavior_sha256"] in seen:q.update(status="BEHAVIOR_DUPLICATE",representative=seen[m["behavior_sha256"]])
        else:
            seen[m["behavior_sha256"]]=cid
            if not m["dynamic"]:q["status"]="NON_DYNAMIC"
            elif not m["eligible_economic"]:q["status"]="ECONOMIC_INELIGIBLE"
            else:q["status"]="ELIGIBLE";eligible.append(q)
        out.append(q)
    need(len(side)==result["counts"]["ACCEPTED"],"SIDE_ACCOUNTING")
    winner=max(eligible,key=lambda r:(Fraction(r["objective_exact"]),-r["attempt"])) if eligible else None
    return {"status":"PREPARED_RESEARCH_ONLY","world":world,"slot":slot,"arm":arm,"gp_seed":gpseed(slot),"generation_rows_sha256":digest(gen),"dev_rows_sha256":[digest(x) for x in dev],
            "generator_splice_sha256":sha(src.encode()),"generator":result,"outcomes":out,"counts":dict(Counter(x["status"] for x in out)),
            "metric_calls":2*len(side),"nomination":None if winner is None else {"id":winner["id"],"ast":winner["ast"],"development_objective_exact":winner["objective_exact"]},
            "wall_seconds":time.monotonic()-times,"cpu_seconds":time.process_time()-cpu}
def intent(which,rows):
    if which=="cash":return [None]*5+[False]*115
    if which=="static":return [None]*5+[True]*115
    if which=="trend":return V.sequence(["gt",["term","n","delta1"],["term","n","0"]],rows)
    if which=="reversal":return V.sequence(["lt",["term","n","delta1"],["term","n","0"]],rows)
    raise ValueError("UNKNOWN_ORACLE")
def validate_locked(p):
    world=p["world"];slot=p["slot"];nom=p["nomination"];metrics=[]
    for seg in ("validation1","validation2"):
        rows=dgp(world,slot,seg);n=run_metric(rows,intent("cash",rows) if nom is None else V.sequence(nom["ast"],rows))
        metrics.append({"segment":seg,"rows_sha256":digest(rows),"nominee":n,"cash":run_metric(rows,intent("cash",rows)),
                        "static":run_metric(rows,intent("static",rows)),"oracle":run_metric(rows,intent("cash" if world=="null" else world,rows))})
    return {"world":world,"slot":slot,"arm":p["arm"],"nomination":nom,"validation":metrics,
            "development_null_nomination":world=="null" and nom is not None,
            "worst_validation_net_exact":str(min(Fraction(x["nominee"]["return_exact"]) for x in metrics)),
            "oracle_worst_validation_net_exact":str(min(Fraction(x["oracle"]["return_exact"]) for x in metrics))}
def interval(values,seedvalue):
    rng=random.Random(seedvalue);n=len(values);q=sorted(sum(rng.choice(values) for _ in range(n))/n for _ in range(2000))
    return [str(q[49]),str(q[1949])]
def summarize(preps,vals):
    out={}
    for wi,world in enumerate(WORLD):
        per={}
        for arm in ARM:
            ps=[x for x in preps if x["world"]==world and x["arm"]==arm];vs=[x for x in vals if x["world"]==world and x["arm"]==arm]
            need(len(ps)==len(vs)==NSEED,"COMPLETE_BLOCK")
            counts=Counter()
            for x in ps:counts.update(x["counts"])
            per[arm]={"attempts":NSEED*ATTEMPTS,"dispositions":dict(counts),"actual_metric_calls":sum(x["metric_calls"] for x in ps),
                      "noncash":sum(x["nomination"] is not None for x in ps),"development_null_nominations":sum(x["development_null_nomination"] for x in vs),"validation_negative_net_count":sum(Fraction(x["worst_validation_net_exact"])<0 for x in vs),
                      "oracle_positive_worst_two":sum(Fraction(x["oracle_worst_validation_net_exact"])>0 for x in vs),
                      "mean_worst_validation_net_exact":str(sum(Fraction(x["worst_validation_net_exact"]) for x in vs)/NSEED),
                      "wall_seconds":sum(x["wall_seconds"] for x in ps),"cpu_seconds":sum(x["cpu_seconds"] for x in ps)}
        by={(x["slot"],x["arm"]):x for x in vals if x["world"]==world}
        paired={}
        for j,other in enumerate(("ACTIVITY","RANDOM")):
            q=[Fraction(by[i,"ECONOMIC"]["worst_validation_net_exact"])-Fraction(by[i,other]["worst_validation_net_exact"]) for i in range(NSEED)]
            paired["ECONOMIC_MINUS_"+other]={"mean_exact":str(sum(q)/NSEED),"percentile_bootstrap_95_interval_exact":interval(q,2026122990+wi*10+j),"positive":sum(x>0 for x in q),"zero":sum(x==0 for x in q),"negative":sum(x<0 for x in q)}
        out[world]={"arms":per,"paired":paired}
    return out
def main():
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=("control","main"));parser.add_argument("--out",type=Path,required=True);parser.add_argument("--control-sha256");a=parser.parse_args()
    need(not a.out.exists(),"EXCLUSIVE_OUTPUT")
    if a.action=="control":put(a.out,domain_control());return
    need(a.control_sha256 is not None and digest(domain_control())==a.control_sha256,"CONTROL_PIN")
    resource.setrlimit(resource.RLIMIT_CPU,(900,910));os.umask(0o077);a.out.mkdir();t=time.monotonic();cpu=time.process_time();preps=[];vals=[]
    try:
        # No validation metrics until all 144 nominations have been locked.
        for world in WORLD:
            for slot in range(NSEED):
                # Balanced rotation of arm order, to reduce fixed host-order bias.
                k=slot%3;order=ARM[k:]+ARM[:k]
                for arm in order:
                    need(time.monotonic()-t<1800,"WALL_CAP")
                    p=prepare(world,slot,arm);put(a.out/f"prepare-{world}-{slot:02d}-{arm}.json",p);preps.append(p)
        lock=[{k:x[k] for k in ("world","slot","arm","nomination")} for x in preps];put(a.out/"locked-nominations.json",lock)
        for p in preps:
            need(time.monotonic()-t<1800,"WALL_CAP")
            v=validate_locked(p);put(a.out/f"validate-{p['world']}-{p['slot']:02d}-{p['arm']}.json",v);vals.append(v)
        r={"status":"COMPLETE_EXPLORATORY_SYNTHETIC_ONLY","control_sha256":a.control_sha256,"lock_sha256":digest(lock),"summary":summarize(preps,vals),"prepares":len(preps),"validations":len(vals),
           "total_attempt_slots":NSEED*len(WORLD)*len(ARM)*ATTEMPTS,"wall_seconds":time.monotonic()-t,"cpu_seconds":time.process_time()-cpu,"peak_RSS_KiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
           "formal_qualification":0,"esa_granted":False,"real_orders":0,"native_runs":0,"frozen_reads":0}
    except Exception as e:r={"status":"HOLD_TERMINAL_NO_RETRY","reason":type(e).__name__+":"+str(e),"prepares":len(preps),"validations":len(vals),"wall_seconds":time.monotonic()-t,"cpu_seconds":time.process_time()-cpu,"formal_qualification":0,"esa_granted":False,"real_orders":0}
    if r["status"]=="COMPLETE_EXPLORATORY_SYNTHETIC_ONLY":
        lower={w:Fraction(r["summary"][w]["paired"]["ECONOMIC_MINUS_ACTIVITY"]["percentile_bootstrap_95_interval_exact"][0]) for w in ("trend","reversal")}
        r["cross_world_material_diagnostic"]={"threshold_exact":"1/1000","both_lower_exceed_threshold":all(x>Fraction(1,1000) for x in lower.values()),"lower_exact":{w:str(v) for w,v in lower.items()},"formal_qualification":False}
    put(a.out/"summary.json",r);print(json.dumps(r,sort_keys=True),flush=True)
    if r["status"].startswith("HOLD"):raise SystemExit(2)
if __name__=="__main__":main()
