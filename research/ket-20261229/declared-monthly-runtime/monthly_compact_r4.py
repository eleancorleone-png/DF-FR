"""Finite declared monthly portfolio research profile; data only, no script loader.
Initial supported domain: long/unlevered, explicit cash return, monthly simple tick returns.
Review digests bind evidence identity, not an assertion of legal/PIT/independent validity.
Operator-installed reviewed catalog will be the admission boundary; this module is pre-integration.
"""
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import math
from .contract import canonical,digest,_fields
from .research_experiment import ResearchExperimentError
from .portfolio_target import q
from .source_bound_portfolio import prevmonth
from .faber_kernel import step

FAMILY="reviewed_declared_monthly_target_research_v1"
SCOPE="BOUNDED_DECLARED_MONTHLY_RESEARCH_ONLY"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
COST_UNIT="BP_PER_GROSS_DRIFT_L1_INCLUDING_CASH"
RETURN_UNIT="MONTHLY_SIMPLE_TOTAL_RETURN_TICKS_1E4"
MAX_PERIODS=600
MAX_SLEEVES=8
MAX_CANDIDATES=12
def need(ok,msg):
    if not ok:raise ResearchExperimentError(msg)
def hexhash(h):
    need(type(h) is str and len(h)==64 and all(c in "0123456789abcdef" for c in h),"HASH")
    return h
def label(s):
    need(type(s) is str and 1<=len(s)<=64 and all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-" for c in s),"LABEL")
    return s
def pin():
    p=Path(__file__).with_name("faber_kernel.py")
    need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==KERNEL_SHA,"KERNEL_PIN")
def dates(seq):
    need(type(seq) is list and 1<=len(seq)<=MAX_PERIODS,"MONTH_COUNT")
    need(all(type(d) is int and 190001<=d<=210012 and 1<=d%100<=12 for d in seq),"MONTH")
    need(all(prevmonth(d)==p for p,d in zip(seq,seq[1:])),"MONTH_CONTINUITY")
    return seq
def source(x):
    _fields(x,("dataset_id","source_contract_sha256","license_evidence_sha256","review_evidence_sha256","data_mode","sleeves","cash_sleeve","return_unit"),"SOURCE_FIELDS")
    label(x["dataset_id"])
    for k in ("source_contract_sha256","license_evidence_sha256","review_evidence_sha256"):hexhash(x[k])
    need(x["data_mode"] in ("SYNTHETIC_ONLY","EXPOSED_HISTORICAL_REVIEWED"),"SOURCE_MODE")
    sl=x["sleeves"];need(type(sl) is list and 2<=len(sl)<=MAX_SLEEVES,"SLEEVES")
    for v in sl:label(v)
    need(len(set(sl))==len(sl) and x["cash_sleeve"]==sl[-1] and x["return_unit"]==RETURN_UNIT,"SOURCE_UNIT_OR_CASH")
    return x
def context(x):
    _fields(x,("source","development_months","observation_months","fee_bp","primary_fee_bp","cost_unit","initial_state","kernel_sha256","information_clock"),"CONTEXT_FIELDS")
    source(x["source"]);d=dates(x["development_months"]);o=dates(x["observation_months"])
    need(d[-1]<o[0],"OBSERVATION_OVERLAP")
    fee=x["fee_bp"]
    need(type(fee) is list and 1<=len(fee)<=4 and all(type(v) is int and 0<=v<=1000 for v in fee) and fee==sorted(set(fee)) and type(x["primary_fee_bp"]) is int and x["primary_fee_bp"] in fee,"COST_GRID")
    need(x["cost_unit"]==COST_UNIT and x["initial_state"]=="RESET_TO_EXPLICIT_CASH_PER_SEGMENT" and x["kernel_sha256"]==KERNEL_SHA and x["information_clock"]=="PRECEDING_MONTH_LABEL_NOT_AVAILABILITY","COST_OR_KERNEL")
    return x
def panel(p,ctx,phase):
    _fields(p,("source_contract_sha256","raw_capture_sha256","availability","months","ticks"),"PANEL_FIELDS")
    need(p["source_contract_sha256"]==ctx["source"]["source_contract_sha256"],"PANEL_SOURCE")
    hexhash(p["raw_capture_sha256"])
    status="SYNTHETIC_LOGICAL_CLOCK_ONLY" if ctx["source"]["data_mode"]=="SYNTHETIC_ONLY" else "EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN"
    need(p["availability"]==status and p["months"]==ctx[phase+"_months"],"PANEL_CLOCK")
    ticks=p["ticks"];n=len(ctx["source"]["sleeves"])
    need(type(ticks) is list and len(ticks)==len(p["months"]) and all(type(r) is list and len(r)==n and all(type(v) is int and -10000<v<=1000000 and v not in (-9999,-99900) for v in r) for r in ticks),"PANEL_RETURNS_OR_CASH")
    return ticks
def weights(w):
    need(type(w) is list,"WEIGHTS");z=list(map(q,w));need(sum(z)==1,"SIMPLEX")
    return z
def targets(rows,months,n):
    # No per-period expressions or source code. Dictionary order is canonical
    # first occurrence; one prelocked index per month, implicit prior-month label.
    _fields(rows,("dictionary","indices"),"TARGET_FIELDS")
    dd=rows["dictionary"];ii=rows["indices"]
    need(type(dd) is list and 1<=len(dd)<=64 and type(ii) is list and len(ii)==len(months),"TARGET_COUNT")
    need(all(type(w) is list and len(w)==n for w in dd),"TARGET_DIMENSION")
    values=[weights(w) for w in dd]
    need(len({digest(w) for w in dd})==len(dd),"TARGET_DICTIONARY_DUPLICATE")
    need(all(type(i) is int and 0<=i<len(dd) for i in ii) and list(dict.fromkeys(ii))==list(range(len(dd))),"TARGET_INDEX_ORDER")
    return [values[i] for i in ii]
def candidate_id(body,ctx):return digest({"context_sha256":digest(ctx),"candidate":body})
def candidate(c,ctx,seen):
    _fields(c,("id","body"),"CANDIDATE_FIELDS")
    b=c["body"]
    _fields(b,("mechanism_sha256","role","parent_id","development_targets","observation_targets"),"CANDIDATE_BODY")
    hexhash(b["mechanism_sha256"])
    role=b["role"];parent=b["parent_id"]
    need(role in ("BASELINE","CASH_REFERENCE","CHILD"),"CANDIDATE_ROLE")
    need((role=="CHILD" and type(parent) is str and parent in seen and seen[parent]["body"]["role"]!="CASH_REFERENCE") or (role!="CHILD" and parent is None),"CANDIDATE_PARENT")
    n=len(ctx["source"]["sleeves"]);dev=targets(b["development_targets"],ctx["development_months"],n);obs=targets(b["observation_targets"],ctx["observation_months"],n)
    if role=="CASH_REFERENCE":need(all(w==[Q(0)]*(n-1)+[Q(1)] for w in dev+obs),"CASH_REFERENCE")
    need(c["id"]==candidate_id(b,ctx) and c["id"] not in seen,"CANDIDATE_ID")
    return c
def validate_dev(p):
    pin()
    _fields(p,("family","role","research_id","context","panel","candidates","arms","observation_policy"),"DEV_PROFILE_FIELDS")
    need(p["family"]==FAMILY and p["role"]=="development","DEV_ROLE")
    label(p["research_id"]);ctx=context(p["context"]);panel(p["panel"],ctx,"development")
    seq=p["candidates"];need(type(seq) is list and 1<=len(seq)<=MAX_CANDIDATES,"CANDIDATE_COUNT")
    seen={}
    for c in seq:candidate(c,ctx,seen);seen[c["id"]]=c
    arms=p["arms"];need(type(arms) is list and 1<=len(arms)<=4,"ARMS")
    names=set();offered=set();counts=[]
    for a in arms:
        _fields(a,("name","candidate_ids"),"ARM_FIELDS");name=label(a["name"])
        ids=a["candidate_ids"];need(name not in names and type(ids) is list and len(ids)>0 and len(ids)==len(set(ids)) and all(i in seen for i in ids),"ARM_CANDIDATES")
        names.add(name);offered.update(ids);counts.append(len(ids))
    need(offered==set(seen) and len(set(counts))==1,"UNEQUAL_OR_UNOFFERED_BUDGET")
    policy=p["observation_policy"];_fields(policy,("mode","ids","reference_ids"),"OBSERVATION_POLICY")
    mode=policy["mode"];ids=policy["ids"];refs=policy["reference_ids"]
    need(type(ids) is list and len(ids)==len(set(ids)) and all(i in seen for i in ids) and type(refs) is list and len(refs)==len(set(refs)) and all(i in seen for i in refs),"OBSERVATION_IDS")
    if mode=="PREDECLARED_IDS_NOT_OUTCOME_SELECTION":
        need(len(ids)>0 and refs==[],"PREDECLARED_SELECTION")
    elif mode=="PER_ARM_MAX_PRIMARY_NET_LOG_12DP":
        cash=[i for i,c in seen.items() if c["body"]["role"]=="CASH_REFERENCE"]
        need(ids==[] and len(cash)==1 and cash[0] in refs and all(cash[0] in a["candidate_ids"] for a in arms),"SELECTION_CASH_REFERENCE")
    else:raise ResearchExperimentError("SELECTION_MODE")
    return p
def lock_from_dev(p,results):
    validate_dev(p);by={c["id"]:c for c in p["candidates"]};policy=p["observation_policy"];mode=policy["mode"]
    evidence=[]
    if mode=="PREDECLARED_IDS_NOT_OUTCOME_SELECTION":ids=list(policy["ids"])
    else:
        key=str(p["context"]["primary_fee_bp"]);scores={r["candidate_id"]:round(r["metrics"][key]["net_log"],12) for r in results}
        need(set(scores)==set(by) and all(type(v) in (int,float) and math.isfinite(v) for v in scores.values()),"DEVELOPMENT_SELECTION_SCORE")
        picked=[]
        for a in p["arms"]:
            ordered=sorted(a["candidate_ids"],key=lambda i:(-scores[i],i));winner=ordered[0];picked.append(winner)
            evidence.append({"arm":a["name"],"winner_id":winner,"primary_net_log_12dp":scores[winner],"candidate_scores":[{"candidate_id":i,"primary_net_log_12dp":scores[i]} for i in a["candidate_ids"]],"reason":"MAX_PRIMARY_NET_LOG_ROUNDED_12DP_TIE_LOWEST_CANDIDATE_ID"})
        ids=list(dict.fromkeys(picked+policy["reference_ids"]))
    return {"research_id":p["research_id"],"context":p["context"],"development_profile_sha256":digest(p),
    "development_panel_sha256":digest(p["panel"]),"observation_ids":ids,
    "observation_candidates":[{"id":i,"body":by[i]["body"]} for i in ids],"arms":p["arms"],
    "selection_mode":mode,"selection_evidence":evidence,"reference_ids":policy["reference_ids"],"independent_financial_evidence":"NOT_ESTABLISHED"}
def validate_obs(p):
    pin()
    _fields(p,("family","role","parent","lock","lock_sha256","panel"),"OBS_PROFILE_FIELDS")
    need(p["family"]==FAMILY and p["role"]=="observation","OBS_ROLE")
    par=p["parent"];_fields(par,("task_key","spec_sha256","receipt_sha256","result_sha256","generation"),"PARENT_FIELDS")
    for k in ("task_key","spec_sha256","receipt_sha256","result_sha256"):hexhash(par[k])
    need(type(par["generation"]) is int and par["generation"]>=1,"PARENT_GENERATION")
    lock=p["lock"];_fields(lock,("research_id","context","development_profile_sha256","development_panel_sha256","observation_ids","observation_candidates","arms","selection_mode","selection_evidence","reference_ids","independent_financial_evidence"),"LOCK_FIELDS")
    label(lock["research_id"]);ctx=context(lock["context"]);hexhash(lock["development_profile_sha256"]);hexhash(lock["development_panel_sha256"])
    need(p["lock_sha256"]==digest(lock) and lock["selection_mode"] in ("PREDECLARED_IDS_NOT_OUTCOME_SELECTION","PER_ARM_MAX_PRIMARY_NET_LOG_12DP") and lock["independent_financial_evidence"]=="NOT_ESTABLISHED","LOCK_PIN")
    cs=lock["observation_candidates"];ids=lock["observation_ids"]
    need(type(cs) is list and 1<=len(cs)<=MAX_CANDIDATES and type(ids) is list and len(set(ids))==len(ids) and ids==[c["id"] for c in cs],"LOCK_CANDIDATES")
    # Parent lineage itself is checked against committed dev, including parents
    # not in observation subset; observation task cannot redefine any candidate.
    for c in cs:
        _fields(c,("id","body"),"CANDIDATE_FIELDS");need(c["id"]==candidate_id(c["body"],ctx),"OBS_CANDIDATE_PIN")
        targets(c["body"]["observation_targets"],ctx["observation_months"],len(ctx["source"]["sleeves"]))
    need(type(lock["arms"]) is list and 1<=len(lock["arms"])<=4 and all(type(a) is dict and set(a)=={"name","candidate_ids"} and type(a["candidate_ids"]) is list for a in lock["arms"]),"OBS_ARM_LOCK")
    panel(p["panel"],ctx,"observation")
    return p
def bind_parent(child,dev,outer_receipt,actual_task_key,actual_spec_sha,actual_generation):
    """Arithmetic identity check; caller MUST read actual same-DB committed row/claim.
    This helper alone does not authenticate a row or authorize source use.
    """
    validate_obs(child);validate_dev(dev)
    r=outer_receipt["result"]
    expected={"task_key":actual_task_key,"spec_sha256":actual_spec_sha,"receipt_sha256":digest(outer_receipt),"result_sha256":digest(r),"generation":actual_generation}
    need(child["parent"]==expected and outer_receipt["result_sha256"]==expected["result_sha256"],"PARENT_RECEIPT_ID")
    need(r["status"]=="DEVELOPMENT_RESEARCH_ONLY" and r["lock"]==lock_from_dev(dev,r["results"]) and child["lock"]==r["lock"] and child["lock_sha256"]==r["lock_sha256"],"PARENT_LOCK_ID")
    return True
def _exact(rows,ticks,bp):
    prev=[Q(0)]*(len(rows[0])-1)+[Q(1)];netwealth=Q(1);grosswealth=Q(1);peak=Q(1);dd=Q(0);turn=Q(0);fee=Q(0)
    for w,rs in zip(rows,ticks):
        r=[Q(x,10000) for x in rs];g=sum(a*b for a,b in zip(w,r));z=sum(abs(a-b) for a,b in zip(w,prev))
        f=Q(bp,10000)*z;n=(1-f)*(1+g)-1
        need(1+n>0,"NONPOSITIVE_NET_WEALTH");netwealth*=1+n;grosswealth*=1+g;peak=max(peak,netwealth);dd=min(dd,netwealth/peak-1);turn+=z;fee+=f
        prev=[a*(1+b)/(1+g) for a,b in zip(w,r)]
    return {"net_wealth":float(netwealth),"net_log":math.log(float(netwealth)),"gross_wealth":float(grosswealth),"gross_log":math.log(float(grosswealth)),
      "max_drawdown":float(dd),"gross_l1":float(turn),"fee_rate_sum":float(fee),"periods":len(rows)}
def _actual(rows,ticks,bp):
    prev=[0.]*(len(rows[0])-1)+[1.];netwealth=1.;grosswealth=1.;peak=1.;dd=0.;turn=0.;fee=0.
    for w,rs in zip(rows,ticks):
        wf=list(map(float,w));r=[x/10000 for x in rs];g=sum(a*b for a,b in zip(wf,r))
        n,z,prev=step(wf,prev,r,bp/10000,False)
        need(1+n>0,"NONPOSITIVE_NET_WEALTH");netwealth*=1+n;grosswealth*=1+g;peak=max(peak,netwealth);dd=min(dd,netwealth/peak-1);turn+=z;fee+=bp*z/10000
    return {"net_wealth":netwealth,"net_log":math.log(netwealth),"gross_wealth":grosswealth,"gross_log":math.log(grosswealth),"max_drawdown":dd,"gross_l1":turn,"fee_rate_sum":fee,"periods":len(rows)}
def close(a,b):
    return type(a) is dict and set(a)==set(b) and all(type(a[k]) in (float,int) and math.isfinite(a[k]) and math.isclose(a[k],v,abs_tol=2e-11,rel_tol=2e-10) for k,v in b.items())
def expected_profile(p,fn):
    role=p["role"]
    if role=="development":
        validate_dev(p);ctx=p["context"];cs=p["candidates"];lock=None;status="DEVELOPMENT_RESEARCH_ONLY"
    else:
        validate_obs(p);lock=p["lock"];ctx=lock["context"];cs=lock["observation_candidates"];status="OBSERVATION_RESEARCH_ONLY"
    ticks=panel(p["panel"],ctx,role);n=len(ctx["source"]["sleeves"]);results=[];cache={};behavior={}
    for c in cs:
        compact=c["body"][role+"_targets"];bid=digest({"context_sha256":digest(ctx),"role":role,"targets":compact})
        behavior[c["id"]]=bid
        if bid not in cache:
            rows=targets(compact,ctx[role+"_months"],n)
            cache[bid]={str(bp):fn(rows,ticks,bp) for bp in ctx["fee_bp"]}
        results.append({"candidate_id":c["id"],"behavioral_path_sha256":bid,"metrics":cache[bid]})
    if role=="development":lock=lock_from_dev(p,results)
    out={"status":status,"profile_sha256":digest(p),"panel_sha256":digest(p["panel"]),"lock":lock,"lock_sha256":digest(lock),
      "structural_candidate_count":len(cs),"unique_economic_paths":len(cache),"duplicate_structure_paths":len(cs)-len(cache),"fee_sensitivity_points":len(ctx["fee_bp"]),"economics_evaluations":len(cache)*len(ctx["fee_bp"]),"economic_period_steps":len(cache)*len(ctx["fee_bp"])*len(ticks),
      "results":results,"formal_qualification":"NOT_EVALUATED","real_orders":0,"independent_financial_evidence":"NOT_ESTABLISHED"}
    if role=="development":
        declared={a["name"]:len(a["candidate_ids"]) for a in p["arms"]}
        unique={a["name"]:len({behavior[i] for i in a["candidate_ids"]}) for a in p["arms"]}
        out.update(declared_candidate_id_budgets=declared,arm_behavioral_path_counts=unique,arm_behavioral_duplicates={k:declared[k]-unique[k] for k in declared},behavioral_budget_equal=len(set(unique.values()))==1,observation_status="UNKNOWN_UNOBSERVED")
    else:out.update(parent=p["parent"],observation_status="SCOPED_DESCRIPTIVE_OBSERVED",arm_observation_coverage={a["name"]:{"offered":len(a["candidate_ids"]),"observed":sum(i in lock["observation_ids"] for i in a["candidate_ids"]),"unobserved":sum(i not in lock["observation_ids"] for i in a["candidate_ids"])} for a in lock["arms"]})
    return out
def verify(p,r):
    """Independent Fraction arithmetic on declared paths, not a generator rerun."""
    try:
        e=expected_profile(p,_exact)
        if type(r) is not dict or set(r)!=set(e):return False
        if any(r[k]!=v for k,v in e.items() if k!="results"):return False
        if len(r["results"])!=len(e["results"]):return False
        for a,b in zip(r["results"],e["results"]):
            if set(a)!=set(b) or a["candidate_id"]!=b["candidate_id"] or a["behavioral_path_sha256"]!=b["behavioral_path_sha256"] or set(a["metrics"])!=set(b["metrics"]):return False
            if not all(close(a["metrics"][k],v) for k,v in b["metrics"].items()):return False
        return True
    except (ValueError,TypeError,KeyError,ArithmeticError,OSError,RecursionError):return False
def calculate(p):
    r=expected_profile(p,_actual);need(verify(p,r),"INDEPENDENT_ECONOMIC_CHECK");return r

SCHEMA_DEV="df-fr/reviewed-monthly-declared-development/v0.1"
SCHEMA_OBS="df-fr/reviewed-monthly-declared-observation/v0.1"
ADAPTER="reviewed_monthly_declared_target_v1"
SEED_VERSION="NO_RANDOMNESS_V1"
BUDGET_VERSION="DECLARED_MONTHLY_DATA_BUDGET_V1"
def validate(p):
    try:
        if type(p) is dict and p.get("role")=="development":return validate_dev(p)
        if type(p) is dict and p.get("role")=="observation":return validate_obs(p)
        raise ResearchExperimentError("DECLARED_PROFILE_ROLE")
    except (KeyError,TypeError,RecursionError,OverflowError) as exc:
        raise ResearchExperimentError("DECLARED_PROFILE_INVALID") from None
def metadata(data):
    validate(data);role=data["role"];ctx=data["context"] if role=="development" else data["lock"]["context"]
    cs=data["candidates"] if role=="development" else data["lock"]["observation_candidates"]
    rid=data["research_id"] if role=="development" else data["lock"]["research_id"]
    raw=canonical(data);paths=len({digest(c["body"][role+"_targets"]) for c in cs})
    return {"role":role,"research_id":rid,"capture_sha256":sha256(raw).hexdigest(),"capture_bytes":len(raw),"source_contract_sha256":ctx["source"]["source_contract_sha256"],"context_sha256":digest(ctx),"data_mode":ctx["source"]["data_mode"]}, {"candidates":len(cs),"unique_paths":paths,"months":len(ctx[role+"_months"]),"fee_points":len(ctx["fee_bp"]),"economics_evaluations":paths*len(ctx["fee_bp"])}
def reviewed_profile(p):
    import re
    from .contract import LIMIT_BYTES
    _fields(p,("experiment_id","family","scope","seed","seed_version","budget_version","budget","parameters"),"DECLARED_REVIEW_PROFILE_FIELDS")
    v=p["parameters"];_fields(v,("role","research_id","capture_sha256","capture_bytes","source_contract_sha256","context_sha256","data_mode"),"DECLARED_REVIEW_META_FIELDS")
    need(v["role"] in ("development","observation") and v["data_mode"] in ("SYNTHETIC_ONLY","EXPOSED_HISTORICAL_REVIEWED"),"DECLARED_REVIEW_ROLE")
    need(type(v["research_id"]) is str and re.fullmatch(r"[A-Z][A-Z0-9_]{2,29}",v["research_id"]) is not None,"DECLARED_RESEARCH_ID")
    need(p["experiment_id"]==v["research_id"]+("_DEV" if v["role"]=="development" else "_OBS") and p["family"]==FAMILY and p["scope"]==SCOPE and type(p["seed"]) is int and p["seed"]==0 and p["seed_version"]==SEED_VERSION and p["budget_version"]==BUDGET_VERSION,"DECLARED_REVIEW_ID")
    for k in ("capture_sha256","source_contract_sha256","context_sha256"):hexhash(v[k])
    need(type(v["capture_bytes"]) is int and 1<=v["capture_bytes"]<=LIMIT_BYTES,"DECLARED_REVIEW_CAPTURE_LIMIT")
    b=p["budget"];_fields(b,("candidates","unique_paths","months","fee_points","economics_evaluations"),"DECLARED_REVIEW_BUDGET")
    need(all(type(b[k]) is int for k in b) and 1<=b["unique_paths"]<=b["candidates"]<=MAX_CANDIDATES and 1<=b["months"]<=MAX_PERIODS and 1<=b["fee_points"]<=4 and b["economics_evaluations"]==b["unique_paths"]*b["fee_points"],"DECLARED_REVIEW_BUDGET")
    return p
def match_review(p,data):
    reviewed_profile(p);m,b=metadata(data)
    need(m==p["parameters"] and b==p["budget"],"DECLARED_REVIEW_DATA_BINDING")
def verify_parent_db(db,spec):
    """Only same task DB; requires actual parent COMPLETED + generation COMMITTED."""
    child=spec.data()
    if child["role"]!="observation":return
    from . import task_store,worker,research_catalog
    par=child["parent"];ident=child["lock"]["research_id"]+"_DEV"
    # Derive exact parent identity before recursive load, preventing self/other role cycles.
    need(par["task_key"]==digest([ident,"B","catalog-"+ident.lower()]),"DECLARED_PARENT_TASK_KEY")
    old,state,r=task_store._load(db,par["task_key"]);claim=worker._claim(db,par["task_key"])
    need(type(old) is research_catalog.DataBoundCatalogSpec and old.data()["role"]=="development" and state=="COMPLETED" and r is not None and claim is not None and claim[2]=="COMMITTED","DECLARED_PARENT_NOT_COMMITTED")
    bind_parent(child,old.data(),r,par["task_key"],old.spec_sha256,claim[0])
