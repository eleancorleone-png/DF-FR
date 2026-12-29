"""DF-FR formally supplied knowledge: *isolated* synthetic v1 compiler pilot.
No market input, arbitrary code loader, order access, credential access or task admission.
The three exact upstream source files are checked by SHA256 before extracting reviewed pure functions.
CLI consumes an explicit formal batch and a local repository checkout. Only synthetic fixed fixtures run.
"""
from __future__ import annotations
import argparse, ast, hashlib, json, math, random, re
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import datetime as dt
import statistics

PINS = {
    "rsi2": ("research/fkd-20261229/practitioner-r2-reference/r2-r2.py","e1757a2bb03f71cef67fd4a85f62bb5c2c7cceec532f324433a0fcec4beb19a6",("rsi","indicators")),
    "supertrend_tv_10_3": ("research/stage-b-shadow-20261229/mature-daily-prototypes/daily_signal.py","fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783",("need","signal")),
    "faber_rank_equal": ("research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py","8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697",("scores","weights","step")),
}
SOURCE_REF="6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2"
PROVENANCE={
 "research/fkd-20261229/practitioner-r2-reference/r2-r2.py":"602042962fc9745f3aa2606c70675baf51335856",
 "research/stage-b-shadow-20261229/mature-daily-prototypes/daily_signal.py":"82d40d97aebe82604342f9c6fdc077ad24d80047",
 "research/fkd-20261229/supertrend-source-semantics.md":"39d4cac59274dec52914aef5f31c7a2515a6ad77",
 "research/sr01-20261227/sr01.py":"63a992075a53fd4087352a8e5280091129015937",
 "research/sr01-20261227/README.md":"bae29f847c29ee69e0608514140f6967affddf39",
 "research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py":"b814a8eb4b3d44dd3f12fc86e7d1fbf591141140",
 "research/ebr-r-20261228/faber-industry10-rotation/study.py":"1c56e9ed8eb85206dfef027a746e1619f90959d3",
 "research/ebr-r-20261228/faber-industry10-rotation/README.md":"0ca82e97159859b41849862b058b2f08ed5a7032",
}
FIELDS={"id","version","kind","provenance","status","inputs","outputs","parameters","dependencies","conditions","evidence","limitations"}
STATUS={"executable","hold","evidence_only"}
KIND={"indicator","strategy","mechanism","evaluation","evidence"}
ADAPTERS=set(PINS)|{"conditional_net_mean"}
ROLE="SYNTHETIC_RESEARCH_ONLY"
EVAL_SOURCE=("research/sr01-20261227/sr01.py","40325ac6c5aa3e781da9a47c004cbf25177c6f7efdc627bcd83e5c43c4579f77")
def need(v,m):
    if not v: raise ValueError(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def pairs(xs):
    out={}
    for k,v in xs:
        need(k not in out,"DUPLICATE_JSON_KEY");out[k]=v
    return out
def parse(raw):
    need(type(raw)is bytes and len(raw)<=131072,"BATCH_SIZE")
    def bad(x):raise ValueError("NONFINITE_JSON")
    obj=json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
    return validate(obj)
def label(x):return type(x)is str and bool(re.fullmatch(r"[A-Za-z0-9._-]{1,128}",x))
def port(p):
    need(type(p)is dict and {"name","type","unit","timeframe_seconds","available_at"}==set(p),"PORT_FIELDS")
    need(all(type(p[k])is str and 0<len(p[k])<=128 for k in ("name","type","unit","available_at")),"PORT_TYPE")
    t=p["timeframe_seconds"];need(t is None or type(t)is int and t>=60,"TIMEFRAME")
    return p
def provenance_path(s):
    # Metadata-only approved repository source namespaces; never opens a path.
    if type(s)is not str or not s or any(ord(x)<32 or 127<=ord(x)<160 for x in s) or "\\" in s:return False
    parts=s.split("/")
    return all(x not in ("",".","..") for x in parts) and (s.startswith("research/") or s.startswith("schemas/") or s.startswith("runtime/src/df_fr_runtime/"))
def validate(o):
    need(type(o)is dict and o.get("schema_version")==1 and type(o.get("schema_version"))is int and type(o.get("components"))is list,"BATCH_SCHEMA")
    need(1<=len(o["components"])<=128,"COMPONENT_COUNT")
    cs={}
    for c in o["components"]:
        need(type(c)is dict and FIELDS<=set(c),"COMPONENT_FIELDS")
        need(label(c["id"]) and (label(c["version"]) or type(c["version"])is int and c["version"]>0),"COMPONENT_ID")
        k=(c["id"],str(c["version"]));need(k not in cs,"DUPLICATE_COMPONENT");cs[k]=c
        need(c["kind"] in KIND and c["status"] in STATUS,"COMPONENT_ENUM")
        need(type(c["provenance"])is list and len(c["provenance"])>=1,"NO_SOURCE")
        for p in c["provenance"]:
            need(type(p)is dict and provenance_path(p.get("path")) and type(p.get("ref"))is str and bool(re.fullmatch("[a-f0-9]{40}",p["ref"])),"SOURCE_REF")
        for n in ("inputs","outputs"):
            need(type(c[n])is list and len(c[n])<=32,"PORT_COUNT")
            ns=[port(p)["name"] for p in c[n]];need(len(ns)==len(set(ns)),"DUPLICATE_PORT")
        need(type(c["parameters"])is dict,"PARAMETERS")
        for name,p in c["parameters"].items():
            need(label(name) and type(p)is dict and {"min","max","default","mutable"}<=set(p),"PARAMETER_FIELDS")
            a,b,z=p["min"],p["max"],p["default"]
            need(all(type(x)in(int,float) and math.isfinite(x) for x in (a,b,z)) and a<=z<=b and type(p["mutable"])is bool,"PARAMETER_RANGE")
        need(type(c["dependencies"])is list and type(c["limitations"])is list and type(c["conditions"])in (dict,list) and type(c["evidence"])in (dict,list),"COMPONENT_METADATA")
        for d in c["dependencies"]:
            need(type(d)is dict and label(d.get("id")) and "version" in d,"DEPENDENCY")
        if c["status"]=="hold":need(type(c.get("reason"))is str and c["reason"],"HOLD_REASON")
        if c["status"]=="executable":
            r=c.get("rule")
            if r is None:need(type(c.get("expression")) in (list,dict),"RULE_OR_EXPRESSION")
            else:need(type(r)is dict and label(r.get("adapter")) and set(r)<= {"adapter","args"} and type(r.get("args",{}))is dict,"RULE")
    visiting=set();done=set()
    def visit(k):
        need(k not in visiting,"DEPENDENCY_CYCLE")
        if k in done:return
        visiting.add(k)
        for d in cs[k]["dependencies"]:
            x=(d["id"],str(d["version"]));need(x in cs,"MISSING_DEPENDENCY");visit(x)
        visiting.remove(k);done.add(k)
    for k in cs:visit(k)
    return o
def git_blob(src):return hashlib.sha1(b"blob "+str(len(src)).encode()+b"\0"+src).hexdigest()
def pure_functions(adapter,src):
    path,h,names=PINS[adapter]
    need(sha(src)==h and git_blob(src)==PROVENANCE[path],"UPSTREAM_BYTES")
    tree=ast.parse(src,filename=path)
    chosen=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    need({n.name for n in chosen}==set(names) and len(chosen)==len(names),"EXTRACTED_FUNCTIONS")
    env={"Decimal":Decimal,"math":math,"statistics":statistics,"H":[1,3,6,9,12]}
    # Only functions of exact immutable sources, never instructions from knowledge payload.
    exec(compile(ast.Module(body=chosen,type_ignores=[]),path,"exec"),env)
    return env
def source_bound(c,adapter):
    path=PINS[adapter][0] if adapter in PINS else EVAL_SOURCE[0]
    rows=c["provenance"]
    return (any(p["path"]==path for p in rows) and all(set(p)=={"path","ref","blob"} and p["ref"]==SOURCE_REF
      and p["path"] in PROVENANCE and PROVENANCE[p["path"]]==p["blob"] for p in rows))
def signature(c,adapter):
    def p(name,typ,unit,time,avail):
        return {"name":name,"type":typ,"unit":unit,"timeframe_seconds":time,"available_at":avail}
    i=c["inputs"];o=c["outputs"]
    if adapter=="rsi2":
        return c["kind"]=="indicator" and i==[p("close","series","price",86400,"closed")] and o==[p("rsi","series","index_0_100",86400,"closed")]
    if adapter=="supertrend_tv_10_3":
        return c["kind"]=="indicator" and i==[p(x,"series","price",86400,"closed") for x in ("open","high","low","close")] and o==[p("target","series","exposure_fraction",86400,"closed")]
    if adapter=="faber_rank_equal":
        return c["kind"]=="strategy" and i==[p("returns","vector_series","return_fraction",None,"closed")] and o==[p("weights","vector_series","exposure_fraction",None,"closed")]
    return (adapter=="conditional_net_mean" and c["kind"]=="evaluation"
      and i==[p("net","series","return_fraction",86400,"matured"),p("active","bool_series","boolean",86400,"closed")]
      and o==[p("conditional_mean","scalar","return_fraction",86400,"matured"),p("calendar_mean","scalar","return_fraction",86400,"matured"),p("coverage","scalar","exposure_fraction",86400,"matured")])
def fixed_args(c,a):
    # No model-authored expressions or hidden mutation; fixed known source adapters only.
    vals=c["rule"].get("args",{})
    permitted={
      "rsi2":({"period":2},{}),
      "supertrend_tv_10_3":({"period":10,"multiplier":3},{}),
      "faber_rank_equal":({"method":"combo","top_k":3},{}),
      "conditional_net_mean":({},),
      "calendar_net_mean":({},),
    }
    return vals in permitted[a]
def compiled(batch,sources):
    available={};held=[]
    todo=list(batch["components"]);byid={(c["id"],str(c["version"])):c for c in todo}
    while todo:
        progressed=False
        for c in todo[:]:
            k=(c["id"],str(c["version"]))
            deps=[(d["id"],str(d["version"])) for d in c["dependencies"]]
            if any(x not in available and byid[x] in todo for x in deps):continue
            a=(c.get("rule") or {}).get("adapter");reason=None
            if c["status"]!="executable":reason=c.get("reason") or "EVIDENCE_ONLY"
            elif any(x not in available for x in deps):reason="DEPENDENCY_NOT_COMPILED"
            elif a not in ADAPTERS:reason="ADAPTER_NOT_IMPLEMENTED"
            elif not source_bound(c,a):reason="PRIMARY_SOURCE_NOT_FIXED"
            elif not signature(c,a):reason="UNIT_TIME_SIGNATURE_NOT_SUPPORTED"
            elif c["parameters"]:reason="PARAMETERS_NOT_CONSUMED_BY_FIXED_ADAPTER"
            elif not fixed_args(c,a):reason="ADAPTER_ARGS_NOT_SUPPORTED"
            if reason:held.append({"id":c["id"],"version":c["version"],"reason":reason})
            else:
                if a in PINS:
                    if a not in sources:reason="UPSTREAM_SOURCE_ABSENT"
                    else:env=pure_functions(a,sources[a])
                else:
                    if "conditional_net_mean" not in sources:reason="UPSTREAM_EVALUATION_SOURCE_ABSENT"
                    else:need(sha(sources["conditional_net_mean"])==EVAL_SOURCE[1] and git_blob(sources["conditional_net_mean"])==PROVENANCE[EVAL_SOURCE[0]],"SR01_SOURCE_PIN")
                    env=None # Explicit adaptation of SR01 mean and support semantics, no sentinel.
                if reason:held.append({"id":c["id"],"version":c["version"],"reason":reason})
                else:available[k]=(c,a,env)
            todo.remove(c);progressed=True
        need(progressed,"DEPENDENCIES_UNRESOLVED")
    return available,held
def fixture(mode,n=64):
    out=[];prev=100
    for i in range(n):
        if mode=="trend":c=100+3*i if i<35 else 202-4*(i-34)
        else:c=100+((i*13)%17)-8+(15 if 26<=i<38 else 0)
        o=prev+((i%3)-1)
        h=max(o,c)+1+(i%4);l=min(o,c)-1-(i%3)
        need(l>0,"FIXTURE")
        out.append((o,h,l,c));prev=c
    return out
def indicator(a,env,rows):
    if a=="rsi2":
        p={dt.date(2000,1,1)+dt.timedelta(days=i):Decimal(x[-1]) for i,x in enumerate(rows)}
        with localcontext() as c:
            c.prec=64
            v=env["indicators"](p)
        return [None if d not in v else str(v[d][0]) for d in p]
    if a=="supertrend_tv_10_3":
        return [x[0] for x in env["signal"]([tuple(map(Fraction,r)) for r in rows])]
    raise ValueError("UNSUPPORTED_INDICATOR")
def candidate(o,parents,component_hashes,feedback=None):
    body={"operator":o,"parents":parents,"components":component_hashes,"feedback_sha256":feedback,"role":ROLE}
    return {"id":digest(body),**body}
def target(candidate,r,st):
    # The thresholds and risk allocations are declared synthetic comparison grammar,
    # not representations of the original complete Connors R2 or economic recommendations.
    r=Decimal(r)<=50;s=st==1
    mode=candidate["operator"];v={"RSI_LOW":r,"ST_UP":s,"AND":r and s,"OR":r or s,"CASH":False}[mode]
    return Fraction(1,4)*v
def path(candidate,rows,rsi,st,lo,hi,fee,kernel):
    # exact reference signal j-2 then open j to open j+1 (prior established family).
    prev=[Fraction(0),Fraction(1)];wealth=Fraction(1);ledger=[]
    for j in range(lo,hi+1):
        i=j-2
        need(rsi[i] is not None and st[i] is not None,"SYNTHETIC_WARMUP")
        w=target(candidate,rsi[i],st[i]);rr=Fraction(rows[j+1][0],rows[j][0])-1
        ws=[w,1-w];ret=[rr,Fraction(0)]
        t=sum(abs(a-b) for a,b in zip(ws,prev))
        gross=w*rr;net=(1-fee*t)*(1+gross)-1
        dr=[x*(1+y)/(1+gross) for x,y in zip(ws,ret)]
        a,b,d=kernel["step"](list(map(float,ws)),list(map(float,prev)),list(map(float,ret)),float(fee))
        need(all(math.isclose(x,float(y),abs_tol=1e-12,rel_tol=1e-11) for x,y in [(a,net),(b,t),*zip(d,dr)]),"KERNEL_ORACLE")
        wealth*=1+net;prev=dr
        ledger.append({"signal_index":i,"reference_open":j,"mature_open":j+1,"target":str(w),"net":str(net),"turnover":str(t)})
    return {"wealth":str(wealth),"ledger":ledger}
def evaluate(paths):
    vals=[Fraction(x["net"]) for p in paths for x in p["ledger"]]
    local=[Fraction(x["net"]) for p in paths for x in p["ledger"] if Fraction(x["target"])>0]
    # Independent fees on every calendar interval incl exits. Conditional mean is descriptive only.
    return {"support":len(local),"calendar_support":len(vals),"conditional_mean":str(sum(local)/len(local)) if local else None,
            "conditional_status":"OBSERVED_DESCRIPTIVE" if local else "UNKNOWN_ZERO_SUPPORT",
            "calendar_mean":str(sum(local)/len(vals)) if vals else None,
            "coverage":str(Fraction(len(local),len(vals))) if vals else None,
            "complete_path_calendar_mean":str(sum(vals)/len(vals)) if vals else None,
            "calendar_mean_semantics":"GATED_ACTIVE_ONLY_SEPARATE_FROM_COMPLETE_PATH_EXIT_COSTS"}
def _select_operator(parents,wealth):
    ids=[c["id"] for c in parents]
    need(set(wealth)==set(ids),"FEEDBACK_PARENT_IDENTITY")
    champ=max(parents,key=lambda c:(Fraction(wealth[c["id"]]),c["id"]))
    return ("AND" if champ["operator"]=="RSI_LOW" else "OR"),champ["id"]
def offspring(parents,feedback,hashes):
    # Private in-process helper only: same fixed synthetic DEV result; no external feedback certification.
    ids=[c["id"] for c in parents];need(set(feedback)==set(ids),"FEEDBACK_PARENT_IDENTITY")
    wealth={}
    for k,p in feedback.items():
        l=p["ledger"]
        need([(x["signal_index"],x["reference_open"],x["mature_open"]) for x in l]==[(j-2,j,j+1) for j in range(23,42)],"FEEDBACK_MATURITY")
        w=math.prod(Fraction(1)+Fraction(x["net"]) for x in l)
        need(w==Fraction(p["wealth"]),"FEEDBACK_WEALTH")
        wealth[k]=str(w)
    op,champ=_select_operator(parents,wealth)
    return candidate(op,ids,hashes,digest(feedback)),champ
def faber(env):
    # Independent synthetic monthly sleeve panel; the original 10-sleeve ranking has
    # calendar windows (not a fabricated daily or 30-day time axis).
    rows={}
    for i in range(36):
        m=200000+(i//12)*100+i%12+1
        rows[m]=[(((i+1)*(j+3)+j*j)%29-14)/1000 for j in range(10)]
    obs=[];prev=[0.0]*10
    for k,m in enumerate(list(rows)[12:]):
        sc=env["scores"](rows,m,"combo");w=env["weights"](sc,3)
        # Explicit source first convention (risk sleeves only, L1 1); separate from daily cash semantics.
        net,t,prev=env["step"](w,prev,rows[m],.0025,first=(k==0))
        prefix=dict(list(rows.items())[:12+k+1]);prefix[m]=[0.3]*10
        need(env["scores"](prefix,m,"combo")==sc,"FABER_CURRENT_LABEL_LEAK")
        need(sum(x>0 for x in w)==3 and abs(sum(w)-1)<1e-12,"FABER_TARGET")
        obs.append({"month":m,"weights":w,"reference_net":net,"gross_l1":t})
    return obs
def run(batch,sources):
    batch=validate(batch);avail,held=compiled(batch,sources)
    byadapter={}
    for c,a,e in avail.values():
        need(a not in byadapter,"AMBIGUOUS_ADAPTER")
        byadapter[a]=(c,e)
    # Faber kernel needed for economics, separately bound known source whenever formula is not executable.
    need("faber_rank_equal" in sources,"KERNEL_SOURCE_REQUIRED")
    kernel=pure_functions("faber_rank_equal",sources["faber_rank_equal"])
    names=("rsi2","supertrend_tv_10_3")
    receipt={"scope":ROLE,"batch_sha256":digest(batch),"compiled":[{"id":c["id"],"version":c["version"],"adapter":a,"component_sha256":digest(c)} for c,a,e in avail.values()],
             "held":held,"actual_market_components":0,"real_orders":0,"formal_qualification":"NOT_EVALUATED","worker_admission":False,
             "independent_financial_evidence":"NOT_ESTABLISHED"}
    if all(x in byadapter for x in names):
        cs=[byadapter[x][0] for x in names];hashes=[digest(c) for c in cs]
        bases=[candidate("RSI_LOW",[],hashes[:1]),candidate("ST_UP",[],hashes[1:])]
        trials=[]
        for mode in ("trend","choppy"):
            rows=fixture(mode);r,st=[indicator(a,byadapter[a][1],rows) for a in names]
            for n in (3,10,24,43,63):
                for a,allv in zip(names,(r,st)):
                    need(indicator(a,byadapter[a][1],rows[:n])==allv[:n],"INDICATOR_PREFIX")
            f=Fraction(25,10000)
            # Stage DEV 23..41, last maturity open42; child uses next complete close42,
            # earliest evaluation start open44. No observation used in offspring selection.
            dev={c["id"]:path(c,rows,r,st,23,41,f,kernel) for c in bases}
            child,champ=offspring(bases,dev,hashes)
            # Counterfactual *synthetic receipt* only: reversing parent wealth order changes operator.
            counter={k:"2" if k!=champ else "1" for k in dev}
            rival_op,_=_select_operator(bases,counter);need(rival_op!=child["operator"],"FEEDBACK_NOT_CAUSAL")
            rand=candidate(random.Random(711).choice(["AND","OR"]),[x["id"] for x in bases],hashes)
            arms={}
            for name,x in [("FEEDBACK",child),("RANDOM_GRAMMAR_CONTROL",rand)]:
                cand=bases+[x];obs={c["id"]:path(c,rows,r,st,44,62,f,kernel) for c in cand}
                behavior={digest([l["target"] for l in v["ledger"]]) for v in obs.values()}
                arms[name]={"candidate_evaluations_DEV":len(dev),"candidate_evaluations_OBS":len(obs),
                 "unique_OBS_behavior_paths":len(behavior),"reference_steps":sum(len(v["ledger"]) for v in obs.values()),"child":x,"obs":obs}
            aa=list(arms.values());need(aa[0]["candidate_evaluations_OBS"]==aa[1]["candidate_evaluations_OBS"]==3,"SAME_NOMINAL_BUDGET")
            eval_used=sorted(set(byadapter)&{"conditional_net_mean","calendar_net_mean"})
            if eval_used:
                # only the supported calculation variant is attributed, not full SR01 statistical qualification.
                for arm in aa:
                    arm["evaluation_methods"]=eval_used;arm["child_metrics"]=evaluate([arm["obs"][arm["child"]["id"]]])
            trials.append({"scene":mode,"mature_feedback_open":42,"first_child_reference_open":44,"parent_dev":dev,
              "chosen_parent":champ,"adaptive_child":child,"counterfactual_child_operator":rival_op,"arms":arms,
              "equal_unique_OBS_budget":aa[0]["unique_OBS_behavior_paths"]==aa[1]["unique_OBS_behavior_paths"]})
        receipt["daily_generation_trials"]=trials
        receipt["daily_components_consumed_in_generation"]=[c["id"] for c in cs]
    else:
        receipt["daily_generation_hold"]="REQUIRED_INDICATOR_COMPILATION_NOT_READY"
    receipt["faber_kernel_synthetic_months_not_component_conversion"]=faber(kernel)
    if "faber_rank_equal" in byadapter:
        receipt["faber_synthetic_months"]=faber(byadapter["faber_rank_equal"][1])
    return receipt
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo-root",type=Path,required=True);p.add_argument("--batch",type=Path,required=True)
    args=p.parse_args();root=args.repo_root.resolve()
    sources={}
    for name,(rel,_,_) in PINS.items():
        source=(root/rel).resolve();need(root in source.parents,"SOURCE_PATH");sources[name]=source.read_bytes()
    p2=(root/EVAL_SOURCE[0]).resolve();need(root in p2.parents,"SOURCE_PATH")
    if p2.is_file():sources["conditional_net_mean"]=p2.read_bytes()
    result=run(parse(args.batch.read_bytes()),sources);print(canon(result).decode())
if __name__=="__main__":main()
