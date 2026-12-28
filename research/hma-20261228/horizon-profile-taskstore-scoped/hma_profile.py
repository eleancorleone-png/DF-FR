"""Bounded research-only profile compiler. No execution or financial outputs."""
from datetime import timedelta
from df_fr_runtime.contract import canonical,digest,parse,_fields,_integer,_utc,ContractError
SCHEMA="df-fr/hma-scalar-observation-profile/v0.1"
FIELDS=("schema","clock","role","observation_seconds","lookback_seconds","decision_seconds","label_horizon_seconds","minimum_hold_seconds","mark_seconds","execution_seconds","last_feature_offset_seconds")
def need(v,reason):
    if not v:raise ContractError(reason)
def validate(p):
    _fields(p,FIELDS,"HMA_PROFILE_FIELDS")
    need(p["schema"]==SCHEMA and p["clock"]=="CONTINUOUS_UTC_EPOCH_GRID" and p["role"]=="FEATURE_ONLY","HMA_SCOPE")
    names=FIELDS[3:-1]
    for k in names:_integer(p[k],60,86400,"HMA_DURATION")
    o,l,d,h,hold,m,e=(p[k] for k in names)
    need(l%o==0 and d%o==0 and h%o==0 and hold%d==0 and o%m==0 and o%e==0,"HMA_GRID")
    need(type(p["last_feature_offset_seconds"]) is int and p["last_feature_offset_seconds"]==-o,"HMA_FUTURE_OR_UNSUPPORTED_FEATURE_OFFSET")
    return digest(p)
def candidate(p):
    return digest({"profile_sha256":validate(p),"mechanism":"SCALAR_PAST_WINDOW_IDENTITY_NO_STRATEGY"})
def grid(t,seconds):
    return int(t.timestamp())%seconds==0
def schedule(p,start,end):
    validate(p);a=_utc(start,"HMA_START");b=_utc(end,"HMA_END")
    cadence=p["decision_seconds"]
    need(a<=b and grid(a,cadence) and grid(b,cadence),"HMA_SCHEDULE_GRID")
    n=int((b-a).total_seconds())//cadence+1
    need(n<=1024,"HMA_SCHEDULE_LIMIT")
    return [(a+timedelta(seconds=i*cadence)).strftime("%Y-%m-%dT%H:%M:%SZ") for i in range(n)]
def compile_runspec(p,panel,decision_at):
    ph=validate(p);cid=candidate(p);d=_utc(decision_at,"HMA_DECISION")
    o=p["observation_seconds"];l=p["lookback_seconds"]
    need(grid(d,p["decision_seconds"]),"HMA_DECISION_GRID")
    start=d-timedelta(seconds=l);seen={}
    need(type(panel) is list and 1<=len(panel)<=1024,"HMA_PANEL_SIZE")
    for r in panel:
        _fields(r,("event_time","available_time","role","value"),"HMA_ROW_FIELDS")
        t=_utc(r["event_time"],"HMA_EVENT")
        if start<=t<d:
            need(r["role"]=="FEATURE_ONLY","HMA_LABEL_OR_ROLE_FORBIDDEN")
            need(grid(t,o) and t not in seen,"HMA_OBSERVATION_GRID_OR_DUPLICATE")
            a=_utc(r["available_time"],"HMA_UNKNOWN_AVAILABILITY")
            need(t<=a<=d,"HMA_OBSERVATION_NOT_AVAILABLE")
            seen[t]={k:r[k] for k in ("event_time","available_time","value")}
    dates=[start+timedelta(seconds=i*o) for i in range(l//o)]
    need(set(seen)==set(dates),"HMA_WINDOW_INCOMPLETE")
    rows=[seen[t] for t in dates]
    rid="hma-"+digest({"candidate_id":cid,"decision_at":decision_at})
    obj={"schema":"df-fr/runspec/v0.1","experiment_id":"HMA_TEMPORAL_PROFILE_CONTROL","run_id":rid,"branch":"B","scope":"synthetic_fixture","adapter":"synthetic_receipt_v1",
         "source":{"id":"HMA_SCALAR_FIXTURE","sha256":digest(rows),"classification":"SYNTHETIC_FIXTURE","effective_at":start.strftime("%Y-%m-%dT%H:%M:%SZ")},
         "market":{"id":"SYNTHETIC.HMA_SCALAR","timeframe_seconds":o,"rule_version":"fixture-v1"},
         "window":{"start":start.strftime("%Y-%m-%dT%H:%M:%SZ"),"end":decision_at},"decision_at":decision_at,
         "strategy":{k:"NOT_APPLICABLE" for k in ("id","version","feature_version","model_version","state_version")},
         "accounting":{"capital_minor_units":0,"currency":"NONE","policy_version":"NOT_APPLICABLE"},"budget":{"max_rows":len(rows),"max_workers":1},"seed":0,"rows":rows}
    spec=parse(canonical(obj))
    return {"scope":"RESEARCH_ONLY_ORCHESTRATION_NO_STRATEGY","profile":p,"profile_sha256":ph,"candidate_id":cid,"runspec":obj,"spec_sha256":spec.spec_sha256,"source_sha256":spec.source_sha256}
def verify_sidecar(sidecar,panel):
    _fields(sidecar,("scope","profile","profile_sha256","candidate_id","runspec","spec_sha256","source_sha256"),"HMA_SIDECAR_FIELDS")
    need(canonical(sidecar)==canonical(compile_runspec(sidecar["profile"],panel,sidecar["runspec"]["decision_at"])),"HMA_SIDECAR_MISMATCH")
    return parse(canonical(sidecar["runspec"]))
