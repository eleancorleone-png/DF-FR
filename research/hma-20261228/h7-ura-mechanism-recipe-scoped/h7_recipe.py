"""H7 bounded research candidate recipe; reference-price ROC only, no strategy execution."""
from datetime import timedelta
from fractions import Fraction
from df_fr_runtime.contract import canonical,digest,parse,_fields,_utc,ContractError
from df_fr_runtime import ura_reference as ura
DAY=86400
SCHEMA="df-fr/h7-own-reference-roc-recipe/v0.1"
UNIT="SYNTHETIC_REFERENCE_QUOTE_MINOR_PER_ONE_BASE_UNIT"
REQUIRED={
 "OWN_REFERENCE_ROC":("reference_price",),
 "VALUE_BOOK_TO_MARKET":("book_equity_asof","market_equity_asof"),
 "PERPETUAL_CARRY":("funding_rate_asof","funding_effective_at","funding_rule_version")
}
def need(ok,reason):
    if not ok:raise ContractError(reason)
def needed(kind,fields):
    need(kind in REQUIRED,"H7_MECHANISM_UNKNOWN")
    missing=sorted(set(REQUIRED[kind])-set(fields))
    if missing:return {"status":"HOLD_REQUIRED_FIELDS_MISSING","missing":missing,"formula_computed":False}
    if kind!="OWN_REFERENCE_ROC":return {"status":"HOLD_MECHANISM_NOT_ADAPTED","missing":[],"formula_computed":False}
    return {"status":"INPUT_FIELD_KIND_PRESENT","missing":[],"formula_computed":False}
def validate_assets(records,refs):
    # Original runtime URA asset_map rehashes every immutable asset and checks research-only scope.
    assets=ura.asset_map(records)
    need(set(assets)=={x["asset_id"] for x in refs},"H7_ASSET_SET")
    for ref in refs:
        x=assets[ref["asset_id"]]
        need(x["content_hash"]==ref["content_hash"] and x["asset_version"]==ref["asset_version"],"H7_ASSET_PIN")
    return {x["asset_id"]:x["content_hash"] for x in refs}
def define_candidates(protocol,records):
    verified=validate_assets(records,protocol["ura_refs"])
    definitions=[]
    for recipe in protocol["recipes"]:
        _fields(recipe,("lookback_days","lag_days","decision_days","holding_days","label_horizon_days","motif_asset_id"),"H7_RECIPE_FIELDS")
        n=recipe["lookback_days"]
        need(type(n) is int and n in (5,20) and recipe["lag_days"]==2 and recipe["decision_days"]==1 and recipe["holding_days"]==5 and recipe["label_horizon_days"]==5,"H7_RECIPE_FIXED")
        need(recipe["motif_asset_id"]==protocol["motif_by_lookback"][str(n)] and recipe["motif_asset_id"] in verified,"H7_MOTIF_BINDING")
        definition={"schema":SCHEMA,"scope":"RESEARCH_ONLY_FACTOR_DEFINITION_NOT_STRATEGY","mechanism":"OWN_REFERENCE_ROC",
                    "unit":UNIT,"output_unit":"DIMENSIONLESS_SIMPLE_PRICE_CHANGE_NOT_TOTAL_OR_EXCESS_RETURN",
                    "formula":"P(t-lag)/P(t-lag-lookback)-1","threshold":"SIGN_ONLY_NOT_POSITION",
                    "clock":"CONTINUOUS_UTC_DAILY_GRID","recipe":recipe,"paper":protocol["paper"],
                    "motif_content_hash":verified[recipe["motif_asset_id"]],"ura_refs":protocol["ura_refs"]}
        definitions.append({"candidate_id":digest(definition),"definition":definition})
    need(len(definitions)==len({v["candidate_id"] for v in definitions})==2,"H7_CANDIDATE_COUNT")
    return definitions
def evaluate(candidate,panel,decision_at,expected_selected_source_sha,protocol,records):
    _fields(candidate,("candidate_id","definition"),"H7_CANDIDATE_FIELDS")
    need(any(canonical(candidate)==canonical(x) for x in define_candidates(protocol,records)),"H7_CANDIDATE_NOT_FIXED")
    d=candidate["definition"];need(candidate["candidate_id"]==digest(d) and d["schema"]==SCHEMA and d["scope"]=="RESEARCH_ONLY_FACTOR_DEFINITION_NOT_STRATEGY","H7_CANDIDATE_PIN")
    need(d["mechanism"]=="OWN_REFERENCE_ROC" and d["formula"]=="P(t-lag)/P(t-lag-lookback)-1" and d["unit"]==UNIT,"H7_FORMULA")
    r=d["recipe"];n=r["lookback_days"];lag=r["lag_days"]
    need(type(n) is int and n in (5,20) and lag==2 and r["decision_days"]==1,"H7_RECIPE_FIXED")
    t=_utc(decision_at,"H7_DECISION")
    need(int(t.timestamp())%DAY==0,"H7_DECISION_GRID")
    last=t-timedelta(days=lag);first=last-timedelta(days=n);end=last+timedelta(days=1)
    need(type(panel) is list and 1<=len(panel)<=1024,"H7_PANEL_SIZE")
    seen={}
    for row in panel:
        _fields(row,("event_time","available_time","field","unit","role","value"),"H7_ROW_FIELDS")
        et=_utc(row["event_time"],"H7_EVENT")
        if not first<=et<end:continue
        need(et not in seen and int(et.timestamp())%DAY==0,"H7_ROW_GRID_DUPLICATE")
        need(row["role"]=="FEATURE_ONLY" and row["field"]=="reference_price","H7_FEATURE_FIELD_ROLE")
        need(row["unit"]==UNIT,"H7_WRONG_UNIT")
        need(type(row["value"]) is int and 0<row["value"]<=10**12,"H7_NONPOSITIVE_OR_INVALID_PRICE")
        seen[et]=row
    dates=[first+timedelta(days=i) for i in range(n+1)]
    need(set(seen)==set(dates),"H7_WINDOW_INCOMPLETE")
    selected=[seen[et] for et in dates]
    # Existing RunSpec remains the observation-time/source validation authority for these rows.
    rows=[{k:x[k] for k in ("event_time","available_time","value")} for x in selected]
    timestr=lambda v:v.strftime("%Y-%m-%dT%H:%M:%SZ")
    run_id="h7-"+digest({"candidate_id":candidate["candidate_id"],"decision_at":decision_at})
    obj={"schema":"df-fr/runspec/v0.1","experiment_id":"H7_REFERENCE_ROC_CONTRACT","run_id":run_id,"branch":"B","scope":"synthetic_fixture","adapter":"synthetic_receipt_v1",
         "source":{"id":"H7_SYNTHETIC_REFERENCE","sha256":digest(rows),"classification":"SYNTHETIC_FIXTURE","effective_at":timestr(first)},
         "market":{"id":"SYNTHETIC.H7_REFERENCE","timeframe_seconds":DAY,"rule_version":"fixture-v1"},
         "window":{"start":timestr(first),"end":timestr(end)},"decision_at":decision_at,
         "strategy":{k:"NOT_APPLICABLE" for k in ("id","version","feature_version","model_version","state_version")},
         "accounting":{"capital_minor_units":0,"currency":"NONE","policy_version":"NOT_APPLICABLE"},"budget":{"max_rows":len(rows),"max_workers":1},"seed":0,"rows":rows}
    spec=parse(canonical(obj))
    selected_sha=digest(selected)
    need(selected_sha==expected_selected_source_sha,"H7_SELECTED_SOURCE_PIN")
    value=Fraction(rows[-1]["value"],rows[0]["value"])-1
    return {"scope":"SCOPED_SYNTHETIC_FACTOR_VALUE_ONLY","candidate_id":candidate["candidate_id"],"definition":d,"source_sha256":selected_sha,
            "runspec_sha256":spec.spec_sha256,"selected_rows":len(rows),"start_at":rows[0]["event_time"],"end_at":rows[-1]["event_time"],
            "start_value":rows[0]["value"],"end_value":rows[-1]["value"],"roc_exact":str(value),"sign":(value>0)-(value<0),
            "position":None,"qualification":"NOT_EVALUATED","real_orders":0,"worker_execution":False}
