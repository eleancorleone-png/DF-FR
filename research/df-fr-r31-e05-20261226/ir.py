"""R31 narrow synthetic-only compile/evaluate facade, reuse pinned FR015 interpreter."""
import hashlib,json,copy,re
from decimal import Decimal as D
import bounded_ast as core
VERSION="DF-FR-R31-CANDIDATE-0.1"
KEYS={"version","claim_id","domain","decision_ms","allocation","max_age_ms","feature_unit","ast","qualification","parent_source_sha256"}
PARENT="d9c2104b7f019dc7cdd070227a2e103eac977d5055764aef58251506eed9913a"
def need(x,why):
    if not x:raise ValueError(why)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def required(x):
    if x[0]=="term":return {x[2]} if x[1]=="n" and x[2] in {"body","delta1","delta5"} else set()
    return set().union(*(required(y) for y in x[1:]))
def compile_candidate(x):
    need(type(x)is dict and set(x)==KEYS,"IR_FIELDS")
    need(x["version"]==VERSION and x["parent_source_sha256"]==PARENT,"IR_VERSION")
    need(x["qualification"]=="RESEARCH_ONLY" and x["domain"]=="SYNTHETIC_ONLY","QUALIFICATION_NOT_GRANTED")
    need(type(x["claim_id"])is str and re.fullmatch(r"SYNTH-[A-Z0-9-]{1,48}",x["claim_id"]) is not None,"CLAIM_ID")
    need(type(x["decision_ms"])is int and x["decision_ms"]>=60000,"DECISION_CADENCE")
    need(type(x["max_age_ms"])is int and 0<x["max_age_ms"]<=600000,"MAX_AGE")
    need(x["feature_unit"]=="synthetic_quote_delta","UNIT")
    need(type(x["allocation"])is str and re.fullmatch(r"0(?:\.[0-9]{1,3})?|1(?:\.0{1,3})?",x["allocation"]) is not None,"ALLOCATION")
    v=D(x["allocation"]);need(0<=v<=1,"ALLOCATION")
    # Existing bounded typed bool grammar; no eval of supplied expressions or arbitrary code.
    core.validate_ast(x["ast"])
    canonical=copy.deepcopy(x);canonical["allocation"]=format(v.normalize(),"f")
    return {"candidate":canonical,"ir_id":digest(canonical),"legacy_structural_id":core.contentid(canonical["ast"]),"required_features":sorted(required(canonical["ast"]))}
def evaluate(compiled,cut,features):
    ir=compiled["candidate"]
    need(compile_candidate(ir)==compiled,"COMPILED_ID_MISMATCH")
    need(type(cut)is int and cut>0 and type(features)is dict,"CUTOFF")
    ff={}
    for name in compiled["required_features"]:
        r=features.get(name)
        if type(r)is not dict or set(r)!={"value","unit","closed_ms","observed_ms","published_ms","recorded_ms"}:return {"status":"UNKNOWN_NO_INTENT","reason":"MISSING_FEATURE_OR_CLOCK"}
        if r["unit"]!=ir["feature_unit"]:return {"status":"UNKNOWN_NO_INTENT","reason":"UNIT_MISMATCH"}
        ts=[r[k] for k in ["closed_ms","observed_ms","published_ms","recorded_ms"]]
        if not all(type(t)is int and t>=0 for t in ts):return {"status":"UNKNOWN_NO_INTENT","reason":"CLOCK_UNKNOWN"}
        closed,observed,published,recorded=ts
        if not (closed<=observed<=recorded and closed<=published<=recorded and max(ts)<cut):return {"status":"UNKNOWN_NO_INTENT","reason":"INFORMATION_NOT_AVAILABLE"}
        if cut-closed>ir["max_age_ms"]:return {"status":"UNKNOWN_NO_INTENT","reason":"STALE"}
        try:
            need(type(r["value"])is str and len(r["value"])<=40,"VALUE_TYPE")
            v=D(r["value"]);need(v.is_finite() and abs(v)<=1000000,"VALUE")
        except (ValueError,ArithmeticError):return {"status":"UNKNOWN_NO_INTENT","reason":"NUMERIC_INVALID"}
        ff[name]=v
    try:pred=core.evaluate(ir["ast"],ff)
    except (ValueError,TypeError,ArithmeticError,KeyError):return {"status":"UNKNOWN_NO_INTENT","reason":"EVALUATOR_REJECT"}
    need(type(pred)is bool,"PREDICATE_TYPE")
    return {"status":"LONG_RESEARCH_INTENT" if pred else "CASH_RESEARCH_INTENT","target_fraction":ir["allocation"] if pred else "0","active_virtual_eligible":False}
def activate(compiled,*args,**kwargs):
    raise ValueError("COMPILER_CANNOT_GRANT_QUALIFICATION")
