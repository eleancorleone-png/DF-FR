"""X06f bounded event-memory exploratory synthetic source; no trade or frozen data."""
import argparse,base64,gzip,hashlib,itertools,json,math,os,random,runpy,statistics,time
from fractions import Fraction as Q
from importlib.metadata import version
from pathlib import Path
ROOT=Path(__file__).resolve().parent
P="1b719358fbec2e6ec12e67225f6dfc77f6463aef7f5712e7d0782e669606eb37"
PINS={"source/fast.py":"9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3","source/typed_generator.py":"d42eefe3f81c12aa11217011296ee11f71ef05f08d3ec74f8cb7762c5c79e168","source/fr032_native.py":"c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61","prepared-actual.json.gzip-base64-1.part":"d185db4ee0ad83fdf3b8e12b12df56fe2181020d4f51d152d65ce297d4dea795"}
GZIP="c505e304e74a705a5cecda09ae4ae40fe4efeca93079261016c79aa73c46ee85"
RAW="e792760addd2d3b667ce49bbb0dceb11e25a108c4c517646645176f0da870c61"
ARMS=("MEMORYLESS","LATCH","EXPIRING");WORLDS=("ALIGNED","PERSISTENT_MISMATCH","NULL_MARKER")
DEV=range(202612278000,202612278016);TEST=range(202612279000,202612279016)
START=1735862400000;INITIAL=10**13
class Hold(Exception):pass
def need(v,m):
    if not v:raise Hold(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return sha(enc(x))
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"FILE")
    b=p.read_bytes();need(sha(b)==h,"PIN");return b
def save(path,obj):
    b=enc(obj)+b"\n"
    with path.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    return {"bytes":len(b),"sha256":sha(b)}
def wrap(arm,e,x):
    need(arm in ARMS and len(e)==len(x) and len(e)>=6,"WRAP_INPUT")
    held=False;prev=False;born=None;signals=[]
    for t,(u,v) in enumerate(zip(e,x)):
        if t<5:need(u is None and v is None,"WARMUP");signals.append(None);continue
        need(type(u) is bool and type(v) is bool,"GATE_BOOL")
        rise=u and not prev;prev=u
        if arm=="MEMORYLESS":held=u and not v
        elif v:held=False;born=None
        elif held:
            if arm=="EXPIRING" and t-born>=12:held=False;born=None
        elif rise:held=True;born=t
        if arm=="EXPIRING" and held:need(0<=t-born<12,"AGE_BOUND")
        signals.append(held)
    return signals
def path(np,world,seed):
    need(world in WORLDS,"WORLD");r=random.Random(seed);c=[]
    for block in range(3):
        e=7+r.randrange(3);sign=r.choice((-1,1));amp=8+r.randrange(3)
        delay=7+r.randrange(3);short=3+r.randrange(3);long=10+r.randrange(3);speed=1+r.randrange(2)
        nullsign=r.choice((-1,1));direction=nullsign if world=="NULL_MARKER" else sign
        duration=long if world=="PERSISTENT_MISMATCH" else short
        reverse=min(4,duration) if world=="PERSISTENT_MISMATCH" else duration
        value=1000
        for t in range(40):
            if t==e:value+=sign*amp
            if e+delay<=t<min(39,e+delay+duration):value+=direction*speed
            elif e+delay+duration<=t<min(39,e+delay+duration+reverse):value-=direction*speed
            if t==39:value=1000
            c.append(value)
    c=np.asarray(c,dtype=np.int64);o=np.r_[c[0],c[:-1]];t=START+np.arange(120,dtype=np.int64)*60000
    rows=np.column_stack((t,t+59999,t+60000,o,np.maximum(o,c)+1,np.minimum(o,c)-1,c,np.full(120,3125,dtype=np.int64)))
    need(rows.shape==(120,8) and np.all((rows[:,[3,6]]>=900)&(rows[:,[3,6]]<=1100)) and np.array_equal(rows[1:,3],rows[:-1,6]),"OHLC_DOMAIN")
    return rows
def cohort(F,G):
    b=pin(ROOT/"prepared-actual.json.gzip-base64-1.part",PINS["prepared-actual.json.gzip-base64-1.part"])
    z=base64.b64decode(b,validate=True);need(sha(z)==GZIP,"GZIP_PIN");raw=gzip.decompress(z)
    need(len(raw)==143741 and sha(raw)==RAW,"RAW_PIN");j=json.loads(raw)["generation"];a=j["attempts"]
    need(len(a)==48 and j["counts"]=={"ACCEPTED":30,"DUPLICATE":18,"REJECTED":0},"COHORT")
    c={}
    for q in a:
        if q["outcome"]!="ACCEPTED":continue
        ast=q["ast"];cid=q["id"]
        need(cid not in c and F["astid"](ast)==cid and G["contentid"](ast)==cid and G["validate_ast"](ast)==q["complexity"],"AST")
        c[cid]=ast
    need(len(c)==30,"COHORT_COUNT")
    p=sorted((sha(("X06F-PAIR-20261227|"+a+"|"+b).encode()),a,b) for a,b in itertools.permutations(c,2))[:48]
    return c,[(a,b) for _,a,b in p]
def gates(np,F,G,c,rows):
    fs,_=G["features"](rows.tolist());out={}
    for cid,a in c.items():
        s=G["signals"](a,fs);q=F["signals"](a,rows[:,6][None,:],rows[:,3][None,:])[0]
        need(q.tolist()==[-1 if v is None else int(v) for v in s],"GATE_DIFFERENTIAL");out[cid]=s
    return out
def multi(np,F,rows,signals):
    n=len(signals);st=F["state"](n);a=np.asarray([[-1 if s is None else int(s) for s in q] for q in signals],dtype=np.int8);led=[]
    for i in range(120):led.append(F["step"](st,np.full(n,int(rows[i,6]),dtype=np.int64),a[:,i]))
    led=np.stack(led,axis=1).tolist()
    summaries=[]
    for trace,sig in zip(led,signals):
        peak=INITIAL;dd=Q(0)
        for x,c in zip(trace,rows[:,6].tolist()):
            eq=x[12]+x[13]*c*100000;peak=max(peak,eq);dd=max(dd,Q(peak-eq,peak))
        x=trace[-1];eq=x[12]+x[13]*int(rows[-1,6])*100000
        summaries.append({"return":str(Q(eq-INITIAL,INITIAL)),"dd":str(dd),"orders":sum(x[2]!=0 for x in trace),"fills":sum(x[6]>0 for x in trace),"partial":sum(x[6]>0 and x[9]>0 for x in trace),"zero_fills":sum(x[2]!=0 and x[6]==0 for x in trace),"fee8":sum(x[8] for x in trace),"residual_lot":x[13],"final_cash8":x[12],"marked_equity8":eq,"intent_true":sum(s is True for s in sig),"actual_held_rows":sum(x[13]>0 for x in trace),"intent_execution_mismatch_rows":sum(s is not None and s!=(x[13]>0) for x,s in zip(trace,sig)),"intent_sha":digest(sig),"ledger_sha":digest(trace)})
    return summaries,led
def stats(rows):
    ret=[Q(z["return"]) for z in rows];return {"mean":str(sum(ret,Q(0))/len(ret)),"worst":str(min(ret)),"max_dd":str(max(Q(z["dd"]) for z in rows)),"orders":sum(z["orders"] for z in rows),"fees8":sum(z["fee8"] for z in rows),"fills":sum(z["fills"] for z in rows),"zero_fills":sum(z["zero_fills"] for z in rows),"partials":sum(z["partial"] for z in rows),"residual_paths":sum(z["residual_lot"]!=0 for z in rows)}
def select(rows):
    eligible=[]
    for r in rows:
        s=r["stats"];r["disposition"]="RISK_FAIL" if Q(s["max_dd"])>Q(1,50) else ("NONPOSITIVE" if Q(s["mean"])<=0 else "ELIGIBLE")
        if r["disposition"]=="ELIGIBLE":eligible.append(r)
    return min(eligible,key=lambda r:(-Q(r["stats"]["mean"]),Q(r["stats"]["max_dd"]),r["stats"]["orders"],tuple(r["pair"])))["pair"] if eligible else None
def pure_controls():
    z=[None]*5+[False]*30;x=z.copy()
    e=z.copy();e[5:22]=[True]*17
    s=wrap("EXPIRING",e,x);need(s[5:17]==[True]*12 and s[17:]==[False]*18,"EXPIRE_EDGE")
    e[23]=False;e[24]=True;need(wrap("EXPIRING",e,x)[24] is True,"NEW_RISE")
    edge=z.copy();edge[5]=True;edge[17]=True;edge[18]=True;edge[20]=True
    q=wrap("EXPIRING",edge,z);need(not q[17] and not q[18] and q[20],"EXPIRY_SAME_BAR_EDGE")
    x[5]=True;need(wrap("EXPIRING",e,x)[5:22]==[False]*17,"EXIT_PRECEDENCE")
    one=z.copy();one[6]=True
    need(wrap("LATCH",one,z)[10] and not wrap("LATCH",z,z)[10] and not wrap("MEMORYLESS",one,z)[10],"REPRESENTABILITY")
    pre=wrap("EXPIRING",one,z);suffix=one.copy();suffix[20]=True;need(pre[:20]==wrap("EXPIRING",suffix,z)[:20],"PREFIX")
    try:wrap("LATCH",[None]*5+[1],[None]*5+[False])
    except Hold:pass
    else:raise Hold("BAD_GATE_ACCEPTED")
    try:wrap("LATCH",[False]*6,[None]*5+[False])
    except Hold:pass
    else:raise Hold("BAD_WARMUP_ACCEPTED")
    return {"expiry_active_bars":12,"exit_precedence":True,"no_reentry_without_rise":True,"expiry_same_bar_edge_rejected":True,"new_edge":True,"representability":True,"future_prefix":True,"typed_and_warmup_refusal":True}
def controls(np,F,G):
    a=pure_controls();rs=[path(np,w,202612277900) for w in WORLDS]
    ast=["gt",["term","n","delta1"],["term","n","0"]];g=gates(np,F,G,{"toy":ast},rs[0])
    need(len(g["toy"])==120 and g["toy"][:5]==[None]*5,"TOY_GATE")
    m,l=multi(np,F,rs[0],[[None]*5+[False]*115])
    need(m[0]["return"]=="0" and m[0]["orders"]==0 and len(l[0][0])==14 and l[0][0]==[-1,0,0,INITIAL,0,0,0,0,0,0,0,0,INITIAL,0],"KERNEL_CASH")
    a.update(status="PASS_SCOPED_NO_MARKET_EVENT_MEMORY_CONTROLS",path_domain_cases=3,typed_gate_differential=True,old_kernel_cash=True,actual_main_runs=0,native_cases=0)
    return a
def load_fast():
    pin(ROOT/"preregistered-protocol.json",P)
    for name in ("source/fast.py","source/typed_generator.py"):pin(ROOT/name,PINS[name])
    need(version("numpy")=="2.3.5" and version("deap")=="1.4.3","DEPENDENCIES")
    import numpy as np
    return np,runpy.run_path(str(ROOT/"source/fast.py")),runpy.run_path(str(ROOT/"source/typed_generator.py"))
def prepare(np,F,G,out):
    need(not out.exists(),"OUTPUT_EXISTS");c,pairs=cohort(F,G);out.mkdir(mode=0o700);start=time.monotonic()
    ledger={a:[{"pair":list(p),"paths":[]} for p in pairs] for a in ARMS};cash=[]
    for seed in DEV:
        rows=path(np,"ALIGNED",seed);g=gates(np,F,G,c,rows);ss=[wrap(a,g[u],g[v]) for a in ARMS for u,v in pairs]
        sm,_=multi(np,F,rows,ss+[[None]*5+[False]*115])
        cash.append(sm[-1]);need(sm[-1]["return"]=="0","CASH")
        for i,a in enumerate(ARMS):
            for j,r in enumerate(ledger[a]):r["paths"].append({"seed":seed,**sm[i*48+j]})
    for a in ARMS:
        for r in ledger[a]:r["stats"]=stats(r["paths"])
    selected={a:select(ledger[a]) for a in ARMS};counts={a:{k:sum(r["disposition"]==k for r in ledger[a]) for k in ("RISK_FAIL","NONPOSITIVE","ELIGIBLE")} for a in ARMS}
    diversity={a:{"unique_intent":len({tuple(p["intent_sha"] for p in r["paths"]) for r in ledger[a]}),"nonmixed_intent":sum(all(p["intent_true"] in (0,115) for p in r["paths"]) for r in ledger[a])} for a in ARMS}
    devreceipt=save(out/"development.json",{"rows":ledger,"cash":cash,"cohort_ids":sorted(c),"pairs":pairs,"diversity":diversity,"dispositions":counts})
    selreceipt=save(out/"selection.json",{"selected":selected,"dev_sha256":devreceipt["sha256"]})
    tests={a:{w:[] for w in WORLDS} for a in (*ARMS,"CASH")};native={}
    for w in WORLDS:
        for seed in TEST:
            rows=path(np,w,seed);g=gates(np,F,G,{i:c[i] for p in selected.values() if p is not None for i in p},rows)
            ss=[wrap(a,g[selected[a][0]],g[selected[a][1]]) if selected[a] is not None else [None]*5+[False]*115 for a in ARMS]+[[None]*5+[False]*115]
            sm,led=multi(np,F,rows,ss)
            for i,a in enumerate((*ARMS,"CASH")):
                tests[a][w].append({"seed":seed,**sm[i]})
                if seed==TEST.start and a!="CASH":
                    rsha=digest(rows.tolist());ssha=digest(ss[i]);key=digest([w,rsha,ssha])
                    if key not in native:
                        case={"scene":w,"candidate":digest([a,selected[a]]),"rows_sha":rsha,"signal_sha":ssha,"signals":ss[i]}
                        case["case_id"]=digest({k:case[k] for k in ("scene","candidate","rows_sha","signal_sha")})
                        native[key]={"case":case,"rows":rows.tolist(),"fast_ledger":led[i],"fast_ledger_sha256":digest(led[i]),"arms":[]}
                    native[key]["arms"].append(a)
    need(len(native)<=9,"NATIVE_LIMIT")
    agg={a:{w:stats(v) for w,v in t.items()} for a,t in tests.items()}
    d=[Q(a["return"])-Q(b["return"]) for a,b in zip(tests["EXPIRING"]["ALIGNED"],tests["LATCH"]["ALIGNED"])]
    mean=sum(d,Q(0))/16;half=2.131449545559323*statistics.stdev(map(float,d))/4
    risk=Q(agg["EXPIRING"]["ALIGNED"]["max_dd"])-Q(agg["LATCH"]["ALIGNED"]["max_dd"])
    candidate="NO_ACTIVE_COMPARISON" if selected["EXPIRING"] is None and selected["LATCH"] is None else ("SUPPORTED_SCOPED_IF_NATIVE" if float(mean)-half>=.00001 and risk<=Q(1,2000) else "NOT_SUPPORTED")
    result={"status":"PREPARED_EXPLORATORY_NOT_NATIVE","primary_before_native":candidate,"primary_mean_exact":str(mean),"primary_ci95":[float(mean)-half,float(mean)+half],"primary_dd_diff":str(risk),"selected":selected,"dev_dispositions":counts,"diversity":diversity,"tests":tests,"test_aggregate":agg,"native_cases":list(native.values()),"development_receipt":devreceipt,"selection_receipt":selreceipt,"dev_candidate_bars":276480,"test_candidate_bars":17280,"dev_cash_bars":1920,"test_cash_bars":5760,"elapsed_seconds":time.monotonic()-start,"real_orders":0,"esa_granted":False,"no_frozen_oos_read":True}
    receipt=save(out/"prepared.json",result);return {"status":result["status"],"primary_before_native":candidate,"prepared_receipt":receipt,"native_cases":len(native),"real_orders":0}
def native_run(prepared,expected,out):
    pin(ROOT/"preregistered-protocol.json",P);pin(ROOT/"source/fr032_native.py",PINS["source/fr032_native.py"])
    need(version("nautilus-trader")=="2.0.0rc11","NATIVE_DEP")
    data=json.loads(pin(prepared,expected));need(data["status"]=="PREPARED_EXPLORATORY_NOT_NATIVE" and 1<=len(data["native_cases"])<=9 and not out.exists(),"NATIVE_SCOPE")
    N=runpy.run_path(str(ROOT/"source/fr032_native.py"));results=[]
    reasons=("WARMUP","HOLD_POSITION","FLAT","ZERO_SIZE","MIN_NOTIONAL","CASH_BUDGET","INVENTORY","OK")
    for v in data["native_cases"]:
        c=v["case"];rs=v["rows"];s=c["signals"];f=v["fast_ledger"]
        need(len(rs)==len(s)==len(f)==120 and s[:5]==[None]*5 and all(type(v) is bool for v in s[5:]),"NATIVE_BIND")
        need(digest(rs)==c["rows_sha"] and digest(s)==c["signal_sha"] and digest(f)==v["fast_ledger_sha256"] and c["case_id"]==digest({k:c[k] for k in ("scene","candidate","rows_sha","signal_sha")}),"NATIVE_SHA")
        actual=N["run_case"](c,rs);diff=[]
        if actual["status"]=="PASS_SCOPED":
            need(len(actual["oracle"])==120,"ORACLE")
            for i,(x,o) in enumerate(zip(f,actual["oracle"])):
                y=[{"WARMUP":-1,"FLAT":0,"LONG":1}[o["signal"]],reasons.index(o["reason"]),{"NONE":0,"BUY":1,"SELL":-1}[o["action"]],o["cash_before8"],o["base_before_lot"],o["requested_lot"],o["filled_lot"],o["price_cents"],o["fee8"],o["remaining_lot"],o.get("consumed_before_lot",0),o.get("available_lot",0),o["cash_after8"],o["base_after_lot"]]
                if y!=x:diff.append(i)
        results.append({"case_id":c["case_id"],"arms":v["arms"],"actual":actual,"mismatched_rows":diff,"passed":actual["status"]=="PASS_SCOPED" and not diff})
    ok=all(x["passed"] for x in results);primary=data["primary_before_native"];result={"status":"PASS_SCOPED_NATIVE_MATCHED" if ok else "HOLD_NATIVE","primary":("SUPPORTED_SCOPED" if primary=="SUPPORTED_SCOPED_IF_NATIVE" else primary) if ok else "HOLD_NATIVE","native_cases":results,"verified_fields":1680*sum(x["passed"] for x in results),"real_orders":0,"esa_granted":False,"prepared_sha256":expected}
    rec=save(out,result);return {"status":result["status"],"primary":result["primary"],"receipt":rec,"real_orders":0}
def main():
    os.umask(0o077);p=argparse.ArgumentParser();p.add_argument("action",choices=("control","prepare","native"));p.add_argument("output",type=Path);p.add_argument("--control-sha");p.add_argument("--prepared",type=Path);p.add_argument("--prepared-sha");a=p.parse_args()
    try:
        if a.action=="native":
            need(a.prepared is not None and a.prepared_sha is not None,"NATIVE_ARGS");r=native_run(a.prepared,a.prepared_sha,a.output)
        else:
            np,F,G=load_fast()
            if a.action=="control":r=controls(np,F,G);save(a.output,r)
            else:
                need(a.control_sha is not None,"CONTROL_PIN");r=json.loads(pin(ROOT/"control.json",a.control_sha));need(r==controls(np,F,G),"CONTROL_RECEIPT");r=prepare(np,F,G,a.output)
        print(json.dumps(r,sort_keys=True,allow_nan=False));return 0
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__,"real_orders":0},sort_keys=True));return 2
if __name__=="__main__":raise SystemExit(main())
